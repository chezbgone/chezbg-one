.PHONY: proxy bounce rainbgone vodder-view update

# Compose uses this tag for both app images.
export RELEASE

proxy:
	mkdir -p static/bounce
	docker network inspect caddy >/dev/null 2>&1 || docker network create --ipv6 caddy
	docker compose -f compose.yaml pull
	docker compose -f compose.yaml up --wait --wait-timeout 60 --remove-orphans
	docker compose -f compose.yaml exec -T caddy-proxy caddy reload --config /etc/caddy/Caddyfile --adapter caddyfile

bounce:
	sh scripts/bounce.sh

rainbgone:
	test -f secrets/rainbgone.env || (echo 'Create secrets/rainbgone.env from its example.' >&2; exit 1)
	docker compose -f projects/rainbgone/compose.yaml pull
	docker compose -f projects/rainbgone/compose.yaml up --pull never --force-recreate --wait --wait-timeout 60
	curl --fail --location --silent --show-error --output /dev/null --retry 8 --retry-all-errors --retry-delay 3 --max-time 25 https://rainbgone.chezbg.one/

vodder-view:
	test -f secrets/vodder-view.env || (echo 'Create secrets/vodder-view.env from its example.' >&2; exit 1)
	docker compose -f projects/vodder-view/compose.yaml pull
	docker compose -f projects/vodder-view/compose.yaml up --pull never --force-recreate --wait --wait-timeout 60
	curl --fail --silent --show-error --output /dev/null --retry 8 --retry-all-errors --retry-delay 3 --max-time 8 https://vods.chezbg.one/
	curl --fail --silent --show-error --max-time 8 https://vods.chezbg.one/api/health | grep -Fq 'Server is running'

update:
	python3 scripts/update.py
