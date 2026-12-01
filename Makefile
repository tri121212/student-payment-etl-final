.PHONY: config up down ps logs logs-mysql logs-postgres reset install psql

config:
	docker compose config

up:
	docker compose up -d

down:
	docker compose down

ps:
	docker compose ps

logs:
	docker compose logs -f

logs-mysql:
	docker compose logs -f mysql

logs-postgres:
	docker compose logs -f postgres

psql:
	docker compose exec postgres sh -c 'psql -U "$$POSTGRES_USER" -d "$$POSTGRES_DB"'

reset:
	docker compose down -v
	docker compose up -d

install:
	python3 -m pip install -r requirements.txt
