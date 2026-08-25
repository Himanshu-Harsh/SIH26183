.PHONY: up down logs seed reset-demo backend-dev frontend-dev test

up:
	docker compose up --build -d

down:
	docker compose down

logs:
	docker compose logs -f

seed:
	docker compose exec backend python -m app.seed

reset-demo:
	docker compose exec postgres psql -U sih_user -d sih26183 -c "TRUNCATE cases, wallets, transactions, analysis_runs, evidence, attribution_candidates, risk_assessments, typology_findings, audit_events RESTART IDENTITY CASCADE;"
	$(MAKE) seed

backend-dev:
	cd backend && uvicorn app.main:app --reload --port 8000

frontend-dev:
	cd frontend && npm run dev

test:
	cd backend && pytest -q
