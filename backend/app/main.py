import logging
from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.api.routes import files, history, impact, predict, intelligence, repositories
from app.core.config import settings
from app.core.database import get_db

logging.basicConfig(level=settings.log_level, format="%(asctime)s %(levelname)s %(name)s %(message)s")
app = FastAPI(title="Software Archaeologist API", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins.split(","),
                   allow_methods=["GET", "POST"], allow_headers=["Content-Type"])
app.include_router(repositories.router)
app.include_router(files.router)
app.include_router(intelligence.router)
app.include_router(history.router)
app.include_router(impact.router)
app.include_router(predict.router)

@app.get("/health")
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok"}
