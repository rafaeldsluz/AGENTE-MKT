.PHONY: up down build logs shell migrate seed restart clean

up:
	docker compose up -d

down:
	docker compose down

build:
	docker compose build --no-cache

logs:
	docker compose logs -f

shell:
	docker compose exec backend bash

migrate:
	docker compose exec backend alembic upgrade head

seed:
	docker compose exec backend python scripts/seed_data.py

restart:
	docker compose restart

clean:
	docker compose down -v --remove-orphans

ps:
	docker compose ps

flower:
	@echo "Flower disponível em: http://localhost:5555"

monitor:
	@echo "API disponível em: http://localhost:8000/docs"
	@echo "Dashboard disponível em: http://localhost:3000"
	@echo "Flower disponível em: http://localhost:5555"
