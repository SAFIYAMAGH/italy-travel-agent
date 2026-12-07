import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

from ml.prepare_sequences import CONFIG


class LSTMNetwork(nn.Module):

    def __init__(self, hidden_size=16):
        super().__init__()

        self.lstm = nn.LSTM(
            input_size=1,
            hidden_size=hidden_size,
            num_layers=1,
            batch_first=True
        )

        self.output = nn.Linear(hidden_size, 1)

    def forward(self, x):
        output, _ = self.lstm(x)

        return self.output(output[:, -1, :]).squeeze(-1)


class LSTMModel:

    def __init__(
        self,
        hidden_size=16,
        epochs=50,
        batch_size=32,
        learning_rate=0.001
    ):

        self.lookback = CONFIG["lookback"]
        self.seed = CONFIG["random_seed"]

        self.epochs = epochs
        self.batch_size = batch_size
        self.learning_rate = learning_rate

        self.features = [
            f"lag_{i}"
            for i in range(self.lookback, 0, -1)
        ]

        self.device = torch.device("cpu")

        torch.manual_seed(self.seed)

        self.model = LSTMNetwork(
            hidden_size=hidden_size
        ).to(self.device)

        self.is_fitted = False
        self.loss_history = []

    def _prepare_features(self, data):

        X = data[self.features].to_numpy(dtype=np.float32)

        if len(X) == 0:
            raise ValueError("Dataset vide")

        if not np.isfinite(X).all():
            raise ValueError("Prix historiques invalides")

        if (X <= 0).any():
            raise ValueError("Prix historiques non positifs")

        return X

    def fit(self, train_data):

        X = self._prepare_features(train_data)
        y = train_data["target"].to_numpy(dtype=np.float32)

        if not np.isfinite(y).all():
            raise ValueError("Valeurs cibles invalides")

        if (y <= 0).any():
            raise ValueError("Prix cibles non positifs")

        self.x_mean = float(X.mean())
        self.x_std = max(float(X.std()), 1e-8)

        self.y_mean = float(y.mean())
        self.y_std = max(float(y.std()), 1e-8)

        X = (X - self.x_mean) / self.x_std
        y = (y - self.y_mean) / self.y_std

        X_tensor = torch.tensor(
            X, dtype=torch.float32
        ).unsqueeze(-1)

        y_tensor = torch.tensor(
            y, dtype=torch.float32
        )

        dataset = TensorDataset(X_tensor, y_tensor)

        generator = torch.Generator()
        generator.manual_seed(self.seed)

        loader = DataLoader(
            dataset,
            batch_size=self.batch_size,
            shuffle=True,
            generator=generator
        )

        optimizer = torch.optim.Adam(
            self.model.parameters(),
            lr=self.learning_rate
        )

        criterion = nn.MSELoss()

        self.loss_history = []
        self.model.train()

        for epoch in range(self.epochs):

            total_loss = 0.0

            for X_batch, y_batch in loader:

                X_batch = X_batch.to(self.device)
                y_batch = y_batch.to(self.device)

                optimizer.zero_grad()

                predictions = self.model(X_batch)

                loss = criterion(predictions, y_batch)

                loss.backward()

                torch.nn.utils.clip_grad_norm_(
                    self.model.parameters(), 1.0
                )

                optimizer.step()

                total_loss += loss.item() * len(X_batch)

            self.loss_history.append(
                total_loss / len(dataset)
            )

        self.is_fitted = True

        return self

    def predict(self, data):

        if not self.is_fitted:
            raise RuntimeError("Modele non entraine")

        X = self._prepare_features(data)

        X = (X - self.x_mean) / self.x_std

        X_tensor = torch.tensor(
            X, dtype=torch.float32
        ).unsqueeze(-1).to(self.device)

        self.model.eval()

        with torch.no_grad():
            predictions = self.model(X_tensor)

        predictions = predictions.cpu().numpy()

        predictions = (
            predictions * self.y_std + self.y_mean
        )

        return np.maximum(predictions, 0.01)
