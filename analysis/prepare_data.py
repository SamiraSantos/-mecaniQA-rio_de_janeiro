"""Validate and prepare the chronological hourly series."""
import argparse
import json
from pathlib import Path
import pandas as pd


def prepare(input_path: Path, output_path: Path, quality_path: Path) -> pd.DataFrame:
    df = pd.read_csv(input_path)
    required = {"timestamp", "sucesso", "erro"}
    if not required.issubset(df.columns):
        raise ValueError(f"Colunas obrigatórias ausentes: {sorted(required - set(df.columns))}")
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True, errors="coerce")
    if df.empty:
        raise ValueError("O arquivo não contém observações")
    if df["timestamp"].isna().any():
        raise ValueError("Há timestamps inválidos")
    df = df.sort_values("timestamp").drop_duplicates("timestamp", keep="last").reset_index(drop=True)
    for col in ("sucesso", "erro"):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    missing = int(df[["sucesso", "erro"]].isna().sum().sum())
    if missing:
        raise ValueError(f"Há {missing} valores ausentes; não serão interpolados para evitar inventar observações")
    if (df[["sucesso", "erro"]] < 0).any().any():
        raise ValueError("Contagens negativas não são válidas")
    gaps = df["timestamp"].diff().dropna()
    expected = pd.Timedelta(hours=1)
    gap_count = int((gaps != expected).sum())
    out = output_path
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False)
    quality = {
        "n_observacoes": len(df), "inicio": df.timestamp.min().isoformat() if len(df) else None,
        "fim": df.timestamp.max().isoformat() if len(df) else None,
        "cobertura_horas": float((df.timestamp.max() - df.timestamp.min()).total_seconds() / 3600) if len(df) > 1 else 0,
        "duplicidades_removidas": int(pd.read_csv(input_path).timestamp.duplicated().sum()),
        "valores_ausentes": missing, "intervalos_diferentes_de_1h": gap_count,
    }
    quality_path.parent.mkdir(parents=True, exist_ok=True)
    quality_path.write_text(json.dumps(quality, ensure_ascii=False, indent=2), encoding="utf-8")
    return df


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("data/raw/serie_temporal_3dias.csv"))
    parser.add_argument("--output", type=Path, default=Path("data/processed/serie_temporal_preparada.csv"))
    parser.add_argument("--quality", type=Path, default=Path("data/processed/qualidade_dados.json"))
    args = parser.parse_args()
    df = prepare(args.input, args.output, args.quality)
    print(f"Preparadas {len(df)} observações em {args.output}")


if __name__ == "__main__":
    main()
