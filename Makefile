.PHONY: config up down ps logs reset install

config:
	docker compose config

up:
	docker compose up -d

down:
	docker compose down

ps:
	docker compose ps

logs:
	docker compose logs -f mysql

reset:
	docker compose down -v
	docker compose up -d

install:
	python3 -m pip install -r requirements.txt
