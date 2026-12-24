"""Baseline de persistance pour la prevision mensuelle."""

import numpy as np


class BaselinePersistence:

    def predict(self, data):

        if "lag_1" not in data.columns:
            raise ValueError("Variable lag_1 absente")

        values = data["lag_1"].to_numpy(dtype=float)

        if len(values) == 0:
            raise ValueError("Dataset vide")

        if not np.isfinite(values).all():
            raise ValueError("Prix historiques invalides")

        if (values <= 0).any():
            raise ValueError("Prix non positifs")

        return values.copy()
