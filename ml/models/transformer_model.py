import torch
from torch import nn

from ml.models.lstm_model import LSTMModel


class TransformerNetwork(nn.Module):

    def __init__(
        self,
        lookback=3,
        d_model=16,
        nhead=2,
        num_layers=1,
        dropout=0.1
    ):

        super().__init__()

        self.input_projection = nn.Linear(
            1, d_model
        )

        self.position_encoding = nn.Parameter(
            torch.zeros(1, lookback, d_model)
        )

        nn.init.normal_(
            self.position_encoding,
            mean=0.0,
            std=0.02
        )

        encoder_layer = nn.TransformerEncoderLayer(
            d_model=d_model,
            nhead=nhead,
            dim_feedforward=32,
            dropout=dropout,
            activation="gelu",
            batch_first=True
        )

        self.encoder = nn.TransformerEncoder(
            encoder_layer,
            num_layers=num_layers
        )

        self.output = nn.Linear(d_model, 1)

    def forward(self, x):

        x = self.input_projection(x)

        x = x + self.position_encoding[:, :x.size(1), :]

        x = self.encoder(x)

        return self.output(
            x[:, -1, :]
        ).squeeze(-1)


class TransformerModel(LSTMModel):

    def __init__(
        self,
        d_model=16,
        nhead=2,
        num_layers=1,
        dropout=0.1,
        epochs=50,
        batch_size=32,
        learning_rate=0.001
    ):

        super().__init__(
            epochs=epochs,
            batch_size=batch_size,
            learning_rate=learning_rate
        )

        torch.manual_seed(self.seed)

        self.model = TransformerNetwork(
            lookback=self.lookback,
            d_model=d_model,
            nhead=nhead,
            num_layers=num_layers,
            dropout=dropout
        ).to(self.device)
