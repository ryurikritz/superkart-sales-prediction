# Use a slim official Python 3.12 runtime image to keep the frontend image small
FROM python:3.12-slim

# Flush logs immediately (`PYTHONUNBUFFERED=1`) and skip writing `.pyc` files
# (`PYTHONDONTWRITEBYTECODE=1`) inside the container
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app

# Install Python dependencies before copying `app.py` so Docker caches this layer
# unless `requirements.txt` changes
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the Streamlit frontend script into `/app` (expects build context `frontend_files/`)
COPY app.py .

# Run as a non-root user (`appuser`) so a compromised container process cannot
# modify image files
RUN useradd --create-home appuser
USER appuser

# Expose Streamlit's standard HTTP port (`8501`)
EXPOSE 8501

# Launch Streamlit bound to `0.0.0.0:8501`; XSRF protection is disabled only
# because the Codespaces port-forwarding proxy can break Streamlit's XSRF cookie check
# XSRF protection is disabled only because the Codespaces port-forwarding proxy breaks Streamlit's XSRF cookie check
CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0", "--server.enableXsrfProtection=false"]
