CREATE SCHEMA IF NOT EXISTS forecast;

CREATE TABLE IF NOT EXISTS forecast.model_run (
    run_id VARCHAR PRIMARY KEY,
    data_source VARCHAR NOT NULL,
    source_url VARCHAR NOT NULL,
    target_name VARCHAR NOT NULL,
    best_model VARCHAR NOT NULL,
    selection_metric VARCHAR NOT NULL,
    lookback INTEGER NOT NULL,
    forecast_horizon INTEGER NOT NULL,
    train_size INTEGER NOT NULL,
    validation_size INTEGER NOT NULL,
    test_size INTEGER NOT NULL,
    history_start DATE NOT NULL,
    history_end DATE NOT NULL,
    test_mae DOUBLE NOT NULL,
    test_rmse DOUBLE NOT NULL,
    test_mape DOUBLE NOT NULL,
    sequence_sha256 VARCHAR NOT NULL,
    experiment_sha256 VARCHAR NOT NULL,
    production_ready BOOLEAN NOT NULL
);

CREATE TABLE IF NOT EXISTS forecast.city_month_history (
    run_id VARCHAR NOT NULL,
    city_id INTEGER NOT NULL,
    month DATE NOT NULL,
    observations INTEGER NOT NULL CHECK (observations > 0),
    mean_price DOUBLE NOT NULL CHECK (mean_price > 0),
    median_price DOUBLE NOT NULL CHECK (median_price > 0),
    PRIMARY KEY (run_id, city_id, month)
);

CREATE TABLE IF NOT EXISTS forecast.validation_metrics (
    run_id VARCHAR NOT NULL,
    model VARCHAR NOT NULL,
    observations INTEGER NOT NULL CHECK (observations > 0),
    mae DOUBLE NOT NULL CHECK (mae >= 0),
    rmse DOUBLE NOT NULL CHECK (rmse >= 0),
    mape DOUBLE NOT NULL CHECK (mape >= 0),
    PRIMARY KEY (run_id, model)
);

CREATE TABLE IF NOT EXISTS forecast.test_city_metrics (
    run_id VARCHAR NOT NULL,
    city_id INTEGER NOT NULL,
    model VARCHAR NOT NULL,
    observations INTEGER NOT NULL CHECK (observations > 0),
    mae DOUBLE NOT NULL CHECK (mae >= 0),
    rmse DOUBLE NOT NULL CHECK (rmse >= 0),
    mape DOUBLE NOT NULL CHECK (mape >= 0),
    PRIMARY KEY (run_id, city_id)
);

CREATE TABLE IF NOT EXISTS forecast.city_month_evaluation (
    run_id VARCHAR NOT NULL,
    city_id INTEGER NOT NULL,
    target_month DATE NOT NULL,
    model VARCHAR NOT NULL,
    observations INTEGER NOT NULL CHECK (observations > 0),
    observed_mean DOUBLE NOT NULL CHECK (observed_mean > 0),
    predicted_mean DOUBLE NOT NULL CHECK (predicted_mean > 0),
    PRIMARY KEY (run_id, city_id, target_month)
);
