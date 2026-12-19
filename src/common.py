"""Shared helpers: config loading, time index."""
from pathlib import Path
import numpy as np, pandas as pd, yaml

ROOT = Path(__file__).resolve().parents[1]

def load_config():
    with open(ROOT / "config" / "system_parameters.yaml") as f:
        sysp = yaml.safe_load(f)
    with open(ROOT / "config" / "tariff_parameters.yaml") as f:
        tar = yaml.safe_load(f)
    return sysp, tar

def time_index(year=2026, dt_h=0.25):
    start = pd.Timestamp(year=year, month=1, day=1)
    n = int(round(365 * 24 / dt_h))
    return pd.date_range(start, periods=n, freq=f"{int(dt_h*60)}min")

def design_limit_kva(net):
    return net["transformer_kva"] * net["transformer_max_loading"] / (1 + net["future_margin"])
