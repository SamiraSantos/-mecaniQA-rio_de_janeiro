"""Temporal Random Forest training for success and error counts."""
import json
from pathlib import Path
import pandas as pd
from sklearn.ensemble import RandomForestRegressor

FEATURES = ["hour", "day_of_week", "is_weekend", "period_of_day", "hour_sin", "hour_cos"]
for _target in ("sucesso", "erro"):
    FEATURES += [f"{_target}_lag_{n}h" for n in (1, 3, 12, 24)]
    FEATURES += [f"{_target}_media_movel_{n}h" for n in (3, 12, 24)]
    FEATURES += [f"{_target}_std_movel_{n}h" for n in (3, 12, 24)]
    FEATURES += [f"{_target}_diff_1h"]


def add_features(df: pd.DataFrame) -> pd.DataFrame:
    out = df.sort_values("timestamp").reset_index(drop=True).copy()
    ts = pd.to_datetime(out.timestamp, utc=True)
    out["hour"] = ts.dt.hour
    out["day_of_week"] = ts.dt.dayofweek
    out["is_weekend"] = (ts.dt.dayofweek >= 5).astype(int)
    out["period_of_day"] = pd.cut(ts.dt.hour, [-1, 5, 11, 17, 23], labels=[0, 1, 2, 3]).astype(int)
    out["hour_sin"] = __import__("numpy").sin(2 * __import__("numpy").pi * ts.dt.hour / 24)
    out["hour_cos"] = __import__("numpy").cos(2 * __import__("numpy").pi * ts.dt.hour / 24)
    for target in ("sucesso", "erro"):
        for lag in (1, 3, 12, 24):
            out[f"{target}_lag_{lag}h"] = out[target].shift(lag)
        shifted = out[target].shift(1)
        for window in (3, 12, 24):
            out[f"{target}_media_movel_{window}h"] = shifted.rolling(window, min_periods=window).mean()
            out[f"{target}_std_movel_{window}h"] = shifted.rolling(window, min_periods=window).std()
        out[f"{target}_diff_1h"] = out[target].diff().shift(1)
    return out


def train_models(df: pd.DataFrame, output_dir: Path):
    from sklearn.impute import SimpleImputer
    from sklearn.pipeline import make_pipeline
    output_dir.mkdir(parents=True, exist_ok=True)
    featured = add_features(df)
    split = max(1, int(len(featured) * 0.8))
    models, metadata = {}, {}
    params = {"n_estimators": 300, "max_depth": 8, "min_samples_leaf": 2, "random_state": 42, "n_jobs": -1}
    for target in ("sucesso", "erro"):
        cols = [f for f in FEATURES if f.startswith(target + "_") or f in ("hour", "day_of_week", "is_weekend", "period_of_day", "hour_sin", "hour_cos")]
        train = featured.iloc[:split].dropna(subset=[target])
        model = make_pipeline(SimpleImputer(strategy="median"), RandomForestRegressor(**params))
        model.fit(train[cols], train[target])
        models[target] = (model, cols)
        metadata[target] = {"parameters": params, "features": cols, "train_rows": len(train), "temporal_split_index": split}
    (output_dir / "modelos.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    return featured, models


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--input", type=Path, default=Path("data/processed/serie_temporal_preparada.csv"))
    p.add_argument("--output-dir", type=Path, default=Path("data/results"))
    a = p.parse_args()
    train_models(pd.read_csv(a.input, parse_dates=["timestamp"]), a.output_dir)
