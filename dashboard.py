import streamlit as st
import pandas as pd
import subprocess
import tempfile
import sys
import io
import hashlib

from pathlib import Path
from decimal import Decimal

BASE = Path(__file__).resolve().parent

st.set_page_config(
    page_title="ReconcileAI",
    page_icon="📊",
    layout="wide"
)

st.title("ReconcileAI")
st.caption("E-commerce Accounting Reconciliation")

st.sidebar.header("Data Sources")

mode = st.sidebar.radio(
    "Select data source",
    ["Sample Dataset", "Upload CSV Files"]
)

orders = None
payouts = None

if mode == "Sample Dataset":
    orders = (BASE / "orders.csv").read_bytes()
    payouts = (BASE / "payouts.csv").read_bytes()

    st.sidebar.success("Sample dataset loaded")

else:
    order_file = st.sidebar.file_uploader(
        "Upload Orders CSV", type=["csv"]
    )

    payout_file = st.sidebar.file_uploader(
        "Upload Payouts CSV", type=["csv"]
    )

    if order_file and payout_file:
        orders = order_file.getvalue()
        payouts = payout_file.getvalue()

st.sidebar.caption(
    "Portfolio demo: use synthetic data only."
)

if orders is None or payouts is None:
    st.info("Upload both CSV files to continue.")
    st.stop()

input_key = (
    hashlib.sha256(orders).hexdigest(),
    hashlib.sha256(payouts).hexdigest()
)

if st.session_state.get("input_key") != input_key:
    st.session_state.pop("report", None)
    st.session_state["input_key"] = input_key

if st.sidebar.button(
    "Run Reconciliation",
    type="primary",
    width="stretch"
):
    st.session_state.pop("report", None)

    try:
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)

            orders_path = folder / "orders.csv"
            payouts_path = folder / "payouts.csv"
            output_path = folder / "review.csv"

            orders_path.write_bytes(orders)
            payouts_path.write_bytes(payouts)

            result = subprocess.run(
                [
                    sys.executable,
                    str(BASE / "reconcile.py"),
                    "--orders", str(orders_path),
                    "--payouts", str(payouts_path),
                    "--out", str(output_path)
                ],
                capture_output=True,
                text=True,
                timeout=30
            )

            if result.returncode == 0:
                st.session_state["report"] = (
                    output_path.read_bytes()
                )
                st.success("Reconciliation completed.")
            else:
                st.error("Unable to reconcile source files.")
                st.code(result.stderr or result.stdout)

    except Exception as error:
        st.error(f"Reconciliation failed: {error}")

if "report" not in st.session_state:
    st.info("Click Run Reconciliation to generate a report.")
    st.stop()

df = pd.read_csv(
    io.BytesIO(st.session_state["report"]),
    dtype=str,
    keep_default_na=False
)

matched = df[df["status"] == "MATCHED"]
exceptions = df[df["status"] != "MATCHED"]

c1, c2, c3, c4 = st.columns(4)

c1.metric("Total References", len(df))
c2.metric("Matched", len(matched))
c3.metric("Needs Review", len(exceptions))

rate = len(matched) / len(df) * 100 if len(df) else 0

c4.metric("Match Rate", f"{rate:.1f}%")

st.progress(rate / 100)

st.subheader("Matched Value by Currency")

for currency, group in matched.groupby("currency_paid"):
    total = sum(
        (Decimal(value) for value in group["paid_net"]),
        Decimal("0")
    )
    st.metric(currency, f"{total:,.2f}")

st.subheader("Exception Breakdown")

if exceptions.empty:
    st.success("No exceptions detected.")
else:
    st.bar_chart(exceptions["status"].value_counts())

st.subheader("Transaction Review")

tab1, tab2, tab3 = st.tabs(
    ["All Transactions", "Matched", "Exceptions"]
)

with tab1:
    st.dataframe(df, width="stretch", hide_index=True)

with tab2:
    st.dataframe(
        matched, width="stretch", hide_index=True
    )

with tab3:
    st.dataframe(
        exceptions, width="stretch", hide_index=True
    )

st.subheader("Export Reports")

c1, c2 = st.columns(2)

with c1:
    st.download_button(
        "Download Full Report",
        st.session_state["report"],
        "reconciliation_report.csv",
        "text/csv"
    )

with c2:
    st.download_button(
        "Download Exception Report",
        exceptions.to_csv(index=False),
        "exceptions.csv",
        "text/csv"
    )

st.info(
    "Matched records are automated candidates for review. "
    "Accounting judgment and final approval remain "
    "with the designated accountants."
)

st.caption(
    "ReconcileAI | AI-assisted portfolio project "
    "| Developed and locally validated by Sowmya Kathari"
)
