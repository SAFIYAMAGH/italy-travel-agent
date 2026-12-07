import numpy as np

from xgboost import XGBRegressor
from ml.prepare_sequences import CONFIG


class XGBoostModel:

    def __init__(self):

        self.lookback = CONFIG["lookback"]

        self.features = [
            f"lag_{i}"
            for i in range(1, self.lookback + 1)
        ]

        self.is_fitted = False

        self.model = XGBRegressor(
            objective="reg:squarederror",
            n_estimators=100,
            max_depth=3,
            learning_rate=0.05,
            subsample=0.8,
            colsample_bytree=1.0,
            reg_alpha=0.1,
            reg_lambda=1.0,
            random_state=CONFIG["random_seed"],
            tree_method="hist",
            device="cpu",
            n_jobs=2
        )

    def _prepare_features(self, data):

        X = data[self.features].to_numpy(dtype=float)

        if len(X) == 0:
            raise ValueError("Dataset vide")

        if not np.isfinite(X).all():
            raise ValueError("Prix historiques invalides")

        if (X <= 0).any():
            raise ValueError("Prix historiques non positifs")

        return X

    def fit(self, train_data):

        X = self._prepare_features(train_data)
        y = train_data["target"].to_numpy(dtype=float)

        if not np.isfinite(y).all():
            raise ValueError("Valeurs cibles invalides")

        if (y <= 0).any():
            raise ValueError("Prix cibles non positifs")

        self.model.fit(X, y)

        self.is_fitted = True

        return self

    def predict(self, data):

        if not self.is_fitted:
            raise RuntimeError("Modele non entraine")

        X = self._prepare_features(data)

        predictions = self.model.predict(X)

        return np.maximum(predictions, 0.01)
