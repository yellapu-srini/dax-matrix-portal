.PHONY: install api web dev test lint

install:
	uv sync
	cd web && npm install

api:
	uv run --package matrix-portal-api uvicorn matrix_portal.app:app \
		--reload --port 8080

web:
	cd web && npm run dev

dev:
	@echo "Start the API and the web dev server in two terminals:"
	@echo "  make api   # http://localhost:8080"
	@echo "  make web   # http://localhost:3000"

test:
	uv run --package matrix-portal-api pytest api/tests -q

lint:
	uv run ruff check api
	cd web && npm run typecheck
