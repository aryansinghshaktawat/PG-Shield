.PHONY: up down build logs test backup reset clean ps

up:
	docker compose up -d --build

down:
	docker compose down

clean:
	docker compose down -v --remove-orphans

ps:
	docker compose ps

logs:
	docker logs -f pgshield-sentinel

test:
	python3 tests/attack_simulator.py

backup:
	set -a; . ./.env; set +a; sh scripts/encrypted_backup.sh

reset:
	sh scripts/reset_demo.sh
