from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .database import Base, engine
from .routers import auth, cases, wallets, analysis, reports, audit
from .seed import seed

app = FastAPI(
    title="SIH26183 — Crypto Fraud Attribution & Exchange Identification Platform",
    description="Evidence-first decision-support platform for tracing suspect wallets to "
                "ranked exchange/VASP attribution candidates. Not a legal/financial decision-maker.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(cases.router)
app.include_router(wallets.router)
app.include_router(analysis.router)
app.include_router(reports.router)
app.include_router(audit.router)


@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)
    seed()


@app.get("/api/v1/health")
def health():
    return {"status": "ok", "env": settings.app_env}
