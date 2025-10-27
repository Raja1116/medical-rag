# Simple Dockerfile for your RAG application
FROM python:3.11-slim

# Set working directory inside container
WORKDIR /app

# Copy requirements first (for faster rebuilds)
COPY requirements.txt .

# Install Python packages
RUN pip install -r requirements.txt

# Copy your entire application
COPY . .

# Create empty folders if they don't exist
RUN mkdir -p chroma_db utils

# Tell container which port to use
EXPOSE 8000

# Command to run your app
CMD ["python", "api_main.py"]