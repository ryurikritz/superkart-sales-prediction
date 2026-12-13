"""Streamlit front-end for the SuperKart sales model."""
import io
import os

import pandas as pd
import requests
import streamlit as st

# Resolve backend base URL from environment (`BACKEND_URL`), defaulting to the
# `backend` service hostname and port 7860 on the shared Docker network
BACKEND_URL = os.getenv("BACKEND_URL", "http://backend:7860").rstrip("/")     # container name on the Docker network

# Ordered list of the 10 input features expected by the SuperKart prediction API
FEATURES = ["Product_Weight", "Product_Sugar_Content", "Product_Allocated_Area", "Product_MRP", "Store_Size",
            "Store_Location_City_Type", "Store_Type", "Product_Id_char", "Store_Age_Years", "Product_Type_Category"]

# Configure page metadata, title, and intro copy
st.set_page_config(page_title="SuperKart Sales Predictor", page_icon="🛒", layout="centered")
st.title("🛒 SuperKart Sales Predictor")
st.write("Estimate the **total sales of a product in a store** (₹). Enter one product below, or upload a CSV for many.")

# ----------------------------- single prediction -----------------------------
st.header("Single prediction")
col1, col2 = st.columns(2)

# Left column: product attributes and merchandising/category fields
with col1:
    st.subheader("Product")
    Product_Weight = st.number_input("Product Weight", min_value=0.0, value=12.66)
    Product_Sugar_Content = st.selectbox("Product Sugar Content", ["Low Sugar", "Regular", "No Sugar"])
    Product_Allocated_Area = st.number_input("Product Allocated Area", min_value=0.0, value=0.027, format="%.3f")
    Product_MRP = st.number_input("Product MRP", min_value=0.0, value=117.08)
    Product_Id_char = st.selectbox("Product ID prefix (FD food, DR drink, NC non-consumable)", ["FD", "DR", "NC"])
    Product_Type_Category = st.selectbox("Product Type Category", ["Perishables", "Non Perishables"])

# Right column: store characteristics and tenure
with col2:
    st.subheader("Store")
    Store_Size = st.selectbox("Store Size", ["Small", "Medium", "High"], index=1)
    Store_Location_City_Type = st.selectbox("Store Location City Type", ["Tier 1", "Tier 2", "Tier 3"], index=1)
    Store_Type = st.selectbox("Store Type", ["Supermarket Type1", "Supermarket Type2", "Departmental Store", "Food Mart", "Supermarket Type3"], index=1)
    Store_Age_Years = st.number_input("Store Age (Years)", min_value=0, value=16, step=1)

# Assemble single-record JSON payload matching the backend feature schema
product_data = {"Product_Weight": Product_Weight, "Product_Sugar_Content": Product_Sugar_Content, "Product_Allocated_Area": Product_Allocated_Area,
                "Product_MRP": Product_MRP, "Store_Size": Store_Size, "Store_Location_City_Type": Store_Location_City_Type, "Store_Type": Store_Type,
                "Product_Id_char": Product_Id_char, "Store_Age_Years": int(Store_Age_Years), "Product_Type_Category": Product_Type_Category}

# Submit single-record prediction request when the primary Predict button is clicked
if st.button("Predict", type="primary"):
    try:
        response = requests.post(f"{BACKEND_URL}/v1/predict", json=product_data, timeout=30)
    except requests.exceptions.RequestException:
        # Show a friendly message instead of a traceback when the backend is unreachable/timed out
        st.error(f"Cannot reach the prediction API at {BACKEND_URL}. Is the backend container running?")
    else:
        if response.status_code == 200:
            result = response.json()
            st.success(f"Predicted Product Store Sales Total: ₹{result['Sales']:,.2f}")
            # Display any extrapolation/validation warnings returned by the API
            for w in result.get("warnings", []):
                st.warning(w)
        else:
            # Extract structured JSON error/details when available, falling back to raw text
            if response.headers.get("content-type", "").startswith("application/json"):
                payload = response.json()
                detail = payload.get("details") or payload.get("error")
            else:
                detail = response.text
            st.error(f"The API rejected the request ({response.status_code}): {detail}")

# ----------------------------- batch prediction -----------------------------
st.header("Batch prediction")
st.caption("Upload a CSV with the columns below (extra columns are ignored).")

# Offer a downloadable template CSV containing the 10 expected feature columns
st.download_button(
    "Download CSV template",
    pd.DataFrame([product_data], columns=FEATURES).to_csv(index=False),
    file_name="superkart_batch_template.csv",
    mime="text/csv",
)

# File uploader for batch CSV inference
uploaded_file = st.file_uploader("Upload CSV file for batch prediction", type=["csv"])

if uploaded_file is not None:
    if st.button("Predict Batch"):
        try:
            # Send uploaded file bytes under multipart form field `'file'` with a generous batch timeout
            response = requests.post(
                f"{BACKEND_URL}/v1/predictbatch",
                files={"file": (uploaded_file.name, uploaded_file.getvalue(), "text/csv")},
                timeout=120,
            )
        except requests.exceptions.RequestException:
            st.error(f"Cannot reach the prediction API at {BACKEND_URL}. Is the backend container running?")
        else:
            if response.status_code == 200:
                predictions = response.json()
                # Re-read uploaded CSV bytes and attach predictions aligned by row index (`"0"`, `"1"`, ...)
                table = pd.read_csv(io.BytesIO(uploaded_file.getvalue()))
                table["Predicted_Sales"] = [predictions.get(str(i)) for i in range(len(table))]
                st.success(f"Predictions for {len(table)} rows")
                st.dataframe(table)
                st.download_button(
                    "Download predictions",
                    table.to_csv(index=False),
                    file_name="superkart_predictions.csv",
                    mime="text/csv",
                )
            else:
                st.error(f"The API rejected the file ({response.status_code}): {response.text[:500]}")
