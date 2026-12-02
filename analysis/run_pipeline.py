"""Run the OAT4 analysis using an existing CSV, or optionally collect it."""
import argparse
import importlib.util
import json
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd
from baselines import generate_baselines
from evaluate import evaluate
from plots import generate_plots
from prepare_data import prepare
from train_models import train_models


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("data/raw/serie_temporal_3dias.csv"))
    parser.add_argument("--collect", action="store_true", help="Coleta dados; recusa sobrescrever arquivo existente")
    parser.add_argument("--prometheus-url", default="http://localhost:9090")
    args = parser.parse_args()
    for dependency in ("pandas", "numpy", "sklearn", "matplotlib"):
        if importlib.util.find_spec(dependency) is None: raise SystemExit(f"Dependência ausente: {dependency}. Instale analysis/requirements.txt")
    if args.collect:
        if args.data.exists(): raise SystemExit(f"Recusado sobrescrever coleta existente: {args.data}")
        from collect_prometheus import collect
        from datetime import timedelta
        end = datetime.now(timezone.utc)
        collect(args.prometheus_url, end - timedelta(hours=72), end, "1h", args.data)
    if not args.data.exists(): raise SystemExit(f"Arquivo não encontrado: {args.data}; rode com --collect ou informe --data")
    processed_path = Path("data/processed/serie_temporal_preparada.csv")
    df = prepare(args.data, processed_path, Path("data/processed/qualidade_dados.json"))
    baselines = generate_baselines(df)
    baselines.to_csv("data/processed/baselines.csv", index=False)
    featured, models = train_models(df, Path("data/results"))
    # Modelos são previstos de forma temporal fora da amostra: primeiro 80% para treino;
    # previsões dos últimos 20% alimentam a comparação final. Baselines usam histórico anterior.
    split = max(1, int(len(featured) * .8))
    scored = featured.copy()
    for target, (model, cols) in models.items():
        scored[f"{target}_random_forest"] = float("nan")
        if split < len(scored): scored.loc[split:, f"{target}_random_forest"] = model.predict(featured.iloc[split:][cols]).clip(min=0)
    # Métricas completas para baselines. RF validado apenas nas linhas não usadas no ajuste;
    # os resultados são explícitos para não sugerir previsões de treino como generalização.
    scores, best = evaluate(baselines)
    for target in ("sucesso", "erro"):
        pred = scored[f"{target}_random_forest"]
        for part, size in (("p1_18h", 18), ("p2_36h", 36), ("p3_54h", 54), ("p4_72h", 72)):
            sub = scored.iloc[:min(size, len(scored))]
            valid = pred.iloc[:len(sub)].notna()
            from evaluate import _metrics
            import numpy as np
            scores.loc[len(scores)] = _metrics(part, "random_forest", target, sub.loc[valid, target], pred.iloc[:len(sub)].loc[valid])
    results = Path("data/results"); results.mkdir(parents=True, exist_ok=True)
    scores.to_csv(results / "metricas_modelos.csv", index=False)
    best = []
    for (part, target), group in scores.groupby(["particao", "alvo"]):
        for metric in ("mae", "mse"):
            valid = group.dropna(subset=[metric])
            if len(valid):
                row = valid.loc[valid[metric].idxmin()]
                best.append({"particao": part, "alvo": target, "criterio": metric, "modelo": row.modelo, "valor": row[metric]})
    pd.DataFrame(best).to_csv(results / "melhores_modelos.csv", index=False)
    generate_plots(baselines, scores, Path("artifacts/figures"))
    report = {"executado_em": datetime.now(timezone.utc).isoformat(), "arquivo_fonte": str(args.data), "n_observacoes": len(df), "cobertura_horas": float((df.timestamp.max()-df.timestamp.min()).total_seconds()/3600) if len(df)>1 else 0, "random_forest_treino": f"primeiros {split} pontos", "random_forest_avaliacao": f"pontos {split+1} a {len(df)}", "metricas": str(results / "metricas_modelos.csv")}
    Path("data/results/relatorio_execucao.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__": main()
