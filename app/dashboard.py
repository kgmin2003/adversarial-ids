"""Streamlit dashboard: how much do attacks hurt, and how much do defenses recover?

Run:  streamlit run app/dashboard.py
"""
import json
from pathlib import Path

import pandas as pd
import streamlit as st

RESULTS = Path(__file__).resolve().parents[1] / "reports" / "results.json"

st.set_page_config(page_title="Adversarial IDS", layout="wide")
st.title("Adversarially Robust Intrusion Detection")

if not RESULTS.exists():
    st.info("No results yet. Run `make train`, `make attack` and `make defend`.")
    st.stop()

df = pd.DataFrame(json.loads(RESULTS.read_text()))

st.header("1 · Clean performance")
clean = df[df.scenario == "clean"].set_index("model")[["accuracy", "precision", "recall", "f1"]]
st.dataframe(clean, use_container_width=True)

st.header("2 · Detection rate under attack")
st.caption("Share of real attacks still detected after the attacker perturbs them. Higher is better.")
atk = df[df["eps"].notna()].copy() if "eps" in df else pd.DataFrame()
if atk.empty:
    st.info("Run `make attack` to populate this section.")
else:
    atk["attack"] = atk.scenario.str.replace(r"_eps.*", "", regex=True)
    atk["series"] = atk.model + " · " + atk.attack
    chart = atk.pivot_table(index="eps", columns="series", values="detection_rate")
    st.line_chart(chart)

    base = df[df.scenario == "attack_rows_clean"].set_index("model")["detection_rate"]
    worst = atk.groupby("model")["detection_rate"].min()
    summary = pd.DataFrame({"no attack": base, "worst case": worst}).dropna()
    summary["drop"] = summary["no attack"] - summary["worst case"]
    st.subheader("Worst-case drop")
    st.dataframe(summary.style.format("{:.1%}"), use_container_width=True)

st.header("3 · Raw results")
st.dataframe(df, use_container_width=True)
