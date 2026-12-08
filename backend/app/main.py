"""FastAPI app — Universal Media Downloader API (spec §5.5)."""
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .api import router

app = FastAPI(title="Universal Media Downloader API", version="1.0.0",
              description="Paste a URL, analyze, select a real format, download. No accounts, temp storage only.")
app.add_middleware(CORSMiddleware, allow_origins=[o.strip() for o in os.environ.get("CORS_ORIGINS", "http://localhost:3000").split(",") if o.strip()],
                   allow_origin_regex=os.environ.get("CORS_ORIGIN_REGEX") or None,
                   allow_credentials=False, allow_methods=["GET", "POST", "DELETE"], allow_headers=["*"], expose_headers=["Content-Disposition"])
app.include_router(router, prefix="/api/v1")

@app.get("/")
def root():
    return {"service": "universal-media-downloader", "version": "1.0.0", "docs": "/docs"}
