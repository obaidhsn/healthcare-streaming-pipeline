import streamlit as st
import requests
import pandas as pd
import matplotlib.pyplot as plt
import os

API_BASE = f"http://{os.getenv('DATA_API_HOST', 'localhost')}:{os.getenv('DATA_API_PORT', '8000')}"

st.set_page_config(page_title="Healthcare Dashboard", layout="wide")

st.title("🏥 Healthcare Analytics Dashboard")

# Sidebar
menu = st.sidebar.selectbox(
    "Select Module",
    ["Patients", "Vitals", "Diagnosis", "Analytics"]
)

# -------------------------------
# PATIENTS
# -------------------------------
if menu == "Patients":
    st.header("👤 Patient Records")

    if st.button("Load Patients"):
        res = requests.get(f"{API_BASE}/patients")
        data = res.json()

        df = pd.DataFrame(data)
        st.dataframe(df)

# -------------------------------
# VITALS
# -------------------------------
elif menu == "Vitals":
    st.header("❤️ Patient Vitals")

    patient_id = st.text_input("Enter Patient ID")

    if st.button("Get Vitals"):
        res = requests.get(f"{API_BASE}/patients/{patient_id}/vitals")
        data = res.json()

        df = pd.DataFrame(data)

        if not df.empty:
            st.dataframe(df)

            # Plot Heart Rate
            fig, ax = plt.subplots()
            ax.plot(pd.to_datetime(df["recorded_at"]), df["heart_rate"])
            ax.set_title("Heart Rate Over Time")
            st.pyplot(fig)

# -------------------------------
# DIAGNOSIS
# -------------------------------
elif menu == "Diagnosis":
    st.header("🩺 Diagnosis Records")

    patient_id = st.text_input("Enter Patient ID")

    if st.button("Get Diagnosis"):
        res = requests.get(f"{API_BASE}/patients/{patient_id}/diagnosis")
        data = res.json()

        df = pd.DataFrame(data)
        st.dataframe(df)

# -------------------------------
# ANALYTICS
# -------------------------------
elif menu == "Analytics":
    st.header("📊 Healthcare Analytics")

    option = st.selectbox(
        "Select Analysis",
        ["Disease Distribution", "Risk Score"]
    )

    if option == "Disease Distribution":
        res = requests.get(f"{API_BASE}/analytics/disease-distribution")
        data = res.json()

        df = pd.DataFrame(data)

        fig, ax = plt.subplots()
        ax.bar(df["disease"], df["count"])
        ax.set_title("Disease Distribution")
        st.pyplot(fig)

    elif option == "Risk Score":
        patient_id = st.text_input("Enter Patient ID")

        if st.button("Calculate Risk"):
            res = requests.get(f"{API_BASE}/analytics/risk-score/{patient_id}")
            data = res.json()

            st.metric("Risk Score", data["risk_score"])