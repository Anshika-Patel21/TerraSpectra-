import numpy as np
from sklearn.decomposition import PCA


class HyperspectralPCA:

    def __init__(self, n_components=30):
        self.n_components = n_components
        self.pca = PCA(
            n_components=n_components,
            svd_solver="randomized",
            random_state=42
        )

    def fit_transform(self, cube):
        """
        Reduce hyperspectral spectral bands using PCA.

        Input:  (height, width, bands)
        Output: (height, width, n_components)
        """

        if cube.ndim != 3:
            raise ValueError(
                "Input cube must be a 3D array."
            )

        height, width, bands = cube.shape

        if self.n_components > bands:
            raise ValueError(
                "Components cannot exceed spectral bands."
            )

        pixels = cube.reshape(-1, bands)

        if not np.isfinite(pixels).all():
            raise ValueError(
                "Input contains NaN or infinite values."
            )

        reduced = self.pca.fit_transform(pixels)

        reduced_cube = reduced.reshape(
            height,
            width,
            self.n_components
        )

        return reduced_cube.astype(np.float32)

    def explained_variance(self):
        return {
            "explained_variance_ratio": (
                self.pca.explained_variance_ratio_.tolist()
            ),
            "total_explained_variance": float(
                self.pca.explained_variance_ratio_.sum()
            )
        }