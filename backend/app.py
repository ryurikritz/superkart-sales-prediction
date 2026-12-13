"""Flask REST API for the SuperKart sales model."""
import json
import os

import joblib                      # loads the serialized scikit-learn pipeline
import pandas as pd
from flask import Flask, jsonify, request

# Instantiate the Flask application object used by both Gunicorn/Docker and __main__
superkart_api = Flask("SuperKart")

# Resolve paths relative to this script so model and card load reliably regardless
# of the working directory from which `app.py` is started
HERE = os.path.dirname(os.path.abspath(__file__))
model = joblib.load(os.path.join(HERE, "superkart_model.joblib"))     # pipeline = one-hot encoder + regressor

# Load the training-time model card containing feature order, known category sets,
# observed numeric ranges, and model metadata
with open(os.path.join(HERE, "model_card.json")) as f:
    CARD = json.load(f)
FEATURES = CARD["features"]                                           # the 10 input columns, in training order
CATEGORIES = CARD["categorical_values"]                               # allowed / known values per categorical column
NUMERIC = list(CARD["numeric_ranges"])                                # numeric columns


def validate_row(row):
    """Check one record. Returns (clean_row, errors, warnings)."""
    errors, warnings, clean = [], [], {}

    for col in FEATURES:
        # Reject missing keys, `None`, or empty strings before type/range checks
        if col not in row or row[col] is None or row[col] == "":
            errors.append(f"missing field '{col}'")
            continue

        value = row[col]

        if col in NUMERIC:
            # Coerce numeric inputs to `float` and report field name on parse failure
            try:
                value = float(value)
            except (TypeError, ValueError):
                errors.append(f"'{col}' must be a number, got {value!r}")
                continue

            # Reject negative values (e.g., negative price, weight, area, or age)
            if value < 0:
                errors.append(f"'{col}' must be >= 0, got {value}")
                continue

            # Warn if value lies well outside observed training bounds (`[0.5*lo, 1.5*hi]`)
            lo, hi = CARD["numeric_ranges"][col]
            if not (lo * 0.5 <= value <= hi * 1.5):
                warnings.append(f"'{col}'={value} is outside the training range [{lo:g}, {hi:g}]")
        else:
            # Normalize categorical values to `str` and warn when unseen in training
            # (such as `Supermarket Type3`), while still allowing prediction
            value = str(value)
            if value not in CATEGORIES[col]:
                warnings.append(f"'{col}'='{value}' was not seen in training (known: {CATEGORIES[col]}); treated as unknown")

        clean[col] = value

    return clean, errors, warnings


@superkart_api.get("/")
def home():
    """Return a simple plain-text welcome response for root checks."""
    return "Welcome to the SuperKart System"


@superkart_api.get("/health")
def health():
    """Return service health status and loaded model name for Docker/Codespace probes."""
    return jsonify({"status": "ok", "model": CARD["model"]})


@superkart_api.post("/v1/predict")
def predict_sales():
    """Predict sales for ONE product in ONE store from a JSON body."""
    # Parse JSON without raising on malformed payloads so we can return HTTP 400
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "request body must be a JSON object"}), 400

    # Validate all required features; return HTTP 400 with field-specific errors if invalid
    clean, errors, warnings = validate_row(data)
    if errors:
        return jsonify({"error": "invalid input", "details": errors}), 400

    # Build a single-row DataFrame in exact training column order and run inference
    prediction = float(model.predict(pd.DataFrame([clean], columns=FEATURES))[0])
    return jsonify({"Sales": round(prediction, 2), "warnings": warnings})


@superkart_api.post("/v1/predictbatch")
def predict_sales_batch():
    """Predict sales for many rows from an uploaded CSV (form field 'file')."""
    # Ensure a file upload was provided under form field name `'file'`
    if "file" not in request.files:
        return jsonify({"error": "upload a CSV in the form field 'file'"}), 400

    # Attempt to parse the uploaded CSV into a pandas DataFrame
    try:
        batch = pd.read_csv(request.files["file"])
    except Exception as exc:
        return jsonify({"error": f"could not read the CSV: {type(exc).__name__}"}), 400

    # Verify all required model features exist before slicing or iterating rows
    missing = [c for c in FEATURES if c not in batch.columns]
    if missing:
        return jsonify({"error": "missing columns", "details": missing}), 400

    # Reject empty CSVs (header-only or zero rows)
    if batch.empty:
        return jsonify({"error": "the CSV has no rows"}), 400

    # Drop any extra columns and enforce the exact column order expected by `model`
    batch = batch[FEATURES]                                           # ignore extra columns, fix the column order

    # Validate each row individually and cap reported error details at 20 items
    bad = []
    for i, row in batch.iterrows():
        _, errors, _ = validate_row(row.to_dict())
        bad += [f"row {i}: {e}" for e in errors]
    if bad:
        return jsonify({"error": "invalid rows", "details": bad[:20]}), 400

    # Run batch inference and return `{row_index_str: rounded_prediction}`
    predictions = model.predict(batch).tolist()
    return {str(i): round(p, 2) for i, p in enumerate(predictions)}   # row number -> predicted sales


if __name__ == "__main__":
    # Bind to all interfaces on port 7860 with debug mode disabled for safety
    superkart_api.run(host="0.0.0.0", port=7860, debug=False)
