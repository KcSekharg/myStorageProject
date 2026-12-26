import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import Base, engine
from app.middleware.client_cert import ClientCertMiddleware
from app.middleware.rate_limit import RateLimitMiddleware
from app.migrations import run_sqlite_patches
from app.routers import admin, agents, billing, customers, dashboard, storage
from app.startup import bootstrap_app
from app.telemetry_otel import instrument_app
from app.workers.rebuild_worker import run_rebuild_worker

bootstrap_app()
if not settings.use_alembic_on_startup:
    Base.metadata.create_all(bind=engine)
    run_sqlite_patches(engine)
else:
    run_sqlite_patches(engine)


@asynccontextmanager
async def lifespan(app: FastAPI):
    stop = asyncio.Event()
    worker_task = None
    if settings.rebuild_worker_enabled:
        worker_task = asyncio.create_task(run_rebuild_worker(stop))
    yield
    stop.set()
    if worker_task:
        await worker_task


app = FastAPI(
    title="CrowdStorage Control Plane",
    description="Agent telemetry, proof-of-storage, wallets, replication, customer object API",
    version="0.7.0",
    lifespan=lifespan,
    docs_url="/docs" if settings.openapi_enabled else None,
    redoc_url="/redoc" if settings.openapi_enabled else None,
    openapi_url="/openapi.json" if settings.openapi_enabled else None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RateLimitMiddleware)
app.add_middleware(ClientCertMiddleware)
instrument_app(app)

app.include_router(agents.router)
app.include_router(customers.router)
app.include_router(storage.router)
app.include_router(admin.router)
app.include_router(dashboard.router)
app.include_router(billing.router)


@app.get("/health")
def health():
    return {
        "status": "ok",
        "version": "0.7.0",
        "app_env": settings.app_env,
    }