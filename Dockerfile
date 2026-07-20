# --- Stage 1: build the portal (React + Vite) ---
FROM node:22-slim AS portal
WORKDIR /portal
COPY portal/package.json portal/package-lock.json* ./
RUN npm install
COPY portal/ ./
RUN npm run build

# --- Stage 2: python runtime that serves portal + tools + job API ---
FROM python:3.11-slim
WORKDIR /app

# system deps some tools may need (lxml, pillow)
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc libxml2-dev libxslt1-dev libjpeg-dev zlib1g-dev \
    && rm -rf /var/lib/apt/lists/*

COPY api/requirements.txt ./api/requirements.txt
RUN pip install --no-cache-dir -r api/requirements.txt

COPY api/ ./api/
COPY tools/ ./tools/
COPY --from=portal /portal/dist ./portal/dist

WORKDIR /app/api
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
