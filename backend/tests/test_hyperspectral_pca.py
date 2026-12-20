import unittest

import numpy as np

from app.services.hyperspectral_pca import HyperspectralPCA


class TestHyperspectralPCA(unittest.TestCase):
    def test_reduction_and_explained_variance(self):
        rng = np.random.default_rng(42)
        cube = rng.random((8, 8, 12), dtype=np.float32)
        pca = HyperspectralPCA(n_components=3)
        reduced = pca.fit_transform(cube)
        self.assertEqual(reduced.shape, (8, 8, 3))
        self.assertEqual(reduced.dtype, np.float32)
        self.assertTrue(np.isfinite(reduced).all())
        stats = pca.explained_variance()
        ratios = stats["explained_variance_ratio"]
        self.assertEqual(len(ratios), 3)
        self.assertAlmostEqual(sum(ratios), stats["total_explained_variance"], places=6)
        self.assertGreater(stats["total_explained_variance"], 0)
        self.assertLessEqual(stats["total_explained_variance"], 1.000001)

    def test_reject_invalid_cube_shape(self):
        with self.assertRaisesRegex(ValueError, "3D array"):
            HyperspectralPCA(2).fit_transform(np.zeros((4, 4)))

    def test_reject_excess_components(self):
        with self.assertRaisesRegex(ValueError, "spectral bands"):
            HyperspectralPCA(5).fit_transform(np.zeros((4, 4, 4)))

    def test_reject_nonfinite_cube(self):
        cube = np.ones((4, 4, 4), dtype=np.float32)
        cube[0, 0, 0] = np.nan
        with self.assertRaisesRegex(ValueError, "NaN or infinite"):
            HyperspectralPCA(2).fit_transform(cube)


if __name__ == "__main__":
    unittest.main()
