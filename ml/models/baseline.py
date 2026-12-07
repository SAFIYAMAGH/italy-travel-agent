import numpy as np

from ml.prepare_sequences import CONFIG


class BaselineMean:

    def __init__(self):
        self.lookback = CONFIG["lookback"]

    def predict(self, data):

        columns = [
            f"lag_{i}"
            for i in range(1, self.lookback + 1)
        ]

        values = data[columns].to_numpy(dtype=float)

        if len(values) == 0:
            raise ValueError("Dataset vide")

        if not np.isfinite(values).all():
            raise ValueError("Prix historiques invalides")

        if (values <= 0).any():
            raise ValueError("Prix non positifs")

        return np.mean(values, axis=1)
