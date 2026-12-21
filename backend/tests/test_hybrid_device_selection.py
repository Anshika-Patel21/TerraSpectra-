import unittest
from unittest.mock import patch

import numpy as np
import torch

from app.services.hyperspectral_hybrid_adapter import HyperspectralHybridAdapter


class TestHybridDeviceSelection(unittest.TestCase):
    def test_cpu_override(self):
        with patch.dict("os.environ", {"TERRASPECTRA_DEVICE": "cpu"}):
            self.assertEqual(HyperspectralHybridAdapter().device.type, "cpu")

    def test_explicit_benchmark_choice_overrides_environment(self):
        with patch.dict("os.environ", {"TERRASPECTRA_DEVICE": "invalid"}):
            self.assertEqual(HyperspectralHybridAdapter(device="cpu").device.type, "cpu")

    def test_auto_device_priority(self):
        with patch("torch.backends.mps.is_available", return_value=True), \
             patch("torch.cuda.is_available", return_value=True):
            self.assertEqual(HyperspectralHybridAdapter(device="auto").device.type, "mps")
        with patch("torch.backends.mps.is_available", return_value=False), \
             patch("torch.cuda.is_available", return_value=True):
            self.assertEqual(HyperspectralHybridAdapter(device="auto").device.type, "cuda")
        with patch("torch.backends.mps.is_available", return_value=False), \
             patch("torch.cuda.is_available", return_value=False):
            self.assertEqual(HyperspectralHybridAdapter(device="auto").device.type, "cpu")

    def test_unavailable_and_invalid_requests(self):
        with patch("torch.backends.mps.is_available", return_value=False):
            with self.assertRaisesRegex(RuntimeError, "MPS"):
                HyperspectralHybridAdapter(device="mps")
        with patch("torch.cuda.is_available", return_value=False):
            with self.assertRaisesRegex(RuntimeError, "CUDA"):
                HyperspectralHybridAdapter(device="cuda")
        with self.assertRaises(ValueError):
            HyperspectralHybridAdapter(device="invalid")

    def test_external_statistics_validation(self):
        adapter = HyperspectralHybridAdapter(device="cpu")
        adapter.model = torch.nn.Identity()
        cube = np.zeros((5, 5, 204), dtype=np.float32)
        for stats in [(np.zeros(203), np.ones(204)),
                      (np.zeros(204), -np.ones(204)),
                      (np.full(204, np.nan), np.ones(204))]:
            with self.subTest(stats_shape=stats[0].shape):
                with self.assertRaisesRegex(ValueError, "normalization statistics"):
                    adapter.predict_pixels(cube, [(0, 0)], normalization_stats=stats)
