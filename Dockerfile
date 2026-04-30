FROM python:3.11-slim

WORKDIR /app

# Install dependencies from api/requirements.txt
COPY api/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy only the api/ source
COPY api/ .

# Run uvicorn from /app where app/ package lives
CMD uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}
