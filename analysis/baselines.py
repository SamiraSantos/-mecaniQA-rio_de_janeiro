"""Causal lag and rolling-average predictors for hourly targets."""
import pandas as pd

BASELINE_COLUMNS = ["lag_1h", "lag_3h", "lag_12h", "lag_24h", "media_movel_3h", "media_movel_12h", "media_movel_24h"]


def generate_baselines(df: pd.DataFrame, targets=("sucesso", "erro")) -> pd.DataFrame:
    out = df.sort_values("timestamp").reset_index(drop=True).copy()
    for target in targets:
        for lag in (1, 3, 12, 24):
            out[f"{target}_lag_{lag}h"] = out[target].shift(lag)
        for window in (3, 12, 24):
            out[f"{target}_media_movel_{window}h"] = out[target].shift(1).rolling(window, min_periods=window).mean()
    return out


def main() -> None:
    import argparse
    from pathlib import Path
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=Path("data/processed/serie_temporal_preparada.csv"))
    parser.add_argument("--output", type=Path, default=Path("data/processed/baselines.csv"))
    args = parser.parse_args()
    result = generate_baselines(pd.read_csv(args.input, parse_dates=["timestamp"]))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(args.output, index=False)


if __name__ == "__main__":
    main()
