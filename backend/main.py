from fastapi import FastAPI, Request, Depends
from fastapi.responses import Response
from fastapi.security import HTTPBasic, HTTPBasicCredentials
import secrets

from ai_travel_enterprise.backend.routes.api import router
from ai_travel_enterprise.backend.core.orchestrator import start_ai_loop
from ai_travel_enterprise.backend.database.db import init_db
from ai_travel_enterprise.backend.config import REDIS_URL, METRICS_BASIC_USER, METRICS_BASIC_PASS
from ai_travel_enterprise.backend.utils.redis_cb import preload_lua_for_prefix

try:
    from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
except Exception:
    generate_latest = None
    CONTENT_TYPE_LATEST = 'text/plain; version=0.0.4'


app = FastAPI(title="AI Travel Enterprise SI")
app.include_router(router)


@app.on_event("startup")
async def startup_event():
    # initialize database tables and start background AI loop
    init_db()
    # Preload Lua scripts into Redis for circuit-breakers so workers can use EVALSHA
    if REDIS_URL:
        try:
            preload_lua_for_prefix(REDIS_URL, 'cb:amadeus_offers')
            preload_lua_for_prefix(REDIS_URL, 'cb:stripe')
        except Exception:
            pass

    start_ai_loop()


security = HTTPBasic()


@app.get("/metrics")
def metrics(request: Request, credentials: HTTPBasicCredentials = Depends(security)):
    # Protect metrics with HTTP Basic if credentials configured
    if METRICS_BASIC_USER and METRICS_BASIC_PASS:
        correct_user = secrets.compare_digest(credentials.username, METRICS_BASIC_USER)
        correct_pass = secrets.compare_digest(credentials.password, METRICS_BASIC_PASS)
        if not (correct_user and correct_pass):
            return Response(status_code=401, content=b'Unauthorized')

    if generate_latest is None:
        return Response(content="prometheus_client not installed", media_type="text/plain")
    data = generate_latest()
    return Response(content=data, media_type=CONTENT_TYPE_LATEST)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("ai_travel_enterprise.backend.main:app", host="0.0.0.0", port=8000, reload=True)
