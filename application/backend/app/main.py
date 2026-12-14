import os

from fastapi import FastAPI


enable_docs = os.getenv(
    "ENABLE_DOCS", "true"
).strip().lower() in {"true", "1", "yes", "on"}


app = FastAPI(
    title="WebShield AI",
    version="0.2.0",
    docs_url="/api/docs" if enable_docs else None,
    openapi_url="/api/openapi.json" if enable_docs else None,
    redoc_url=None,
    swagger_ui_oauth2_redirect_url=None,
)


@app.get("/api/health", tags=["System"])
def health_check():
    return {"status": "ok"}