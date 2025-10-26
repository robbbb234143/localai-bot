FROM python:3.11-slim

WORKDIR /app

# Install system deps for typical Python packages
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV PYTHONUNBUFFERED=1
ENV PORT=8000

EXPOSE ${PORT}
CMD ["uvicorn", "src.api:app", "--host", "0.0.0.0", "--port", "8000"]
