"""Generate presentation figures from actual collected data and metrics."""
from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd


def generate_plots(df: pd.DataFrame, scores: pd.DataFrame, output: Path):
    output.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"figure.dpi": 150, "savefig.dpi": 180, "font.size": 10})
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(df.timestamp, df.sucesso, label="Sucesso", color="#238636")
    ax.plot(df.timestamp, df.erro, label="Erro", color="#d1242f")
    ax.set(title="Série temporal coletada", xlabel="Data e hora", ylabel="Requisições por hora"); ax.legend(); fig.tight_layout(); fig.savefig(output / "serie_temporal.png"); plt.close(fig)
    baseline_cols = [f"{t}_{b}" for t in ("sucesso", "erro") for b in ("lag_1h", "lag_3h", "lag_12h", "lag_24h", "media_movel_3h", "media_movel_12h", "media_movel_24h") if f"{t}_{b}" in df]
    if baseline_cols:
        fig, ax = plt.subplots(figsize=(12, 5))
        for col in baseline_cols: ax.plot(df.timestamp, df[col], label=col, alpha=.7)
        ax.set(title="Previsões dos baselines", xlabel="Data e hora", ylabel="Requisições previstas"); ax.legend(ncol=3, fontsize=7); fig.tight_layout(); fig.savefig(output / "previsoes_baselines.png"); plt.close(fig)
    for target in ("sucesso", "erro"):
        for metric in ("mae", "mse"):
            sub = scores[scores.alvo == target]
            if sub.empty: continue
            pivot = sub.pivot(index="modelo", columns="particao", values=metric)
            ax = pivot.plot(kind="bar", figsize=(11, 5), title=f"{metric.upper()} por modelo e partição — {target}")
            ax.set_xlabel("Modelo"); ax.set_ylabel(metric.upper()); ax.legend(title="Partição"); ax.figure.tight_layout(); ax.figure.savefig(output / f"{metric}_{target}.png"); plt.close(ax.figure)
    fig, ax = plt.subplots(figsize=(7, 3)); ax.bar(["Sucesso", "Erro"], [df.sucesso.notna().sum(), df.erro.notna().sum()], color=["#238636", "#d1242f"]); ax.set(title="Cobertura e qualidade da coleta", ylabel="Observações válidas"); fig.tight_layout(); fig.savefig(output / "cobertura_qualidade.png"); plt.close(fig)
