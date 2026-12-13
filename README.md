# SuperKart Sales Predictor

<!-- High-level overview of the target variable, model family, and two-service architecture -->
Predicts `Product_Store_Sales_Total` for a product in a store (tuned tree-ensemble regressor), served by a Flask API with a Streamlit UI.

<!-- Directory summary for the two containerized services -->
'''
backend/    Flask API (port 7860) + serialized model + model_card.json + test_api.py
frontend/   Streamlit UI (port 8501)
'''

## Run in a GitHub Codespace
<!-- Option 1: explicit Docker network + manual build/run commands for each container -->
```bash
docker network create superkart-network
cd backend  && docker build -t superkart-backend .  && docker run -d --name backend  --network superkart-network -p 7860:7860 superkart-backend
cd ../frontend && docker build -t superkart-frontend . && docker run -d --name frontend --network superkart-network -p 8501:8501 superkart-frontend

**Delete the Codespace when you are done** (it keeps billing while it runs, and public ports are open to anyone with the URL).

## API
- `GET /health`
- `POST /v1/predict` — JSON with the 10 features, returns `{"Sales": ..., "warnings": [...]}`
- `POST /v1/predictbatch` — CSV in form field `file`, returns `{"<row>": <sales>, ...}`

## Important limits
The model was trained on 4 stores. It reproduces sales for products in **those** stores well; for a **new** store it is much less reliable (see the notebook, section 8.5).
