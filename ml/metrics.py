import numpy as np


def evaluate_predictions(y_true, y_pred):

    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)

    if y_true.shape != y_pred.shape:
        raise ValueError("Dimensions incompatibles")

    if y_true.ndim != 1 or y_true.size == 0:
        raise ValueError("Vecteurs invalides ou vides")

    if not np.isfinite(y_true).all():
        raise ValueError("Valeurs reelles invalides")

    if not np.isfinite(y_pred).all():
        raise ValueError("Predictions invalides")

    if (y_true <= 0).any():
        raise ValueError("Prix reels non positifs")

    errors = y_true - y_pred

    mae = np.mean(np.abs(errors))

    rmse = np.sqrt(np.mean(errors ** 2))

    mape = np.mean(np.abs(errors / y_true)) * 100

    return {
        "MAE": float(mae),
        "RMSE": float(rmse),
        "MAPE": float(mape)
    }
