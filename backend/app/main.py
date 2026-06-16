from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import (
    changes,
    dashboard,
    objects,
    reviews,
    sources,
    tracking,
    workspaces,
)

app = FastAPI(title="P0 AI Workspace Monitor", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(workspaces.router)
app.include_router(sources.router)
app.include_router(tracking.router)
app.include_router(changes.router)
app.include_router(reviews.router)
app.include_router(dashboard.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}


# Keep the dynamic object routes last so they cannot shadow fixed API paths.
app.include_router(objects.router)
