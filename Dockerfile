# Use official Python minimal image
FROM python:3.11-slim

# Set work directory inside the container
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first to leverage caching
COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

# Copy the entire application
COPY . .

# Expose port 8000 (Flask default in our app.main)
EXPOSE 8000

# Set environment variables (can be overridden at runtime)
ENV FLASK_APP=app/main.py
ENV PYTHONUNBUFFERED=1

# Run the Flask app
CMD ["python", "-m", "app.main"]
