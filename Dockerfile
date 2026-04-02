# Use the slim variant to keep the image small
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Create a non-root user for security
RUN addgroup --system appgroup && adduser --system --ingroup appgroup appuser

# Install dependencies first (layer cache optimization)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source
COPY app/ ./app/

# Switch to non-root user
USER appuser

# Expose the service port
EXPOSE 8000

# Run with uvicorn; use --workers 1 by default (scale via replicas, not workers)
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
