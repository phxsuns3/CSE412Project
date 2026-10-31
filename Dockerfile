FROM python:3.13-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY Database/InitializeDB.py Database/LoadData.py Database/ERSchema.sql ./
