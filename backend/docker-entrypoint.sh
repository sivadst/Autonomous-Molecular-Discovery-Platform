#!/bin/bash
set -e

# Wait for postgres to be ready
until pg_isready -h db -U postgres; do
  echo "Waiting for postgres..."
  sleep 1
done

# Run migrations
alembic upgrade head

# Run seed script
python seed.py || echo "Seed script failed, maybe already seeded."

# Start server
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
