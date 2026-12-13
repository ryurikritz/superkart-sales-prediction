"""Self-contained API test: run `python test_api.py` inside backend/ (also used by the CI workflow)."""
import io
import pandas as pd
from app import superkart_api, FEATURES

# Create an in-process Flask test client without starting a network server
client = superkart_api.test_client()

# Sample valid input record covering all 10 expected model features
row = {"Product_Weight": 12.66, "Product_Sugar_Content": "Low Sugar", "Product_Allocated_Area": 0.027, "Product_MRP": 117.08, "Store_Size": "Medium",
       "Store_Location_City_Type": "Tier 2", "Store_Type": "Supermarket Type2", "Product_Id_char": "FD", "Store_Age_Years": 16, "Product_Type_Category": "Non Perishables"}

# 1. Health check endpoint returns HTTP 200
assert client.get("/health").status_code == 200

# 2. Single valid prediction returns HTTP 200 and a positive predicted Sales value
r = client.post("/v1/predict", json=row)
assert r.status_code == 200 and r.get_json()["Sales"] > 0, r.get_data()

# 3. Validation rejects non-numeric input (`Product_MRP="abc"`) with HTTP 400
assert client.post("/v1/predict", json={**row, "Product_MRP": "abc"}).status_code == 400

# 4. Validation rejects missing required feature (`Product_MRP`) with HTTP 400
assert client.post("/v1/predict", json={k: v for k, v in row.items() if k != "Product_MRP"}).status_code == 400

# 5. Batch CSV endpoint accepts a 3-row multipart CSV upload and returns 3 predictions
csv = pd.DataFrame([row] * 3, columns=FEATURES).to_csv(index=False).encode()
r = client.post("/v1/predictbatch", data={"file": (io.BytesIO(csv), "b.csv")}, content_type="multipart/form-data")
assert r.status_code == 200 and len(r.get_json()) == 3

print("All API tests passed.")
