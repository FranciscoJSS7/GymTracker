#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="${1:-/home/fran/gymtracker}"

cd "$PROJECT_DIR"

if [ ! -d ".venv" ]; then
    python3 -m venv .venv
fi

source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

if [ ! -f ".env.production" ]; then
    cp deploy/gymtracker.env.example .env.production
    echo "Created .env.production from deploy/gymtracker.env.example"
    echo "Edit DJANGO_SECRET_KEY before starting the systemd service."
fi

python manage.py migrate
python manage.py collectstatic --noinput
python manage.py seed_gym

echo "Setup complete."
echo "Test manually with:"
echo "source .venv/bin/activate"
echo "set -a && source .env.production && set +a"
echo "gunicorn gymtracker.wsgi:application --bind 0.0.0.0:8010"
