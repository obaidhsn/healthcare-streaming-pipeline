import pandas as pd
import requests
import streamlit as st
import streamlit.components.v1 as components
import os


BACKEND_HOST = os.getenv("DATA_API_HOST", "backend")
BACKEND_PORT = os.getenv("DATA_API_PORT", "8000")
BACKEND_URL = f"http://{BACKEND_HOST}:{BACKEND_PORT}/analytics"
FRONTEND_REFRESH_SECONDS = 300


def fetch_analytics():
    response = requests.get(BACKEND_URL, timeout=120)
    response.raise_for_status()
    return response.json()


def show_bar_chart(title: str, data: list):
    st.subheader(title)

    if not data:
        st.write("No data available.")
        return

    df = pd.DataFrame(data)
    st.bar_chart(df.set_index("label"))
    st.dataframe(df, width="stretch")


def show_grouped_table(title: str, data: list):
    st.subheader(title)

    if not data:
        st.write("No data available.")
        return

    df = pd.DataFrame(data)
    st.dataframe(df, width="stretch")


def show_line_chart(title: str, data: list):
    st.subheader(title)

    if not data:
        st.write("No data available.")
        return

    df = pd.DataFrame(data)
    st.line_chart(df.set_index("label"))
    st.dataframe(df, width="stretch")


st.set_page_config(page_title="Healthcare Analytics Dashboard", layout="wide")
st.title("Healthcare Analytics Dashboard")

components.html(
    f"""
    <script>
        setTimeout(function() {{
            window.parent.location.reload();
        }}, {FRONTEND_REFRESH_SECONDS * 1000});
    </script>
    """,
    height=0,
)

if st.button("Refresh Analytics"):
    st.rerun()

try:
    analytics = fetch_analytics()

    st.caption(f"Fetched at: {analytics['fetched_at']}")
    st.caption(f"Source table: {analytics['table_name']}")

    summary = analytics["summary_metrics"]
    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Records", summary["total_records"])
    col2.metric("Unique Batches", summary["unique_batches"])
    col3.metric("Unique Patients", summary["unique_patients"])
    col4.metric("Unique Diagnoses", summary["unique_diagnoses"])

    col5, col6, col7, col8 = st.columns(4)
    col5.metric("Average Age", summary["average_age"])
    col6.metric("Average Heart Rate", summary["average_heart_rate"])
    col7.metric("Average BMI", summary["average_bmi"])
    col8.metric("Average Blood Glucose", summary["average_blood_glucose"])

    latest_recorded_at = summary["latest_recorded_at"] or "Not available"
    st.write(f"Latest Recorded At: {latest_recorded_at}")

    st.header("Distributions")
    distributions = analytics["distributions"]

    show_bar_chart("Gender Distribution", distributions["gender_distribution"])
    show_bar_chart("Blood Group Distribution", distributions["blood_group_distribution"])
    show_bar_chart("Marital Status Distribution", distributions["marital_status_distribution"])
    show_bar_chart("City Distribution", distributions["city_distribution"])
    show_bar_chart("Severity Distribution", distributions["severity_distribution"])
    show_bar_chart("Status Distribution", distributions["status_distribution"])
    show_bar_chart("Recovery Distribution", distributions["recovery_distribution"])
    show_bar_chart("Diagnosis Distribution", distributions["diagnosis_distribution"])
    show_bar_chart("Age Band Distribution", distributions["age_band_distribution"])
    show_bar_chart("BMI Category Distribution", distributions["bmi_category_distribution"])
    show_bar_chart("Glucose Category Distribution", distributions["glucose_category_distribution"])
    show_bar_chart("Blood Pressure Category Distribution", distributions["bp_category_distribution"])
    show_bar_chart("Temperature Category Distribution", distributions["temperature_category_distribution"])
    show_bar_chart("Oxygen Category Distribution", distributions["oxygen_category_distribution"])

    st.header("Trends")
    trends = analytics["trends"]

    show_line_chart("Diagnosis Monthly Trend", trends["diagnosis_monthly_trend"])
    show_line_chart("Recorded Monthly Trend", trends["recorded_monthly_trend"])
    show_line_chart("Average Glucose Trend", trends["average_glucose_trend"])
    show_line_chart("Average BMI Trend", trends["average_bmi_trend"])
    show_line_chart("Average Heart Rate Trend", trends["average_heart_rate_trend"])

    st.header("Comparisons")
    comparisons = analytics["comparisons"]

    show_grouped_table("Diagnosis by City", comparisons["diagnosis_by_city"])
    show_grouped_table("Diagnosis by Gender", comparisons["diagnosis_by_gender"])
    show_grouped_table("Diagnosis by Severity", comparisons["diagnosis_by_severity"])
    show_grouped_table("Status by Recovery", comparisons["status_by_recovery"])
    show_grouped_table("City by Severity", comparisons["city_by_severity"])

    st.header("Operational Analytics")
    operational = analytics["operational"]

    show_grouped_table("Top Patients by Visits", operational["top_patients_by_visits"])
    show_grouped_table("Batch Sizes", operational["batch_sizes"])

    st.header("Clinical Analytics")
    clinical = analytics["clinical"]

    show_grouped_table("Numeric Summary", clinical["numeric_summary"])
    show_grouped_table("Vitals by Diagnosis", clinical["vitals_by_diagnosis"])
    show_grouped_table("Correlation Matrix", clinical["correlation_matrix"])

except Exception as e:
    st.error(f"Error loading analytics: {e}")
