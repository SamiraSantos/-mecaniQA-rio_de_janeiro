"""Evaluate baselines and temporal models on cumulative windows."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error

BASELINES = {**{f"lag_{n}h": f"lag_{n}h" for n in (1, 3, 12, 24)}, **{f"media_movel_{n}h": f"media_movel_{n}h" for n in (3, 12, 24)}}
PARTITIONS = {"p1_18h": 18, "p2_36h": 36, "p3_54h": 54, "p4_72h": 72}


def evaluate(df: pd.DataFrame, models=None):
    rows = []
    for target in ("sucesso", "erro"):
        for name, suffix in BASELINES.items():
            pred = df[f"{target}_{suffix}"]
            for partition, size in PARTITIONS.items():
                subset = df.iloc[:min(size, len(df))]
                valid = subset[target].notna() & pred.iloc[:len(subset)].notna()
                y, p = subset.loc[valid, target], pred.iloc[:len(subset)].loc[valid]
                rows.append(_metrics(partition, name, target, y, p))
        if models and target in models:
            model, cols = models[target]
            predictions = np.maximum(0, model.predict(df[cols]))
            for partition, size in PARTITIONS.items():
                sub = df.iloc[:min(size, len(df))]
                rows.append(_metrics(partition, "random_forest", target, sub[target], predictions[:len(sub)]))
    result = pd.DataFrame(rows, columns=["particao", "modelo", "alvo", "mae", "mse", "n_validos"])
    best = []
    if not result.empty:
        for (part, target), group in result.groupby(["particao", "alvo"]):
            for metric in ("mae", "mse"):
                candidates = group.dropna(subset=[metric])
                if len(candidates):
                    row = candidates.loc[candidates[metric].idxmin()]
                    best.append({"particao": part, "alvo": target, "criterio": metric, "modelo": row.modelo, "valor": row[metric]})
    return result, pd.DataFrame(best)


def _metrics(partition, model, target, y, p):
    n = len(y)
    return (partition, model, target, mean_absolute_error(y, p) if n else np.nan,
            mean_squared_error(y, p) if n else np.nan, n)


if __name__ == "__main__":
    import argparse
    from baselines import generate_baselines
    p = argparse.ArgumentParser()
    p.add_argument("--input", type=Path, default=Path("data/processed/serie_temporal_preparada.csv"))
    p.add_argument("--output", type=Path, default=Path("data/results/metricas_modelos.csv"))
    a = p.parse_args()
    df = generate_baselines(pd.read_csv(a.input, parse_dates=["timestamp"]))
    scores, best = evaluate(df)
    a.output.parent.mkdir(parents=True, exist_ok=True)
    scores.to_csv(a.output, index=False)
    best.to_csv(a.output.with_name("melhores_modelos.csv"), index=False)
