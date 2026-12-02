import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

import numpy as np
import pandas as pd
import pytest
from baselines import generate_baselines
from evaluate import evaluate
from prepare_data import prepare
from train_models import add_features


def sample(n=80):
    return pd.DataFrame({"timestamp": pd.date_range("2026-01-01", periods=n, freq="h", tz="UTC"), "sucesso": np.arange(n, dtype=float), "erro": np.arange(n, dtype=float) * 2})


def test_lags_and_rolling_means_are_causal():
    out = generate_baselines(sample())
    assert np.isnan(out.loc[0, "sucesso_lag_1h"])
    assert out.loc[1, "sucesso_lag_1h"] == 0
    assert out.loc[3, "sucesso_media_movel_3h"] == 1
    assert out.loc[24, "sucesso_lag_24h"] == 0


def test_preparation_sorts_and_deduplicates(tmp_path):
    df = sample(3).iloc[[2, 0, 1, 1]]
    src, dst, quality = tmp_path / "in.csv", tmp_path / "out.csv", tmp_path / "q.json"
    df.to_csv(src, index=False)
    result = prepare(src, dst, quality)
    assert result.timestamp.is_monotonic_increasing
    assert len(result) == 3 and dst.exists() and quality.exists()


def test_partition_lengths_and_metrics():
    out = generate_baselines(sample(80))
    scores, best = evaluate(out)
    p4 = scores[(scores.particao == "p4_72h") & (scores.modelo == "lag_1h") & (scores.alvo == "sucesso")].iloc[0]
    assert p4.n_validos == 71
    assert p4.mae == 1 and p4.mse == 1
    assert set(scores.particao) == {"p1_18h", "p2_36h", "p3_54h", "p4_72h"}
    assert {"mae", "mse"}.issubset(set(best.criterio))


def test_features_do_not_use_current_or_future_target():
    df = sample(40)
    features = add_features(df)
    assert not np.isnan(features.loc[5, "sucesso_media_movel_3h"])
    altered = df.copy(); altered.loc[20, "sucesso"] = 99999
    changed = add_features(altered)
    assert changed.loc[20, "sucesso_lag_1h"] == features.loc[20, "sucesso_lag_1h"]
    assert changed.loc[21, "sucesso_lag_1h"] == 99999


def test_empty_or_missing_data_fails_clearly(tmp_path):
    src = tmp_path / "empty.csv"
    src.write_text("timestamp,sucesso,erro\n", encoding="utf-8")
    with pytest.raises(ValueError): prepare(src, tmp_path / "o.csv", tmp_path / "q.json")
