# SIH26183 — Crypto Fraud Attribution & Exchange Identification Platform

Evidence-first decision-support platform that traces a suspect crypto wallet's
fund flow across hops, matches it against a label registry (exchanges, VASPs,
mixers, bridges), and produces ranked attribution candidates with an
explainable confidence score, a risk score, detected laundering typologies,
and a court-ready PDF investigation report.

**This is decision support, not a legal or financial determination.** Every
attribution carries a confidence band and an explicit limitations statement;
the system never silently overclaims.

Built against the MVP "Must Have" cut line (frozen PRD, section 57): case
management, wallet intake, multi-hop tracing, label matching, attribution
scoring, typology detection, risk scoring, evidence logging, graph
visualization, PDF reporting, and full RBAC + audit logging — running
end-to-end offline against a seeded fixture dataset so the demo never depends
on live blockchain APIs or network access.

## Quick start (Docker Compose — production-shaped)

```bash
docker compose up --build -d
make seed        # idempotent; also runs automatically on backend startup
```

Open **http://localhost** (Nginx serves the frontend on `/` and proxies
`/api/*` to the backend).

## Quick start (local dev, zero Docker)

Backend (SQLite, zero external services):
```bash
cd backend
pip install -r requirements.txt --break-system-packages
uvicorn app.main:app --reload --port 8000
```
The backend auto-creates tables and seeds demo users on startup.

Frontend:
```bash
cd frontend
npm install
cp .env.local.example .env.local   # points at http://localhost:8000
npm run dev
```
Open **http://localhost:3000**.

## Demo accounts (seeded automatically)

| Role         | Email                          | Password       |
|--------------|---------------------------------|----------------|
| ADMIN        | admin@sih26183.demo            | Admin@12345    |
| INVESTIGATOR | investigator@sih26183.demo     | Invest@12345   |
| SUPERVISOR   | supervisor@sih26183.demo       | Super@12345    |

## Jury demo script (offline, no network required)

The seeded fixture dataset (`backend/app/fixtures/demo_dataset.json`) covers
all four canonical demo scenarios. On the case page, use the "Offline demo
fixtures" quick-select buttons, or submit these manually:

| Scenario | Chain | Address | Expected outcome |
|---|---|---|---|
| 1. Direct attribution | ETH | `0xSUSPECT0001` | 2 hops straight to a labeled exchange, HIGH+ confidence |
| 2. Complex layering | ETH | `0xSUSPECT0002` | Fan-out → mixer → convergence at a VASP; TYP-FANOUT + TYP-MIXER detected |
| 3. Cross-chain | ETH | `0xSUSPECT0003` | ETH → bridge → TRON VASP; TYP-BRIDGE detected, candidate reached across chains |
| 4. Uncertainty | BTC | `1SUSPECT0004` | Long, weak path to an exchange; confidence stays below VERY_HIGH — the system doesn't overclaim |

For each: submit wallet → **Run analysis** → inspect the fund-flow graph,
ranked candidates, risk score, typologies, and evidence log → download the
PDF investigation report.

## Architecture (frozen, per PRD section 4–5)

```
                    ┌────────┐
   Browser  ──────▶ │ Nginx  │──▶ /            → Next.js frontend (App Router, Cytoscape.js graph)
                    │        │──▶ /api/*       → FastAPI backend
                    └────────┘
                                     │
                          FastAPI (JWT auth, RBAC, REST API)
                                     │
                    ┌────────────────┼─────────────────┐
              PostgreSQL        Trace/Attribution/     Celery worker
             (source of         Typology/Risk engines   (+ Redis broker)
              truth)            (NetworkX-based)         — async analysis
                                                            in production
```

- **Adapter pattern** (`app/services/adapters/`) isolates chain data access
  behind a common interface. The shipped `FixtureAdapter` is the guaranteed
  offline fallback tier (Primary provider → Secondary → Local fixture, per
  FR-04); swap in a real provider adapter without touching the trace engine.
- **Attribution scoring** (`app/services/attribution.py`) implements the
  frozen weighted formula exactly: `0.35·label + 0.25·path_proximity +
  0.15·deposit_pattern + 0.10·temporal + 0.10·cluster + 0.05·behavioral`.
  Direct on-chain evidence (a reached labeled deposit address) is always
  flagged and surfaced — the model never overrides direct evidence.
- **Risk scoring** (`app/services/risk_engine.py`) uses the frozen 0–100
  weighted-factor table with explainable per-factor breakdown.
- **Analysis runs execute synchronously inline** for the demo (zero
  background-worker dependency); `app/celery_app.py` wires the identical
  orchestrator into a Celery task for the scaled Postgres+Redis production
  deployment in `docker-compose.yml`.
- **Audit log** is a hash-chained, tamper-evident append-only log
  (`app/routers/audit.py`).

## Tests

```bash
cd backend
pytest -q
```
Covers all four demo scenarios at the engine level (trace → attribution →
typology → risk), confidence-band boundaries, and the "no overclaiming on an
unlabeled/unknown wallet" guarantee.

## Repo layout

```
backend/
  app/
    main.py              FastAPI app + router wiring
    config.py             Settings (env-driven; SQLite fallback for demo)
    models.py              SQLAlchemy domain models (PRD §6)
    schemas.py              Pydantic request/response schemas
    security.py               JWT auth + RBAC dependency
    seed.py                     Demo user seeding
    celery_app.py                 Production async analysis task
    fixtures/demo_dataset.json     Offline seeded blockchain fixture data
    services/
      adapters/                    Chain adapter interface + fixture impl
      trace_engine.py               FR-05/06 traversal + graph construction
      attribution.py                 FR-07 frozen scoring formula
      typology.py                     FR-08 laundering pattern rules
      risk_engine.py                   FR-10 frozen risk factor table
      report_generator.py               PDF investigation report (ReportLab)
      orchestrator.py                    Ties the pipeline together
    routers/                        auth, cases, wallets, analysis, reports, audit
  tests/test_engine.py            Engine-level pytest suite
frontend/
  app/                    Next.js 14 App Router pages (login, dashboard, case, run results)
  components/GraphView.tsx  Cytoscape.js fund-flow graph
  lib/api.ts                 Typed API client
nginx/nginx.conf         Single entry point reverse proxy
docker-compose.yml       Full frozen-architecture stack
Makefile                  up / down / seed / reset-demo / test shortcuts
```

## Known simplifications vs. the full enterprise PRD

This build targets the "Must Have" MVP cut line, not all 60 PRD sections.
Notably out of scope here: live blockchain provider integrations (Etherscan/
Blockchair/etc. — the adapter interface is ready for them), ML-based
behavioral clustering (rule-based typologies only), multi-tenant org
management, SSO/MFA, and the full compliance/retention automation suite.
These are structured as clean extension points, not dead ends.
