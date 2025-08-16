# syntax=docker/dockerfile:1.7
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
WORKDIR /app

# Copy dependency manifests first
COPY requirements.txt requirements.txt

# Optional: copy a pre-populated local wheelhouse to enable fully offline installs.
# See README.md for how to create ./wheelhouse before building.
# This directory is optional; the build will fail if it is not present and
# you are enforcing offline installation. That is intentional to keep the image offline.
COPY wheelhouse/ /wheelhouse/

# Enforce no-network during dependency installation.
# Requires that /wheelhouse contains Flask==3.0.3 and its transitive wheels.
RUN --network=none pip install --no-cache-dir --no-index --find-links=/wheelhouse -r /app/requirements.txt

# Copy application code
COPY app/ /app/app/
COPY offline_check.py /app/offline_check.py

# Expose the Flask port
EXPOSE 8000

# Default command runs the Flask app on port 8000
CMD ["python", "-m", "app.main"]
