"""Manifest-driven reflectance preparation for real labelled leaf HSI.

Supports ENVI (.dat/.hdr via rasterio) and TIFF rasters with explicit binary
leaf/ROI masks, wavelength lists in nm, disease labels and plant/group IDs.
Fits scaling and PCA on training groups only. Never infers disease labels.
"""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
import rasterio
from rasterio.windows import Window
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

REQUIRED = {"sample_id", "cube", "mask", "wavelengths_nm", "label", "group_id", "capture_date"}


def read_manifest(path):
    path = Path(path)
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not REQUIRED.issubset(reader.fieldnames or []):
            raise ValueError(f"Manifest requires columns: {sorted(REQUIRED)}")
        rows = list(reader)
    if not rows or any(not (r.get(k) or "").strip() for r in rows for k in REQUIRED):
        raise ValueError("Every required manifest field must be nonempty")
    if len({r["sample_id"] for r in rows}) != len(rows):
        raise ValueError("Sample IDs must be unique")
    for r in rows:
        for key in ("cube", "mask", "wavelengths_nm"):
            r[key] = str((path.parent / r[key]).resolve())
    if len({r["cube"] for r in rows}) != len(rows):
        raise ValueError("Each cube must be listed once; use separate audited ROI cubes")
    return rows


def group_split(rows, seed=42):
    groups = np.array(sorted({r["group_id"] for r in rows}))
    labels = sorted({r["label"] for r in rows})
    if len(groups) < 3 or len(labels) < 2:
        raise ValueError("At least three independent groups and two labelled classes required")
    hist = np.array([[sum(r["group_id"]==g and r["label"]==l for r in rows)
                      for l in labels] for g in groups])
    rng = np.random.default_rng(seed)
    n = max(1, round(len(groups)*.2))
    best = None
    for _ in range(512):
        order = rng.permutation(len(groups))
        parts = [order[2*n:], order[n:2*n], order[:n]]
        counts = np.stack([hist[p].sum(axis=0) for p in parts])
        score = 10*np.count_nonzero(counts[0]==0)+np.count_nonzero(counts[1:]==0)
        if best is None or score < best[0]:
            best = score, parts
    if np.any(hist[best[1][0]].sum(axis=0)==0):
        raise ValueError("Unable to place every class in training; acquire additional independent groups")
    return {g: name for name,p in zip(("train","validation","test"),best[1]) for g in groups[p]}


def sample_reflectance(row, max_pixels, rng):
    wavelengths = np.atleast_1d(np.loadtxt(row["wavelengths_nm"], delimiter=",", dtype=np.float64))
    if wavelengths.ndim != 1 or not np.isfinite(wavelengths).all() or np.any(wavelengths<=0) or np.any(np.diff(wavelengths)<=0):
        raise ValueError("Wavelength file must contain strictly increasing finite nm values, no header")
    spectra, priorities = None, np.empty(0)
    with rasterio.open(row["cube"]) as src, rasterio.open(row["mask"]) as mask:
        if src.count != len(wavelengths) or src.count < 10:
            raise ValueError("Expected hyperspectral cube matching wavelength list")
        if mask.count != 1 or mask.shape != src.shape or mask.transform != src.transform or mask.crs != src.crs:
            raise ValueError("ROI mask must match raster dimensions, transform and CRS")
        for y in range(0,src.height,64):
            for x in range(0,src.width,64):
                win=Window(x,y,min(64,src.width-x),min(64,src.height-y))
                roi=mask.read(1,window=win,masked=True)
                if not np.isin(roi.compressed(),[0,1]).all():
                    raise ValueError("ROI must be a binary 0/1 raster")
                valid=np.asarray(roi.filled(0)==1)
                if not valid.any():
                    continue
                data=src.read(window=win,masked=True,out_dtype="float32")
                valid &= np.isfinite(data.data).all(axis=0)
                valid &= ~np.ma.getmaskarray(data).any(axis=0)
                values=data.data[:,valid].T
                if not len(values):
                    continue
                # Random-priority reservoir: uniform sample across the full ROI,
                # while retaining at most max_pixels spectra between windows.
                scores=rng.random(len(values))
                values=values if spectra is None else np.concatenate([spectra,values])
                scores=np.concatenate([priorities,scores])
                retain=np.argsort(scores)[:max_pixels]
                spectra,priorities=values[retain],scores[retain]
    if spectra is None or not len(spectra):
        raise ValueError(f"No finite labelled ROI pixels in {row['sample_id']}")
    return spectra,wavelengths


def preprocess(manifest, output, *, max_pixels=512, components=15, seed=42):
    if min(max_pixels,components)<1:
        raise ValueError("Positive sample and component counts required")
    rows=read_manifest(manifest)
    assignments=group_split(rows,seed)
    rng=np.random.default_rng(seed)
    arrays,metadata=[],[]
    reference=None
    for row in rows:
        spectra,wavelengths=sample_reflectance(row,max_pixels,rng)
        if reference is None:
            reference=wavelengths
        elif wavelengths.shape!=reference.shape or not np.allclose(wavelengths,reference,rtol=0,atol=.001):
            raise ValueError("Wavelength grids differ; explicitly harmonize sensors first")
        arrays.append(spectra)
        metadata.extend([(row["sample_id"],row["label"],row["group_id"],row["capture_date"],assignments[row["group_id"]])]*len(spectra))
    X=np.vstack(arrays)
    sample_id,label,group_id,capture_date,split=np.array(metadata,dtype=str).T
    train=split=="train"
    scaler=StandardScaler().fit(X[train])
    X_scaled=scaler.transform(X).astype(np.float32)
    if components>min(train.sum(),X.shape[1]):
        raise ValueError("PCA dimensions exceed training data")
    pca=PCA(n_components=components,random_state=seed).fit(X_scaled[train])
    transformed=pca.transform(X_scaled).astype(np.float32)
    output=Path(output)
    output.mkdir(parents=True,exist_ok=True)
    np.savez_compressed(output/"prepared.npz",spectra=X,pca_scores=transformed,wavelengths_nm=reference,
                        sample_id=sample_id,label=label,group_id=group_id,capture_date=capture_date,split=split,
                        scaler_mean=scaler.mean_,scaler_scale=scaler.scale_,
                        pca_mean=pca.mean_,pca_components=pca.components_)
    report={"manifest":str(Path(manifest).name),"groups":assignments,"bands":len(reference),
            "acquisitions":len(rows),"sampled_pixels":len(X),"components":components,
            "seed":seed,"max_pixels_per_acquisition":max_pixels,
            "training_only_scaling_and_pca":True,
            "split_samples":{s:int((split==s).sum()) for s in ("train","validation","test")},
            "label_support":{s:{l:int(((split==s)&(label==l)).sum()) for l in sorted(set(label))}
                             for s in ("train","validation","test")},
            "pca_explained_variance":float(pca.explained_variance_ratio_.sum()),
            "caution":"Labels and independent group IDs come from the audited manifest. This is preprocessing, not disease or future forecasting validation."}
    (output/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest",required=True,type=Path)
    parser.add_argument("--output",required=True,type=Path)
    parser.add_argument("--max-pixels",type=int,default=512)
    parser.add_argument("--components",type=int,default=15)
    parser.add_argument("--seed",type=int,default=42)
    args=parser.parse_args()
    print(json.dumps(preprocess(args.manifest,args.output,max_pixels=args.max_pixels,
                              components=args.components,seed=args.seed),indent=2))
