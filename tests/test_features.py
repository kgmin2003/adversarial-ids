import numpy as np
import pandas as pd
import pytest

from aml_ids.features import build_dataset, clean


def synthetic_flows(n: int = 400) -> pd.DataFrame:
    rng = np.random.default_rng(0)
    is_attack = rng.integers(0, 2, n)
    df = pd.DataFrame({
        "destination_port": rng.choice([22, 80, 443], n),
        "flow_duration": rng.exponential(1000, n) + is_attack * 500,
        "flow_bytes_s": rng.exponential(50, n),
        "constant_col": 1.0,
        "attack_type": np.where(is_attack == 1, "DDoS", "BENIGN"),
        "is_attack": is_attack,
    })
    df.loc[0, "flow_bytes_s"] = np.inf
    df.loc[1, "flow_bytes_s"] = np.nan
    return df


def test_clean_drops_bad_rows_and_constant_columns():
    out = clean(synthetic_flows())
    assert "constant_col" not in out.columns
    assert np.isfinite(out.drop(columns=["attack_type"]).to_numpy(dtype=float)).all()
    assert len(out) <= 398


def test_build_dataset_scales_to_unit_range():
    ds = build_dataset(synthetic_flows())
    assert ds.X_train.min() >= 0.0 and ds.X_train.max() <= 1.0
    assert ds.X_test.min() >= 0.0 and ds.X_test.max() <= 1.0
    assert len(ds.feature_names) == ds.X_train.shape[1]


def test_immutable_feature_is_masked():
    ds = build_dataset(synthetic_flows())
    i = ds.feature_names.index("destination_port")
    assert ds.mutable_mask[i] == 0.0
    assert ds.mutable_mask.sum() == len(ds.feature_names) - 1


def test_ingest_roundtrip(tmp_path):
    duckdb = pytest.importorskip("duckdb")
    from aml_ids.ingest import ingest

    raw, out = tmp_path / "raw", tmp_path / "out"
    raw.mkdir()
    (raw / "day one.csv").write_text(" Destination Port, Flow Bytes/s, Label\n80,1.5,BENIGN\n22,Infinity,DDoS\n")
    written = ingest(raw, out, delete_csv=True)
    assert len(written) == 1 and not list(raw.glob("*.csv"))
    cols = [c[0] for c in duckdb.sql(f"SELECT * FROM read_parquet('{written[0]}')").description]
    assert cols == ["destination_port", "flow_bytes_s", "label"]
