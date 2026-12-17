import json

import urllib.request

from pathlib import Path

import numpy as np

import scipy.io as sio

import torch

import torch.nn as nn

from torch.utils.data import Dataset, DataLoader

from sklearn.model_selection import train_test_split

from sklearn.metrics import accuracy_score, classification_report

from tqdm import tqdm

from models.hyperspectral_hybrid import Hybrid3DCNNDeiT

# ---------------- CONFIGURATION ----------------

ROOT = Path(__file__).resolve().parent

PROJECT_ROOT = ROOT.parent

MODEL_DIR = ROOT / "models"

DEIT_DIR = PROJECT_ROOT / "models" / "terraspectra_deit_tiny_best"

CNN_CKPT = MODEL_DIR / "terraspectra_3dcnn_best.pth"

OUTPUT_CKPT = MODEL_DIR / "terraspectra_hybrid_3dcnn_deit_best.pth"

METRICS_FILE = ROOT / "hybrid_salinas_metrics.json"

DATA_DIR = ROOT / "data" / "salinas"

DATA_DIR.mkdir(parents=True, exist_ok=True)

CUBE_FILE = DATA_DIR / "Salinas_corrected.mat"

GT_FILE = DATA_DIR / "Salinas_gt.mat"

PATCH_SIZE = 9

BATCH_SIZE = 64

NUM_CLASSES = 16

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

print("Device:", DEVICE)

if DEVICE.type == "cuda":

    print("GPU:", torch.cuda.get_device_name(0))

if not CNN_CKPT.exists():

    raise FileNotFoundError(f"Missing CNN checkpoint: {CNN_CKPT}")

if not DEIT_DIR.exists():

    raise FileNotFoundError(f"Missing DeiT folder: {DEIT_DIR}")

# ---------------- DOWNLOAD DATA ----------------

urls = {

    CUBE_FILE: "https://zenodo.org/records/15771735/files/Salinas_corrected.mat?download=1",

    GT_FILE: "https://zenodo.org/records/15771735/files/Salinas_gt.mat?download=1",

}

for path, url in urls.items():

    if not path.exists():

        print("Downloading:", path.name)

        urllib.request.urlretrieve(url, path)

# ---------------- LOAD DATA ----------------

def load_mat(path):

    data = sio.loadmat(path)

    arrays = {

        k: v for k, v in data.items()

        if not k.startswith("__") and isinstance(v, np.ndarray)

    }

    if not arrays:

        raise ValueError(f"No array found in {path}")

    return next(iter(arrays.values()))

cube = load_mat(CUBE_FILE).astype(np.float32)

gt = load_mat(GT_FILE).astype(np.int64)

if cube.ndim != 3 or gt.ndim != 2:

    raise ValueError(f"Unexpected shapes: cube={cube.shape}, gt={gt.shape}")

if cube.shape[:2] != gt.shape:

    raise ValueError("Hyperspectral cube and ground truth dimensions do not match.")

print("Cube shape:", cube.shape)

print("Ground truth shape:", gt.shape)

print("Spectral bands:", cube.shape[-1])

if cube.shape[-1] != 204:

    raise ValueError("Expected 204 spectral bands.")

# Per-band standardization

mean = cube.mean(axis=(0, 1), keepdims=True)

std = cube.std(axis=(0, 1), keepdims=True)

cube = (cube - mean) / np.maximum(std, 1e-6)

# ---------------- PATCH DATASET ----------------

class SalinasDataset(Dataset):

    def __init__(self, cube, coordinates, labels):

        self.cube = cube

        self.coordinates = coordinates

        self.labels = labels

    def __len__(self):

        return len(self.labels)

    def __getitem__(self, index):

        row, col = self.coordinates[index]

        half = PATCH_SIZE // 2

        padded = np.pad(

            self.cube,

            ((half, half), (half, half), (0, 0)),

            mode="reflect"

        )

        patch = padded[

            row:row + PATCH_SIZE,

            col:col + PATCH_SIZE,

            :

        ]

        patch = np.transpose(patch, (2, 0, 1))

        patch = np.expand_dims(patch, axis=0)

        return (

            torch.from_numpy(np.ascontiguousarray(patch)).float(),

            torch.tensor(self.labels[index], dtype=torch.long)

        )

coordinates = np.argwhere(gt > 0)

labels = gt[gt > 0] - 1

if len(np.unique(labels)) != NUM_CLASSES:

    raise ValueError("Expected all 16 Salinas classes.")

train_coords, temp_coords, train_y, temp_y = train_test_split(

    coordinates, labels,

    test_size=0.30,

    random_state=42,

    stratify=labels

)

val_coords, test_coords, val_y, test_y = train_test_split(

    temp_coords, temp_y,

    test_size=0.50,

    random_state=42,

    stratify=temp_y

)

train_loader = DataLoader(

    SalinasDataset(cube, train_coords, train_y),

    batch_size=BATCH_SIZE, shuffle=True, num_workers=0,

    pin_memory=True

)

val_loader = DataLoader(

    SalinasDataset(cube, val_coords, val_y),

    batch_size=BATCH_SIZE, shuffle=False, num_workers=0

)

test_loader = DataLoader(

    SalinasDataset(cube, test_coords, test_y),

    batch_size=BATCH_SIZE, shuffle=False, num_workers=0

)

print("Train:", len(train_y), "Validation:", len(val_y), "Test:", len(test_y))

# ---------------- INITIALIZE HYBRID ----------------

model = Hybrid3DCNNDeiT(

    num_classes=NUM_CLASSES,

    spectral_tokens=4,

    spatial_tokens=4,

    embed_dim=192,

    num_heads=3,

    num_layers=12,

    mlp_dim=768,

    cnn_checkpoint_path=str(CNN_CKPT),

    deit_dir=str(DEIT_DIR)

).to(DEVICE)

if not model.use_hf_encoder:

    raise RuntimeError(

        "Pretrained DeiT encoder was NOT loaded. "

        "Stopping instead of training a random transformer."

    )

print("Pretrained DeiT encoder confirmed.")

criterion = nn.CrossEntropyLoss()

best_val_accuracy = 0.0

# ---------------- TRAINING FUNCTIONS ----------------

def evaluate(loader):

    model.eval()

    predictions, actual = [], []

    with torch.no_grad():

        for x, y in loader:

            x, y = x.to(DEVICE), y.to(DEVICE)

            logits = model(x)

            predictions.extend(logits.argmax(1).cpu().numpy())

            actual.extend(y.cpu().numpy())

    return accuracy_score(actual, predictions)

def train_stage(stage, epochs, learning_rate, freeze_backbones):

    global best_val_accuracy

    model.freeze_backbones(

        freeze_cnn=freeze_backbones,

        freeze_transformer=freeze_backbones

    )

    # Also freeze pretrained LayerNorm in Stage 1

    for p in model.norm.parameters():

        p.requires_grad = not freeze_backbones

    optimizer = torch.optim.AdamW(

        [p for p in model.parameters() if p.requires_grad],

        lr=learning_rate,

        weight_decay=1e-4

    )

    for epoch in range(epochs):

        model.train()

        total_loss = 0.0

        for x, y in tqdm(train_loader, desc=f"{stage} Epoch {epoch+1}/{epochs}"):

            x, y = x.to(DEVICE), y.to(DEVICE)

            optimizer.zero_grad()

            logits = model(x)

            loss = criterion(logits, y)

            loss.backward()

            optimizer.step()

            total_loss += loss.item()

        val_accuracy = evaluate(val_loader)

        avg_loss = total_loss / len(train_loader)

        print(

            f"{stage} | Epoch {epoch+1}/{epochs} "

            f"| Loss: {avg_loss:.4f} "

            f"| Val Accuracy: {val_accuracy:.4f}"

        )

        if val_accuracy > best_val_accuracy:

            best_val_accuracy = val_accuracy

            torch.save({

                "model_state_dict": model.state_dict(),

                "num_classes": NUM_CLASSES,

                "best_val_accuracy": best_val_accuracy,

                "architecture": "Hybrid3DCNNDeiT",

                "spectral_bands": 204,

                "patch_size": PATCH_SIZE,

                "deit_pretrained": True

            }, OUTPUT_CKPT)

            print("Saved best hybrid checkpoint:", OUTPUT_CKPT)

# ---------------- TWO-STAGE TRAINING ----------------

print("\nSTAGE 1: Training projection and classification head")

train_stage(

    stage="Stage 1",

    epochs=10,

    learning_rate=1e-3,

    freeze_backbones=True

)

print("\nSTAGE 2: Fine-tuning CNN and DeiT")

train_stage(

    stage="Stage 2",

    epochs=25,

    learning_rate=1e-4,

    freeze_backbones=False

)

# ---------------- FINAL TEST ----------------

checkpoint = torch.load(

    OUTPUT_CKPT, map_location=DEVICE, weights_only=True

)

model.load_state_dict(checkpoint["model_state_dict"])

test_accuracy = evaluate(test_loader)

model.eval()

all_predictions, all_actual = [], []

with torch.no_grad():

    for x, y in test_loader:

        logits =model(x.to(DEVICE))

        all_predictions.extend(logits.argmax(1).cpu().numpy())

        all_actual.extend(y.numpy())

report = classification_report(

    all_actual,

    all_predictions,

    output_dict=True,

    zero_division=0

)

metrics = {

    "best_validation_accuracy": best_val_accuracy,

    "test_accuracy": test_accuracy,

    "classification_report": report,

    "train_samples": len(train_y),

    "validation_samples": len(val_y),

    "test_samples": len(test_y),

    "split_type": "Stratified random pixel split",

    "spatial_leakage_warning": (

        "Random pixel splits may have spatial autocorrelation "

        "and do not establish spatially independent generalization."

    )

}

with open(METRICS_FILE, "w") as f:

    json.dump(metrics, f, indent=4)

print("\nTRAINING COMPLETE!")

print("Test accuracy:", test_accuracy)

print("Checkpoint:", OUTPUT_CKPT)

print("Metrics:", METRICS_FILE)