"""Training-time memory audit: real Salinas batches, fresh hybrid weights.

Each invocation profiles one batch size in a fresh process. No checkpoint is
saved or replaced. Accuracy and full training convergence are not evaluated.
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader

from app.services.salinas_patch_dataset import SalinasPatchDataset
from evaluate_spatial_salinas import load_salinas, spatial_split
from models.hyperspectral_hybrid import Hybrid3DCNNDeiT


def peak_rss_mib():
    try:
        import resource
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return round(peak / (1024**2 if sys.platform == "darwin" else 1024), 2)
    except ImportError:
        return None  # Windows resource module is unavailable.


def synchronize(device):
    if device.type == "cuda":
        torch.cuda.synchronize(device)
    elif device.type == "mps":
        torch.mps.synchronize()


def audit(args):
    torch.manual_seed(args.seed)
    torch.set_num_threads(args.threads)
    device = torch.device(args.device)
    cube, labels = load_salinas(args.cube, args.labels)
    split, _ = spatial_split(labels, seed=args.seed)
    training = cube[split == 1].astype(np.float64)
    means = training.mean(axis=0)
    stds = np.maximum(training.std(axis=0), 1e-6)
    del training
    # Preserve the full scene structure; fit normalization on train centers only.
    cube = ((cube - means) / stds).astype(np.float32)
    coords = np.argwhere(split == 1)
    rng = np.random.default_rng(args.seed)
    required = args.batch_size * args.steps
    if required > len(coords):
        raise ValueError("Requested more training centers than available")
    coordinates = coords[rng.choice(len(coords), required, replace=False)]
    targets = labels[coordinates[:, 0], coordinates[:, 1]].astype(np.int64) - 1
    dataset = SalinasPatchDataset(cube, coordinates, targets)
    # Compare optimized extraction with the previous per-sample full-cube pad.
    def legacy():
        result = []
        for row, col in coordinates[:args.batch_size]:
            padded = np.pad(cube, ((4, 4), (4, 4), (0, 0)), mode="reflect")
            result.append(np.ascontiguousarray(padded[row:row+9,col:col+9].transpose(2,0,1)[None]))
        return np.stack(result)
    t = time.perf_counter()
    old = legacy()
    legacy_seconds = time.perf_counter()-t
    t = time.perf_counter()
    new, _ = next(iter(DataLoader(dataset, batch_size=args.batch_size)))
    optimized_seconds = time.perf_counter()-t
    if not np.array_equal(old, new.numpy()):
        raise RuntimeError("Patch extraction changed values")
    del old, new
    loader = DataLoader(dataset, batch_size=args.batch_size, shuffle=False, num_workers=0)
    model = Hybrid3DCNNDeiT(cnn_checkpoint_path=None, deit_dir=str(args.deit_dir),
                           load_pretrained_deit=False).to(device)
    model.train()
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-4)
    criterion = torch.nn.CrossEntropyLoss()
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats(device)
    records = []
    for step, (x, y) in enumerate(loader, 1):
        x, y = x.to(device), y.to(device)
        synchronize(device)
        started = time.perf_counter()
        optimizer.zero_grad(set_to_none=True)
        before = model.head[-1].weight.detach().clone()
        logits = model(x)
        loss = criterion(logits, y)
        loss.backward()
        if not torch.isfinite(loss).item():
            raise RuntimeError("Nonfinite training loss")
        if not all(p.grad is not None and torch.isfinite(p.grad).all().item()
                   for p in model.parameters() if p.requires_grad):
            raise RuntimeError("Missing or nonfinite gradient")
        optimizer.step()
        synchronize(device)
        if torch.equal(before, model.head[-1].weight.detach()):
            raise RuntimeError("Optimizer did not update classifier weights")
        record = {"step":step,"batch_shape":list(x.shape),
                  "input_tensor_bytes":x.numel()*x.element_size(),
                  "loss":round(float(loss.detach()),6),
                  "seconds":round(time.perf_counter()-started,3),
                  "finite_gradients":True,"parameter_update":True,
                  "process_peak_rss_mib":peak_rss_mib()}
        if device.type == "cuda":
            record["cuda_peak_allocated_mib"] = round(torch.cuda.max_memory_allocated(device)/1024**2,2)
        if device.type == "mps":
            record["mps_allocated_after_step_mib"] = round(torch.mps.current_allocated_memory()/1024**2,2)
        records.append(record)
        print(json.dumps(record), flush=True)
    return {"dataset":"Real Salinas corrected (crop/land-cover data)",
            "cube_shape":list(cube.shape),"device":str(device),"threads":args.threads,
            "architecture":"Fresh full hybrid 3D-CNN + DeiT",
            "checkpoint_written":False,"batch_size":args.batch_size,
            "steps":args.steps,"training_centers_only":True,
            "scene_storage_bytes":cube.nbytes,
            "patch_extraction": {"legacy_batch_seconds":round(legacy_seconds,5),
                                 "bounded_batch_seconds":round(optimized_seconds,5),
                                 "exact_patch_parity":True},
            "parameter_count":sum(p.numel() for p in model.parameters()),
            "steps_results":records,"process_peak_rss_mib":peak_rss_mib(),
            "scope":"Forward, backward and optimizer updates only; no complete training/accuracy/GPU claim."}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cube", type=Path, required=True)
    p.add_argument("--labels", type=Path, required=True)
    p.add_argument("--deit-dir", type=Path, default=Path(__file__).resolve().parent.parent/"models/terraspectra_deit_tiny_best")
    p.add_argument("--batch-size", type=int, default=64)
    p.add_argument("--steps", type=int, default=3)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--threads", type=int, default=3)
    p.add_argument("--device", choices=("cpu","cuda","mps"), default="cpu")
    p.add_argument("--report", type=Path, required=True)
    args = p.parse_args()
    if min(args.batch_size,args.steps,args.threads) < 1:
        p.error("Batch size, step count and threads must be positive")
    report = audit(args)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2)+"\n")
    print(json.dumps(report, indent=2))
