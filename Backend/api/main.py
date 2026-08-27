from __future__ import annotations

import hashlib
import json
import logging
import os
import time
from contextlib import asynccontextmanager
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator
from starlette.middleware.base import BaseHTTPMiddleware

load_dotenv()

from src.recommender import build_routine, load_data
from src.llm_narrator import generate_routine_narrative
from src.config import VALID_SKIN_TYPES, CONCERN_KEYWORDS, ALLERGEN_CATEGORIES

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

_ROUTINE_CACHE: dict[str, dict] = {}


def _cache_key(skin_type, concerns, avoid_allergens, budget_max) -> str:
    payload = json.dumps(
        {"s": skin_type, "c": sorted(concerns), "a": sorted(avoid_allergens), "b": budget_max},
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode()).hexdigest()


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        t0 = time.perf_counter()
        response = await call_next(request)
        ms = (time.perf_counter() - t0) * 1000
        logger.info("%s %s → %d  (%.1f ms)", request.method, request.url.path, response.status_code, ms)
        return response


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Loading product data and building TF-IDF index…")
    df, idf = load_data()
    app.state.df = df
    app.state.idf = idf
    logger.info("Ready. %d products loaded.", len(df))
    yield


app = FastAPI(title="Skincare Routine Recommender API", version="1.0.0", lifespan=lifespan)

app.add_middleware(RequestLoggingMiddleware)

frontend_origin = os.environ.get("FRONTEND_ORIGIN", "http://localhost:5173")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[frontend_origin],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.exception_handler(422)
async def validation_error_handler(request: Request, exc):
    errors = exc.errors() if hasattr(exc, "errors") else []
    messages = [e.get("msg", "Invalid input") for e in errors]
    return JSONResponse(
        status_code=422,
        content={"error": "Invalid request", "detail": messages},
    )


class RecommendRequest(BaseModel):
    skin_type: Optional[str] = Field(None)
    concerns: list[str] = Field(..., min_length=1)
    avoid_allergens: list[str] = Field(default_factory=list)
    budget_max: Optional[float] = Field(None, gt=0)

    @field_validator("skin_type")
    @classmethod
    def validate_skin_type(cls, v):
        if v is not None and v not in VALID_SKIN_TYPES:
            raise ValueError(f"skin_type must be one of {VALID_SKIN_TYPES}, got '{v}'")
        return v

    @field_validator("concerns")
    @classmethod
    def validate_concerns(cls, v):
        invalid = [c for c in v if c not in CONCERN_KEYWORDS]
        if invalid:
            raise ValueError(f"Unknown concern key(s): {invalid}. Valid: {list(CONCERN_KEYWORDS.keys())}")
        return v

    @field_validator("avoid_allergens")
    @classmethod
    def validate_allergens(cls, v):
        invalid = [a for a in v if a not in ALLERGEN_CATEGORIES]
        if invalid:
            raise ValueError(f"Unknown allergen key(s): {invalid}. Valid: {list(ALLERGEN_CATEGORIES.keys())}")
        return v


class RoutineStepResult(BaseModel):
    status: str
    message: Optional[str] = None
    brand: Optional[str] = None
    name: Optional[str] = None
    price: Optional[int] = None
    rank: Optional[float] = None
    match_score: Optional[float] = None
    reasons: Optional[list[str]] = None
    skin_type_confirmed: Optional[bool] = None
    buy_link: Optional[str] = None


class RecommendResponse(BaseModel):
    routine: dict[str, RoutineStepResult]
    narrative: Optional[str] = None
    cached: bool = False


@app.get("/health", tags=["ops"])
def health_check():
    return {"status": "ok"}


@app.get("/concerns", tags=["meta"])
def get_concerns():
    return {
        key: {"keywords": kws, "label": key.replace("_", " ").title()}
        for key, kws in CONCERN_KEYWORDS.items()
    }


@app.get("/allergens", tags=["meta"])
def get_allergens():
    return {
        key: {"keywords": kws, "label": key.replace("_", " ").title()}
        for key, kws in ALLERGEN_CATEGORIES.items()
    }


@app.post("/recommend", response_model=RecommendResponse, tags=["recommend"])
def recommend(payload: RecommendRequest, request: Request):
    df = request.app.state.df
    idf = request.app.state.idf

    key = _cache_key(payload.skin_type, payload.concerns, payload.avoid_allergens, payload.budget_max)
    if key in _ROUTINE_CACHE:
        cached_routine = _ROUTINE_CACHE[key]
        routine_typed = {step: RoutineStepResult(**info) for step, info in cached_routine.items()}
        narrative = generate_routine_narrative(cached_routine) if os.environ.get("GEMINI_API_KEY") else None
        return RecommendResponse(routine=routine_typed, narrative=narrative, cached=True)

    try:
        routine_raw = build_routine(
            df=df,
            idf=idf,
            skin_type=payload.skin_type,
            concerns=payload.concerns,
            avoid_allergens=payload.avoid_allergens,
            budget_max=payload.budget_max,
        )
    except Exception as exc:
        logger.exception("build_routine raised unexpectedly")
        raise HTTPException(status_code=500, detail="Recommendation engine error.") from exc

    _ROUTINE_CACHE[key] = routine_raw

    narrative: Optional[str] = None
    if os.environ.get("GEMINI_API_KEY"):
        narrative = generate_routine_narrative(routine_raw)

    routine_typed = {step: RoutineStepResult(**info) for step, info in routine_raw.items()}
    return RecommendResponse(routine=routine_typed, narrative=narrative, cached=False)
