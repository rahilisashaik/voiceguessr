.PHONY: help setup run migrate db-up db-down

help:
	@echo "Available commands:"
	@echo "  make setup     - Install dependencies"
	@echo "  make db-up     - Start PostgreSQL database"
	@echo "  make db-down   - Stop PostgreSQL database"
	@echo "  make migrate   - Run database migrations"
	@echo "  make run       - Run the FastAPI server"

setup:
	pip install -r requirements.txt

db-up:
	docker-compose up -d db

db-down:
	docker-compose down

migrate:
	alembic upgrade head

run:
	uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

