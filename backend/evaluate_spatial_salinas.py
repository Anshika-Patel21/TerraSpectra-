"""Train a fresh spatially separated Salinas baseline; no existing checkpoints.

Each center's 9x9 footprint lies in its assigned block, so no raw pixel is
shared by train, validation and test patches. Single-scene holdout is not
external validation. Run with --cube and --labels or explicitly --synthetic.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.io import loadmat
from scipy.ndimage import uniform_filter
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, confusion_matrix, f1_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler


def spatial_split(labels, block_size=32, radius=4, seed=42):
    if block_size < 2*radius+1:
        raise ValueError("Block size must contain the entire patch")
    h, w = labels.shape
    rr, cc = np.indices(labels.shape)
    groups = rr//block_size * ((w+block_size-1)//block_size) + cc//block_size
    eligible = ((labels > 0) & (rr >= radius) & (cc >= radius) &
                (rr < h-radius) & (cc < w-radius) &
                (rr % block_size >= radius) & (cc % block_size >= radius) &
                (rr % block_size < block_size-radius) &
                (cc % block_size < block_size-radius))
    ids = np.unique(groups[eligible])
    classes = np.unique(labels[eligible])
    if len(ids) < 3:
        raise ValueError("Need at least three nonempty spatial blocks")
    hist = np.array([[(labels[(groups == block) & eligible] == cls).sum()
                      for cls in classes] for block in ids])
    rng = np.random.default_rng(seed)
    n_test = max(1, round(.2*len(ids)))
    n_val = max(1, round(.2*len(ids)))
    best = None
    # Select from label support and split sizes only, never model predictions.
    for _ in range(512):
        order = rng.permutation(len(ids))
        parts = [order[n_test+n_val:], order[n_test:n_test+n_val], order[:n_test]]
        counts = np.stack([hist[p].sum(axis=0) for p in parts])
        score = (10*np.count_nonzero(counts[0] == 0) +
                 2*np.count_nonzero(counts[1:] == 0) +
                 np.abs(counts.sum(axis=1)/counts.sum() - [.6,.2,.2]).sum())
        if best is None or score < best[0]:
            best = (score, parts)
    parts = [ids[p] for p in best[1]]
    split = np.zeros(labels.shape, dtype=np.uint8)
    for code, blocks in enumerate(parts, 1):
        split[eligible & np.isin(groups, blocks)] = code
    return split, [p.tolist() for p in parts]


def load_salinas(cube_path, labels_path):
    cube = np.asarray(loadmat(cube_path)["salinas_corrected"], dtype=np.float32)
    labels = np.asarray(loadmat(labels_path)["salinas_gt"])
    if cube.shape != (*labels.shape, 204) or not np.isfinite(cube).all():
        raise ValueError("Expected finite Salinas 204-band cube and matching ground truth")
    if labels.ndim != 2 or not np.isfinite(labels).all() or not np.equal(labels, np.floor(labels)).all() or labels.min() < 0 or labels.max() > 16:
        raise ValueError("Expected 2D integer labels 0–16")
    return cube, labels.astype(np.uint8)


def synthetic_fixture():
    rng = np.random.default_rng(42)
    labels = (np.indices((96, 96))[1]//8 % 3 + 1).astype(np.uint8)
    signatures = rng.uniform(0, 5, size=(3, 204)).astype(np.float32)
    cube = signatures[labels-1] + rng.normal(0, .12, (*labels.shape, 204)).astype(np.float32)
    return cube, labels


def run(cube, labels, *, block_size=32, seed=42, synthetic=False):
    split, blocks = spatial_split(labels, block_size, seed=seed)
    # Extract local means without scene-level normalization. At retained centers
    # uniform_filter sees only the pixels of that center's assigned block.
    features = uniform_filter(cube, size=(9, 9, 1))
    train, val, test = (split == code for code in (1, 2, 3))
    if len(np.unique(labels[train])) < 2:
        raise ValueError("Training split needs at least two classes")
    model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=700, random_state=seed))
    model.fit(features[train], labels[train])
    classes = np.unique(labels[labels > 0])
    def metrics(mask):
        y = labels[mask]
        pred = model.predict(features[mask])
        return {"accuracy": float(accuracy_score(y, pred)),
                "balanced_accuracy_present_classes": float(balanced_accuracy_score(y, pred)),
                "macro_f1_present_classes": float(f1_score(y, pred, labels=np.unique(y),
                                                           average="macro", zero_division=0)),
                "support": {str(c): int((y == c).sum()) for c in classes},
                "confusion_matrix": confusion_matrix(y, pred, labels=classes).tolist()}
    return {"dataset": "Synthetic fixture (not scientific validation)" if synthetic else "Salinas corrected",
            "model": "Fresh logistic regression on 9x9 mean spectra",
            "not_hybrid_checkpoint_evaluation": True, "seed": seed,
            "block_size": block_size, "patch_size": 9, "classes": classes.tolist(),
            "block_ids": dict(zip(("train", "validation", "test"), blocks)),
            "labelled_pixels": int((labels>0).sum()),
            "excluded_boundary_pixels": int(((labels>0)&(split==0)).sum()),
            "train": {"pixels": int(train.sum()),
                      "support": {str(c): int((labels[train]==c).sum()) for c in classes}},
            "validation": metrics(val), "test": metrics(test),
            "independence": "Disjoint patch footprints across blocks; same scene, not an external site."}, split


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cube", type=Path)
    parser.add_argument("--labels", type=Path)
    parser.add_argument("--synthetic", action="store_true")
    parser.add_argument("--block-size", type=int, default=32)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    if args.synthetic:
        if args.cube or args.labels:
            parser.error("Synthetic and real inputs are mutually exclusive")
        cube, labels = synthetic_fixture()
    elif args.cube and args.labels:
        cube, labels = load_salinas(args.cube, args.labels)
    else:
        parser.error("Provide --cube and --labels, or --synthetic")
    report, split = run(cube, labels, block_size=args.block_size, seed=args.seed, synthetic=args.synthetic)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2)+"\n")
    np.save(args.report.with_suffix(".split.npy"), split, allow_pickle=False)
    print(json.dumps(report, indent=2))
