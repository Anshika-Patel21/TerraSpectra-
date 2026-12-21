import unittest

import numpy as np
import torch
from torch.utils.data import DataLoader

from app.services.salinas_patch_dataset import SalinasPatchDataset


class TestSalinasPatchDataset(unittest.TestCase):
    def test_exact_padded_reference_interior_and_all_edges(self):
        cube = np.random.default_rng(42).normal(size=(13, 15, 204)).astype(np.float32)
        coords = np.array([(r, c) for r in range(13) for c in range(15)])
        labels = np.arange(len(coords)) % 16
        ds = SalinasPatchDataset(cube, coords, labels)
        self.assertIs(ds.cube, cube)
        padded = np.pad(cube, ((4, 4), (4, 4), (0, 0)), mode="reflect")
        for i, (r, c) in enumerate(coords):
            patch, label = ds[i]
            reference = padded[r:r+9, c:c+9].transpose(2, 0, 1)[None]
            np.testing.assert_array_equal(patch.numpy(), reference)
            self.assertEqual(label.item(), labels[i])
            self.assertTrue(patch.is_contiguous())
        x, y = next(iter(DataLoader(ds, batch_size=64)))
        self.assertEqual(tuple(x.shape), (64, 1, 204, 9, 9))
        self.assertEqual(x.dtype, torch.float32)
        self.assertEqual(tuple(y.shape), (64,))

    def test_small_cube_reflects_repeatedly(self):
        cube = np.arange(2*3*204, dtype=np.float32).reshape(2, 3, 204)
        ds = SalinasPatchDataset(cube, [[0, 0], [1, 2]], [0, 1])
        padded = np.pad(cube, ((4, 4), (4, 4), (0, 0)), mode="reflect")
        for i, (r, c) in enumerate(ds.coordinates):
            np.testing.assert_array_equal(ds[i][0].numpy(),
                                          padded[r:r+9,c:c+9].transpose(2,0,1)[None])

    def test_invalid_coordinates_and_patch_size(self):
        cube = np.zeros((9, 9, 204), dtype=np.float32)
        for coords in ([[-1, 0]], [[9, 0]], [[0.5, 0]]):
            with self.assertRaises(ValueError):
                SalinasPatchDataset(cube, coords, [0])
        with self.assertRaises(ValueError):
            SalinasPatchDataset(cube, [[0, 0]], [0], patch_size=8)
