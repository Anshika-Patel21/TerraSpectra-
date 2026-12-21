import csv
import tempfile
import unittest
from pathlib import Path

import numpy as np
import rasterio
from scipy.ndimage import binary_dilation
from rasterio.transform import from_origin

from evaluate_spatial_salinas import spatial_split, synthetic_fixture, run
from preprocess_disease_hsi import preprocess, REQUIRED


class TestSpatialEvaluation(unittest.TestCase):
    def test_no_shared_patch_pixels_and_all_groups_disjoint(self):
        cube, labels = synthetic_fixture()
        split, groups = spatial_split(labels)
        support = [binary_dilation(split == i, structure=np.ones((9, 9))) for i in (1,2,3)]
        for i in range(3):
            for j in range(i):
                self.assertFalse((support[i]&support[j]).any())
                self.assertFalse(set(groups[i])&set(groups[j]))
        report, other = run(cube,labels,synthetic=True)
        np.testing.assert_array_equal(split,other)
        self.assertTrue(report["not_hybrid_checkpoint_evaluation"])


class TestDiseasePreparation(unittest.TestCase):
    def test_envi_mask_group_split_training_only_pca(self):
        rng=np.random.default_rng(42)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            np.savetxt(root/"waves.csv",np.arange(500,524),delimiter=",")
            rows=[]
            profile=dict(width=12,height=10,crs="EPSG:32643",transform=from_origin(500000,2500000,1,1))
            for group in range(6):
                for label in ("healthy","infected"):
                    name=f"{group}-{label}"
                    cube=root/(name+".dat")
                    mask=root/(name+".tif")
                    with rasterio.open(cube,"w",driver="ENVI",count=24,dtype="float32",**profile) as dst:
                        dst.write(rng.uniform(.1,.8,(24,10,12)).astype("float32"))
                    with rasterio.open(mask,"w",driver="GTiff",count=1,dtype="uint8",**profile) as dst:
                        m=np.zeros((10,12),np.uint8)
                        m[1:9,1:11]=1
                        dst.write(m,1)
                    rows.append(dict(sample_id=name,cube=cube.name,mask=mask.name,wavelengths_nm="waves.csv",
                                     label=label,group_id=str(group),capture_date="2026-01-01"))
            manifest=root/"manifest.csv"
            with manifest.open("w",newline="") as f:
                writer=csv.DictWriter(f,fieldnames=sorted(REQUIRED))
                writer.writeheader()
                writer.writerows(rows)
            report=preprocess(manifest,root/"output",max_pixels=20,components=5)
            self.assertEqual(report["sampled_pixels"],240)
            with np.load(root/"output/prepared.npz",allow_pickle=False) as data:
                self.assertEqual(data["pca_scores"].shape,(240,5))
                train=data["split"]=="train"
                np.testing.assert_allclose(data["scaler_mean"],data["spectra"][train].mean(axis=0),rtol=1e-5)
                groups=[set(data["group_id"][data["split"]==s]) for s in ("train","validation","test")]
                self.assertTrue(all(not (groups[i]&groups[j]) for i in range(3) for j in range(i)))
                self.assertEqual(len(data["wavelengths_nm"]),24)
                self.assertTrue(np.isfinite(data["pca_scores"]).all())
