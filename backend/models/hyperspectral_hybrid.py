"""
TerraSpectra: 3D-CNN + Pretrained DeiT-Tiny Hybrid Model

Input:
    (B, 1, 204, 9, 9)

Pipeline:
    Pretrained 3D-CNN
        -> Spatial-spectral features
        -> Tokenization
        -> Linear projection (32 -> 192)
        -> CLS token + positional embeddings
        -> Pretrained DeiT-Tiny transformer layers
        -> LayerNorm
        -> 16-class classifier

No randomly initialized transformer fallback.
"""

from pathlib import Path
from typing import Optional

import torch
import torch.nn as nn

from models.hyperspectral_3dcnn import Hyperspectral3DCNN


class Hybrid3DCNNDeiT(nn.Module):

    def __init__(
        self,
        num_classes: int = 16,
        spectral_tokens: int = 4,
        spatial_tokens: int = 4,
        embed_dim: int = 192,
        dropout: float = 0.3,
        cnn_checkpoint_path: Optional[str] = None,
        deit_dir: Optional[str] = None,
        load_pretrained_deit: bool = True,
    ):

        super().__init__()

        self.num_classes = num_classes
        self.spectral_tokens = spectral_tokens
        self.spatial_tokens = spatial_tokens
        self.embed_dim = embed_dim

        self.num_tokens = (
            spectral_tokens * spatial_tokens * spatial_tokens
        )

        # --------------------------------------------------
        # 1. PRETRAINED 3D-CNN BACKBONE
        # --------------------------------------------------

        cnn_base = Hyperspectral3DCNN(
            num_classes=num_classes
        )

        # Remove AdaptiveAvgPool3d.
        # Preserve convolutional feature extraction layers.

        self.cnn_backbone = nn.Sequential(
            *list(cnn_base.features.children())[:-1]
        )

        if cnn_checkpoint_path is not None:

            if not Path(cnn_checkpoint_path).exists():
                raise FileNotFoundError(
                    f"CNN checkpoint not found: {cnn_checkpoint_path}"
                )

            self._load_cnn_weights(cnn_checkpoint_path)

        # --------------------------------------------------
        # 2. SPATIAL-SPECTRAL TOKENIZATION
        # --------------------------------------------------

        self.token_pool = nn.AdaptiveAvgPool3d(
            (
                spectral_tokens,
                spatial_tokens,
                spatial_tokens
            )
        )

        self.token_proj = nn.Linear(
            32,
            embed_dim
        )

        # CLS token

        self.cls_token = nn.Parameter(
            torch.zeros(1, 1, embed_dim)
        )

        # Positional embedding

        self.pos_embed = nn.Parameter(
            torch.zeros(
                1,
                1 + self.num_tokens,
                embed_dim
            )
        )

        self.pos_drop = nn.Dropout(dropout)

        nn.init.trunc_normal_(
            self.cls_token,
            std=0.02
        )

        nn.init.trunc_normal_(
            self.pos_embed,
            std=0.02
        )

        # --------------------------------------------------
        # 3. PRETRAINED DEIT-TINY TRANSFORMER
        # --------------------------------------------------

        self.use_hf_encoder = False
        self.hf_layers = None

        self.norm = nn.LayerNorm(
            embed_dim,
            eps=1e-12
        )

        if deit_dir is None:
            raise ValueError(
                "DeiT model directory must be provided."
            )

        if not Path(deit_dir).exists():
            raise FileNotFoundError(
                f"DeiT directory not found: {deit_dir}"
            )

        self._try_load_hf_deit_encoder(deit_dir, load_pretrained_deit)

        # --------------------------------------------------
        # 4. NEW 16-CLASS CLASSIFICATION HEAD
        # --------------------------------------------------

        self.head = nn.Sequential(
            nn.Dropout(dropout),
            nn.Linear(embed_dim, num_classes)
        )

    # ======================================================
    # LOAD PRETRAINED CNN WEIGHTS
    # ======================================================

    def _load_cnn_weights(self, checkpoint_path):

        checkpoint = torch.load(
            checkpoint_path,
            map_location="cpu",
            weights_only=True
        )

        state_dict = (
            checkpoint["model_state_dict"]
            if "model_state_dict" in checkpoint
            else checkpoint
        )

        backbone_state = {}

        for key, value in state_dict.items():

            if key.startswith("features."):

                new_key = key[len("features."):]

                # Exclude AdaptiveAvgPool3d.
                if new_key.startswith("10."):
                    continue

                backbone_state[new_key] = value

        missing, unexpected = self.cnn_backbone.load_state_dict(
            backbone_state,
            strict=False
        )

        if missing or unexpected:
            raise RuntimeError(
                f"CNN checkpoint mismatch. "
                f"Missing: {missing}, Unexpected: {unexpected}"
            )

        print(
            "[Hybrid] Pretrained 3D-CNN backbone loaded:",
            checkpoint_path
        )

    # ======================================================
    # LOAD PRETRAINED DEIT-TINY LAYERS
    # ======================================================

    def _try_load_hf_deit_encoder(
        self, deit_dir: str, load_pretrained: bool = True
    ) -> bool:
        """Construct the DeiT-Tiny encoder for training or checkpoint restore."""

        try:
            from transformers import ViTConfig, ViTModel

            if load_pretrained:
                vit = ViTModel.from_pretrained(
                    deit_dir,
                    add_pooling_layer=False,
                )
            else:
                # Inference restores the complete trained hybrid state dict
                # strictly before use. Do not reload the separate RGB weights.
                config = ViTConfig.from_pretrained(deit_dir)
                vit = ViTModel(config, add_pooling_layer=False)

            # Transformers 5 exposes layers directly; 4.x uses encoder.layer.
            if hasattr(vit, "layers"):
                self.hf_layers = vit.layers
            else:
                self.hf_layers = vit.encoder.layer
            self.norm = vit.layernorm

            if len(self.hf_layers) != 12:
                raise RuntimeError(
                    f"Expected 12 layers, found {len(self.hf_layers)}"
                )

            self.use_hf_encoder = True

            print(
                "[Hybrid] Loaded pretrained DeiT-Tiny:" if load_pretrained
                else "[Hybrid] Created DeiT-Tiny architecture for strict checkpoint restore:",
                len(self.hf_layers),
                "layers"
            )
            return True

        except Exception as exc:
            raise RuntimeError(
                f"Pretrained DeiT loading failed: {exc}"
            ) from exc

    # ======================================================
    # FREEZE / UNFREEZE BACKBONES
    # ======================================================

    def freeze_backbones(
        self,
        freeze_cnn=True,
        freeze_transformer=True
    ):

        for parameter in self.cnn_backbone.parameters():

            parameter.requires_grad = not freeze_cnn

        for parameter in self.hf_layers.parameters():

            parameter.requires_grad = not freeze_transformer

    # ======================================================
    # FORWARD PASS
    # ======================================================

    def forward(self, x):

        # Expected:
        # (B, 1, 204, 9, 9)

        batch_size = x.size(0)

        # 1. CNN feature extraction

        features = self.cnn_backbone(x)

        # Expected:
        # (B, 32, 102, 4, 4)

        # 2. Spatial-spectral pooling

        features = self.token_pool(features)

        # Expected:
        # (B, 32, 4, 4, 4)

        # 3. Convert features into tokens

        tokens = features.flatten(2).transpose(1, 2)

        # Expected:
        # (B, 64, 32)

        # 4. Project tokens into 192 dimensions

        tokens = self.token_proj(tokens)

        # Expected:
        # (B, 64, 192)

        # 5. Add CLS token

        cls_tokens = self.cls_token.expand(
            batch_size,
            -1,
            -1
        )

        tokens = torch.cat(
            (cls_tokens, tokens),
            dim=1
        )

        # Expected:
        # (B, 65, 192)

        # 6. Add positional embeddings

        tokens = self.pos_drop(
            tokens + self.pos_embed
        )

        # 7. Pass through actual pretrained DeiT layers

        hidden_states = tokens

        for layer in self.hf_layers:

            layer_output = layer(hidden_states)

            if isinstance(layer_output, tuple):
                hidden_states = layer_output[0]
            elif hasattr(layer_output, "last_hidden_state"):
                hidden_states = layer_output.last_hidden_state
            else:
                hidden_states = layer_output

        # 8. Final LayerNorm

        hidden_states = self.norm(hidden_states)

        # 9. Extract CLS token

        cls_output = hidden_states[:, 0]

        # 10. Classification

        logits = self.head(cls_output)

        return logits


# ==========================================================
# LOCAL MODEL TEST
# ==========================================================

if __name__ == "__main__":

    device = torch.device(
        "cuda" if torch.cuda.is_available()
        else "mps" if torch.backends.mps.is_available()
        else "cpu"
    )

    print("Device:", device)

    base_dir = Path(__file__).resolve().parent

    cnn_checkpoint = (
        base_dir / "terraspectra_3dcnn_best.pth"
    )

    deit_directory = (
        base_dir.parent.parent
        / "models"
        / "terraspectra_deit_tiny_best"
    )

    model = Hybrid3DCNNDeiT(
        num_classes=16,
        cnn_checkpoint_path=str(cnn_checkpoint),
        deit_dir=str(deit_directory)
    ).to(device)

    model.eval()

    dummy_input = torch.randn(
        2, 1, 204, 9, 9,
        device=device
    )

    with torch.no_grad():

        output = model(dummy_input)

    print("\nMODEL TEST RESULTS")

    print("Input shape:", tuple(dummy_input.shape))

    print("Output shape:", tuple(output.shape))

    print(
        "DeiT loaded:",
        model.use_hf_encoder
    )

    print(
        "Transformer layers:",
        len(model.hf_layers)
    )

    print(
        "Total parameters:",
        f"{sum(p.numel() for p in model.parameters()):,}"
    )
