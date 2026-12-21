"""Fresh hybrid training on disjoint Salinas blocks; never load Salinas weights.

Optional per-split caps are deterministic random samples and are reported.
Run uncapped with more epochs for a complete evaluation on a suitable GPU.
The production checkpoint is neither evaluated on contaminated pixels nor replaced.
"""
import argparse
import json
import time
from pathlib import Path

import numpy as np
import torch
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score, confusion_matrix

from evaluate_spatial_salinas import load_salinas, spatial_split
from models.hyperspectral_hybrid import Hybrid3DCNNDeiT


def evaluate(cube, labels, args):
    torch.manual_seed(args.seed)
    rng = np.random.default_rng(args.seed)
    split, blocks = spatial_split(labels, args.block_size, seed=args.seed)
    device = torch.device(args.device)
    if args.device == "cpu":
        torch.set_num_threads(args.threads)
    training_spectra = cube[split == 1].astype(np.float64)
    mean = training_spectra.mean(axis=0)
    std = np.maximum(training_spectra.std(axis=0), 1e-6)
    del training_spectra
    # Train-only statistics; all evaluated patches stay inside their split.
    normalized = ((cube - mean) / std).astype(np.float32)
    def sample(code, cap):
        coords = np.argwhere(split == code)
        if cap and len(coords) > cap:
            coords = coords[rng.choice(len(coords), cap, replace=False)]
        return coords
    train = sample(1, args.train_cap)
    val = sample(2, args.eval_cap)
    test = sample(3, args.eval_cap)
    def batches(coords, shuffle=False):
        if shuffle:
            coords = coords[rng.permutation(len(coords))]
        for i in range(0, len(coords), args.batch_size):
            xy = coords[i:i+args.batch_size]
            patches = np.stack([normalized[r-4:r+5,c-4:c+5].transpose(2,0,1) for r,c in xy])
            x = torch.from_numpy(patches[:, None]).to(device)
            y = torch.from_numpy(labels[xy[:,0],xy[:,1]].astype(np.int64)-1).to(device)
            yield x, y
    model = Hybrid3DCNNDeiT(cnn_checkpoint_path=None, deit_dir=str(args.deit_dir),
                           load_pretrained_deit=False).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr)
    criterion = torch.nn.CrossEntropyLoss()
    classes = np.arange(1,17)
    def metrics(coords):
        model.eval()
        actual, predicted = [], []
        with torch.inference_mode():
            for x, y in batches(coords):
                actual.extend((y.cpu().numpy()+1).tolist())
                predicted.extend((model(x).argmax(1).cpu().numpy()+1).tolist())
        return {"pixels":len(actual), "accuracy":float(accuracy_score(actual,predicted)),
                "balanced_accuracy_present_classes":float(balanced_accuracy_score(actual,predicted)),
                "macro_f1_present_classes":float(f1_score(actual,predicted,labels=np.unique(actual),average="macro",zero_division=0)),
                "support": {str(c):int(np.count_nonzero(np.array(actual)==c)) for c in classes},
                "confusion_matrix":confusion_matrix(actual,predicted,labels=classes).tolist()}
    started = time.perf_counter()
    trace = []
    # Keep the best validation epoch only; the test set is evaluated once.
    best_score, best_state = -1, None
    for epoch in range(args.epochs):
        model.train()
        losses = []
        for x,y in batches(train, shuffle=True):
            optimizer.zero_grad(set_to_none=True)
            loss = criterion(model(x),y)
            loss.backward()
            optimizer.step()
            losses.append(float(loss.detach()))
        m = metrics(val)
        trace.append({"epoch":epoch+1,"loss":float(np.mean(losses)),"validation_accuracy":m["accuracy"]})
        print(trace[-1], flush=True)
        if m["accuracy"] > best_score:
            best_score = m["accuracy"]
            best_state = {k:v.detach().cpu().clone() for k,v in model.state_dict().items()}
    model.load_state_dict(best_state)
    return {"dataset":"Salinas corrected","model":"Fresh hybrid 3D-CNN + DeiT (random initialization)",
            "production_checkpoint_used":False,"device":str(device),"seed":args.seed,
            "block_size":args.block_size,"patch_size":9,"blocks":dict(zip(("train","validation","test"),blocks)),
            "normalization":"Training centers only","epochs":args.epochs,
            "split_available_pixels":{name:int((split==i).sum()) for i,name in enumerate(("train","validation","test"),1)},
            "train_cap":args.train_cap,"eval_cap":args.eval_cap,"sampled_train_pixels":len(train),
            "train_sample_support":{str(c):int((labels[train[:,0],train[:,1]]==c).sum()) for c in classes},
            "training_trace":trace,"validation":metrics(val),"test":metrics(test),
            "elapsed_seconds":round(time.perf_counter()-started,3),
            "limitation":"Single scene; disjoint patch footprints, not external geographic evaluation."}


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cube",required=True,type=Path)
    p.add_argument("--labels",required=True,type=Path)
    p.add_argument("--deit-dir",type=Path,default=Path(__file__).resolve().parent.parent/"models/terraspectra_deit_tiny_best")
    p.add_argument("--report",required=True,type=Path)
    p.add_argument("--device",choices=["cpu","cuda","mps"],default="cpu")
    p.add_argument("--epochs",type=int,default=2)
    p.add_argument("--train-cap",type=int,default=512,help="0 uses all training centers")
    p.add_argument("--eval-cap",type=int,default=512,help="0 uses all validation and test centers")
    p.add_argument("--batch-size",type=int,default=8)
    p.add_argument("--block-size",type=int,default=32)
    p.add_argument("--seed",type=int,default=42)
    p.add_argument("--threads",type=int,default=3)
    p.add_argument("--lr",type=float,default=0.0003)
    a=p.parse_args()
    if min(a.epochs,a.batch_size,a.threads)<1 or min(a.train_cap,a.eval_cap)<0 or not a.lr>0:
        p.error("Invalid training parameters")
    cube,labels=load_salinas(a.cube,a.labels)
    results=evaluate(cube,labels,a)
    a.report.parent.mkdir(parents=True,exist_ok=True)
    a.report.write_text(json.dumps(results,indent=2)+"\n")
    print(json.dumps(results,indent=2))
