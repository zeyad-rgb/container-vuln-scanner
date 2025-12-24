FROM python:3.10-slim

# Install trivy
RUN apt-get update && apt-get install -y wget \
    && wget https://github.com/aquasecurity/trivy/releases/latest/download/trivy_0.68.2_Linux-64bit.deb \
    && dpkg -i trivy_0.68.2_Linux-64bit.deb

WORKDIR /app

COPY worker/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy worker.py and database.py from api directory
COPY api/worker.py .
COPY api/database.py .

CMD ["python", "worker.py"]
