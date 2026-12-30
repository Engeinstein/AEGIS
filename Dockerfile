# Multi-Agent Autonomous Trading System Docker Deployment
FROM python:3.12-slim

# System updates and dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy codebase
COPY . .

# Create logs and data directory
RUN mkdir -p logs

EXPOSE 8000

# Run FastAPI server
CMD ["python", "-m", "uvicorn", "aegis.api.app:app", "--host", "0.0.0.0", "--port", "8000"]
