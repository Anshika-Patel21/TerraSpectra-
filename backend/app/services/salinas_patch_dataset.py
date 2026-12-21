"""Bounded 204-band patch extraction shared by hyperspectral training and audit."""
import numpy as np
import torch
from torch.utils.data import Dataset


def reflect_indices(center, radius, length):
    """Match np.pad(mode='reflect') without padding the entire scene."""
    if length < 2:
        raise ValueError("Spatial dimensions must be at least two")
    period = 2 * (length - 1)
    indices = np.arange(center - radius, center + radius + 1) % period
    return np.where(indices < length, indices, period - indices)


class SalinasPatchDataset(Dataset):
    """Keep one scene reference; allocate only one contiguous patch per item."""

    def __init__(self, cube, coordinates, labels, patch_size=9):
        self.cube = np.asarray(cube)
        self.coordinates = np.asarray(coordinates)
        self.labels = np.asarray(labels)
        if self.cube.ndim != 3 or self.cube.shape[2] != 204 or min(self.cube.shape[:2]) < 2:
            raise ValueError("Expected a spatial cube with 204 bands")
        if patch_size < 1 or patch_size % 2 == 0:
            raise ValueError("Patch size must be a positive odd number")
        if (self.coordinates.ndim != 2 or self.coordinates.shape[1] != 2
                or len(self.coordinates) != len(self.labels) or self.labels.ndim != 1
                or not np.issubdtype(self.coordinates.dtype, np.integer)):
            raise ValueError("Expected matching integer row/column coordinates and labels")
        if np.any(self.coordinates < 0) or np.any(self.coordinates >= self.cube.shape[:2]):
            raise ValueError("Coordinates outside the cube")
        self.patch_size = patch_size

    def __len__(self):
        return len(self.labels)

    def __getitem__(self, index):
        row, col = self.coordinates[index]
        radius = self.patch_size // 2
        height, width = self.cube.shape[:2]
        if radius <= row < height - radius and radius <= col < width - radius:
            patch = self.cube[row-radius:row+radius+1, col-radius:col+radius+1]
        else:
            rows = reflect_indices(row, radius, height)
            cols = reflect_indices(col, radius, width)
            patch = self.cube[rows[:, None], cols[None, :], :]
        patch = np.ascontiguousarray(patch.transpose(2, 0, 1)[None], dtype=np.float32)
        return torch.from_numpy(patch), torch.tensor(self.labels[index], dtype=torch.long)
