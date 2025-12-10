#!/bin/bash
# Run script for the customer support chatbot backend

# Load environment variables
set -a
source .env
set +a

# Default to development mode
MODE=${1:-dev}

case $MODE in
  dev)
    echo "🚀 Starting in development mode with Django runserver..."
    python manage.py runserver 8000
    ;;
  uvicorn)
    echo "🚀 Starting with Uvicorn (ASGI)..."
    uvicorn config.asgi:application --host 0.0.0.0 --port 8000 --reload
    ;;
  gunicorn)
    echo "🚀 Starting with Gunicorn + Uvicorn workers..."
    gunicorn config.asgi:application -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
    ;;
  prod)
    echo "🚀 Starting in production mode..."
    gunicorn config.asgi:application -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
    ;;
  *)
    echo "Usage: ./run.sh [dev|uvicorn|gunicorn|prod]"
    exit 1
    ;;
esac
