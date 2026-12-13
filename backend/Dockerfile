# Start from a slim official Python 3.12 runtime image to keep image size small
FROM python:3.12-slim

# Stream stdout/stderr immediately (`PYTHONUNBUFFERED=1`) and skip writing `.pyc`
# files (`PYTHONDONTWRITEBYTECODE=1`) inside the container
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1

# Install `libgomp1` (OpenMP runtime required by XGBoost/scikit-learn) and clean
# up cached apt lists in a single layer to keep the image compact
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*

# Set `/app` as the working directory for dependency installation, app files, and runtime
WORKDIR /app

# Copy `requirements.txt` first and install Python packages so Docker caches this
# layer unless dependencies change
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the Flask application, model metadata card, and serialized pipeline into `/app`
# (expects build context to be `backend_files/`)
COPY app.py model_card.json superkart_model.joblib ./

# Create and switch to a non-root user so a compromised process cannot alter
# system/image files at runtime
RUN useradd --create-home appuser
USER appuser

# Document that the container listens on port 7860 (matching Flask/Codespaces setup)
EXPOSE 7860

# Start Gunicorn with 1 worker (model held once in memory), 120s timeout, bound to
# `0.0.0.0:7860`, pointing to `superkart_api` inside `app.py`
# -w 1: one worker | -b: bind to all interfaces on port 7860 | app:superkart_api = module app, Flask object superkart_api
CMD ["gunicorn", "-w", "1", "--timeout", "120", "-b", "0.0.0.0:7860", "app:superkart_api"]
