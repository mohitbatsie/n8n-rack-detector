FROM python:3.10-slim

# ---- system deps ----
RUN apt-get update && apt-get install -y \
    tesseract-ocr \
    libgl1 \
    libglib2.0-0 \
    fonts-dejavu \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# ---- install python deps ----
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 🔴 FORCE pytesseract (this is the key line)
RUN pip install --no-cache-dir pytesseract

# ---- copy app + scripts ----
COPY main.py .
COPY scripts /scripts

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]