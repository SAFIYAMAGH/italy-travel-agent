# M4 - Accommodation Price Forecasting

## 1. Objective

Predict the average nightly accommodation rate for the
following month in Rome, Florence and Milan.

## 2. Data sources

Target variable: native_rate_avg.
Frequency: monthly.

AirROI sample analysis:
- 3,525 initial observations.
- 299 distinct city-listing combinations.
- 290 complete temporal series.
- 3,480 observations after complete-series filtering.
- Period: November 2025 to October 2026.

AirROI authorization is pending.
No model has been trained on AirROI data.

## 3. Experimental methodology

- Lookback window: 3 months.
- Forecast horizon: 1 month.
- Random seed: 42.
- Training targets: February to June 2026.
- Validation targets: July to August 2026.
- Test targets: September to October 2026.

Expected AirROI pilot dataset:
- Training: 1,450 sequences.
- Validation: 580 sequences.
- Test: 580 sequences.

The evaluation uses rolling one-step-ahead predictions,
with historical observations available at prediction time.

## 4. Models

| Model | Initial architecture |
|---|---|
| Baseline Mean | Three-month moving average |
| XGBoost | 100 trees, maximum depth 3 |
| LSTM | One recurrent layer, 16 hidden units |
| Transformer | One encoder, dimension 16, two attention heads |

Neural network normalization uses training statistics only.

## 5. Evaluation metrics

- MAE: Mean Absolute Error.
- RMSE: Root Mean Squared Error.
- MAPE: Mean Absolute Percentage Error.

Model selection uses validation MAE.
The selected model is then evaluated on the test set.

## 6. Synthetic experiment

The technical experiment uses:
- 3 cities.
- 30 fictional accommodations.
- 360 monthly observations.
- 270 temporal sequences.
- 150 training sequences.
- 60 validation sequences.
- 60 test sequences.

Initial synthetic validation results:

| Model | MAE | RMSE | MAPE (%) |
|---|---:|---:|---:|
| XGBoost | 8.9497 | 11.5573 | 7.9270 |
| Transformer | 9.6292 | 13.2282 | 8.8206 |
| Baseline Mean | 12.3383 | 13.9097 | 9.2165 |
| LSTM | 17.2151 | 21.9888 | 15.9027 |

Selected model: XGBoost.

Synthetic test results:
- MAE: 13.4740
- RMSE: 15.5181
- MAPE: 10.0716%

These results validate the technical pipeline only.
They do not establish real-world forecasting accuracy.

## 7. Installation

```powershell
python -m pip install -r requirements-ml.txt
python -m pip install -r requirements-ml-cpu.txt
python -m pip check
```

Validated environment:
- Windows
- Python 3.13.16
- PyTorch 2.15.0+cpu
- XGBoost 3.4.1
- Scikit-learn 1.9.1

## 8. Execution

```powershell
python -m pytest ml/tests/ -v
python -m ml.train_pipeline
python -m ml.save_artifacts
```

Use the run identifier printed by save_artifacts.

```powershell
$runId = "REPLACE_WITH_RUN_ID"

python -m ml.predict_synthetic --run-id $runId
python -m ml.export_predictions --run-id $runId
python -m ml.check_predictions --run-id $runId
```

## 9. Generated artifacts

Each saved synthetic experiment contains:
- Four serialized Joblib models.
- validation_metrics.csv
- experiment.json
- predictions.csv (after running the export command).

Generated models and results are excluded from Git.

Only trusted, locally generated Joblib files should be loaded.

## 10. Quality assurance

Validated on December 7, 2026:
- 65 unit and integration tests passed.
- 20 prediction quality checks passed.
- Four models saved and reloaded successfully.
- 300 synthetic predictions exported.
- Dynamic experiment identifiers verified.
- Prediction without retraining verified.

## 11. Limitations

- AirROI authorization is pending.
- Local currency and target semantics require confirmation.
- Twelve monthly observations per listing are insufficient
  to establish robust annual seasonality.
- Complete-series filtering introduces survivorship bias.
- Training and testing include the same listing identities.
- Generalization to unseen accommodations is not evaluated.
- Hyperparameters have not been optimized.
- Dependency versions are not exhaustively locked.
- Synthetic models are not production-ready.

## 12. Remaining work

- Confirm AirROI academic usage authorization.
- Obtain a longer historical dataset if possible.
- Implement the real-data training pipeline.
- Optimize hyperparameters using validation data.
- Conduct final independent testing.
- Visualize forecasting performance in Power BI.
- Integrate the validated forecasting model with the agent.

## 13. Status

Synthetic technical prototype: validated.
Real-data scientific evaluation: pending.
Production integration: pending.
