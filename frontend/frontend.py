import pandas as pd
import requests
import streamlit as st
import streamlit.components.v1 as components
from typing import List, Dict, Any


BACKEND_URL = "http://127.0.0.1:8000/analytics"
REFRESH_SECONDS = 300


# ----------------------------
# Data Layer
# ----------------------------
class AnalyticsClient:
    @staticmethod
    def fetch() -> Dict[str, Any]:
        response = requests.get(BACKEND_URL, timeout=120)
        response.raise_for_status()
        return response.json()


# ----------------------------
# UI Helpers
# ----------------------------
class UI:
    @staticmethod
    def section(title: str):
        st.header(title)

    @staticmethod
    def metric_row(metrics: List[Dict[str, Any]]):
        cols = st.columns(len(metrics))
        for col, metric in zip(cols, metrics):
            col.metric(metric["label"], metric["value"])

    @staticmethod
    def chart(title: str, data: List[Dict], chart_type="bar"):
        st.subheader(title)

        if not data:
            st.write("No data available.")
            return

        df = pd.DataFrame(data)

        if chart_type == "bar":
            st.bar_chart(df.set_index(df.columns[0]))
        elif chart_type == "line":
            st.line_chart(df.set_index(df.columns[0]))
        else:
            st.dataframe(df, width="stretch")

        st.dataframe(df, width="stretch")


# ----------------------------
# Auto Refresh
# ----------------------------
def auto_refresh():
    components.html(
        f"""
        <script>
            setTimeout(function() {{
                window.parent.location.reload();
            }}, {REFRESH_SECONDS * 1000});
        </script>
        """,
        height=0,
    )


# ----------------------------
# Page Config
# ----------------------------
st.set_page_config(page_title="Healthcare Analytics Dashboard", layout="wide")
st.title("Healthcare Analytics Dashboard")

auto_refresh()

if st.button("Refresh"):
    st.rerun()


# ----------------------------
# Main App
# ----------------------------
try:
    analytics = AnalyticsClient.fetch()

    st.caption(f"Fetched at: {analytics['fetched_at']}")
    st.caption(f"Source table: {analytics['table_name']}")

    # ---------------- SUMMARY ----------------
    summary = analytics["summary_metrics"]

    UI.metric_row([
        {"label": "Total Records", "value": summary["total_records"]},
        {"label": "Unique Batches", "value": summary["unique_batches"]},
        {"label": "Unique Patients", "value": summary["unique_patients"]},
        {"label": "Unique Diagnoses", "value": summary["unique_diagnoses"]},
    ])

    UI.metric_row([
        {"label": "Avg Age", "value": summary["average_age"]},
        {"label": "Avg Heart Rate", "value": summary["average_heart_rate"]},
        {"label": "Avg BMI", "value": summary["average_bmi"]},
        {"label": "Avg Glucose", "value": summary["average_blood_glucose"]},
    ])

    st.write(f"Latest Recorded At: {summary['latest_recorded_at'] or 'Not available'}")

    # ---------------- DISTRIBUTIONS ----------------
    UI.section("Distributions")
    dist = analytics["distributions"]

    for key, value in dist.items():
        UI.chart(key.replace("_", " ").title(), value, "bar")

    # ---------------- TRENDS ----------------
    UI.section("Trends")
    trends = analytics["trends"]

    for key, value in trends.items():
        UI.chart(key.replace("_", " ").title(), value, "line")

    # ---------------- COMPARISONS ----------------
    UI.section("Comparisons")
    for key, value in analytics["comparisons"].items():
        UI.chart(key.replace("_", " ").title(), value, "table")

    # ---------------- OPERATIONAL ----------------
    UI.section("Operational Analytics")
    for key, value in analytics["operational"].items():
        UI.chart(key.replace("_", " ").title(), value, "table")

    # ---------------- CLINICAL ----------------
    UI.section("Clinical Analytics")
    for key, value in analytics["clinical"].items():
        UI.chart(key.replace("_", " ").title(), value, "table")

except Exception as exc:
    st.error(f"Error loading analytics: {exc}")