"""
FastAPI backend for the Romantic Compatibility Matchmaker.

Imports scoring logic directly from the parent matchmaker.py so there is no
duplication.  The trained model (model.npz) must exist in the parent directory
before starting this server — run  `python matchmaker.py train`  first.

Endpoints:
  GET  /health          healthcheck + pool size
  GET  /tags            list of all valid interest tags
  POST /match           score a custom profile against the pool
  GET  /users           list all pool users (paginated, includes tags)
  GET  /users/{user_id} single user profile with tags
"""

import sys
from pathlib import Path

import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator

# ── resolve parent directory so we can import matchmaker.py ───────────────────
PARENT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PARENT))

import matchmaker as mm   # noqa: E402

# ── load persisted model + CSV tags ──────────────────────────────────────────
MODEL_PATH = PARENT / "model.npz"

def _load():
    if not MODEL_PATH.exists():
        raise RuntimeError(
            f"Model file not found at {MODEL_PATH}. "
            "Run  'python matchmaker.py train'  from the project root first."
        )
    return mm.load_model(str(MODEL_PATH))

BETA, FEAT_MIN, FEAT_MAX, PROFILES_NORM = _load()
POOL_SIZE = len(PROFILES_NORM)

# Load tags and genders from CSV if available
if mm.CSV_PATH.exists():
    _, TAGS_LIST, GENDERS_LIST = mm.load_profiles_from_csv(mm.CSV_PATH)
else:
    TAGS_LIST    = [set() for _ in range(POOL_SIZE)]
    GENDERS_LIST = ["M"] * POOL_SIZE

# ── FastAPI app ───────────────────────────────────────────────────────────────
app = FastAPI(
    title="Romantic Compatibility Matchmaker API",
    version="1.0.0",
    description="Linear-regression compatibility scoring engine.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── helpers ───────────────────────────────────────────────────────────────────

def _denorm(norm_vec: np.ndarray) -> dict:
    """Convert a normalised feature vector back to raw values."""
    raw = norm_vec * (FEAT_MAX - FEAT_MIN) + FEAT_MIN
    names = mm.FEATURE_NAMES
    return {
        names[0]: round(float(raw[0]), 1),    # Age
        names[1]: int(round(float(raw[1]))),   # Activity Level
        names[2]: round(float(raw[2]), 4),     # Interest Overlap (derived)
        names[3]: round(float(raw[3]), 2),     # Location Proximity
        names[4]: int(round(float(raw[4]))),   # Communication Style
        names[5]: int(round(float(raw[5]))),   # Relationship Goal
        names[6]: int(round(float(raw[6]))),   # Education Level
    }


# ── schemas ───────────────────────────────────────────────────────────────────

class MatchRequest(BaseModel):
    age: float = Field(..., ge=18, le=60)
    activity_level: int = Field(..., ge=1, le=10)
    interests: list[str] = Field(default_factory=list,
                                  description="Selected interest tags from the vocabulary.")
    location_proximity: float = Field(..., ge=0.0, le=1.0)
    communication_style: int = Field(..., ge=1, le=10)
    relationship_goal: int = Field(..., ge=1, le=5)
    education_level: int = Field(..., ge=1, le=5)
    gender: str = Field(default="M", description="Your gender: 'M' or 'F'")
    gender_preference: str = Field(default="both",
                                    description="Who to match with: 'M', 'F', or 'both'")
    tau: float = Field(default=0.60, ge=0.0, le=1.0)

    @field_validator("interests")
    @classmethod
    def validate_interests(cls, v):
        unknown = set(v) - set(mm.INTEREST_TAGS)
        if unknown:
            raise ValueError(f"Unknown interest tags: {unknown}. Valid: {mm.INTEREST_TAGS}")
        return v

    @field_validator("gender")
    @classmethod
    def validate_gender(cls, v):
        if v not in ("M", "F"):
            raise ValueError("gender must be 'M' or 'F'")
        return v

    @field_validator("gender_preference")
    @classmethod
    def validate_gender_pref(cls, v):
        if v not in ("M", "F", "both"):
            raise ValueError("gender_preference must be 'M', 'F', or 'both'")
        return v


class MatchResult(BaseModel):
    user_id: int
    score: float
    features: dict
    interests: list[str]
    shared_interests: list[str]
    gender: str


class MatchResponse(BaseModel):
    matches: list[MatchResult]
    tau: float
    total_candidates: int
    query_interests: list[str]
    interest_overlap: float


class UserProfile(BaseModel):
    id: int
    features: dict
    interests: list[str]
    gender: str


class UsersResponse(BaseModel):
    users: list[UserProfile]
    total: int
    page: int
    page_size: int


# ── endpoints ─────────────────────────────────────────────────────────────────

@app.get("/health")
def health():
    return {"status": "ok", "pool_size": POOL_SIZE}


@app.get("/tags")
def get_tags():
    return {"tags": mm.INTEREST_TAGS}


@app.post("/match", response_model=MatchResponse)
def match(req: MatchRequest):
    query_tags       = set(req.interests)
    interest_overlap = mm.tags_to_overlap(list(query_tags))

    raw = np.array([
        req.age, req.activity_level, interest_overlap,
        req.location_proximity, req.communication_style,
        req.relationship_goal, req.education_level,
    ], dtype=float)

    query_norm = mm.normalize_single(raw, FEAT_MIN.copy(), FEAT_MAX.copy())

    # Build a filtered pool based on gender preference
    if req.gender_preference == "both":
        candidate_indices = [i for i in range(POOL_SIZE)]
    else:
        candidate_indices = [i for i in range(POOL_SIZE)
                             if GENDERS_LIST[i] == req.gender_preference]

    filtered_norm = PROFILES_NORM[candidate_indices]

    # Append query as last row; score_candidates uses pool-relative indices
    extended  = np.vstack([filtered_norm, query_norm])
    query_idx = len(extended) - 1

    top5_local, _ = mm.score_candidates(query_idx, extended, BETA, req.tau)

    # Map local indices back to global pool indices
    results = []
    for local_c, s in top5_local:
        c               = candidate_indices[local_c]
        candidate_tags  = TAGS_LIST[c]
        shared          = sorted(query_tags & candidate_tags)
        results.append(MatchResult(
            user_id=c,
            score=round(s, 4),
            features=_denorm(PROFILES_NORM[c]),
            interests=sorted(candidate_tags),
            shared_interests=shared,
            gender=GENDERS_LIST[c],
        ))

    return MatchResponse(
        matches=results,
        tau=req.tau,
        total_candidates=len(candidate_indices),
        query_interests=sorted(query_tags),
        interest_overlap=round(interest_overlap, 4),
    )


@app.get("/users", response_model=UsersResponse)
def list_users(page: int = 1, page_size: int = 20):
    if page < 1:
        raise HTTPException(status_code=400, detail="page must be >= 1")
    if not (1 <= page_size <= 100):
        raise HTTPException(status_code=400, detail="page_size must be 1–100")

    start  = (page - 1) * page_size
    end    = start + page_size
    slice_ = PROFILES_NORM[start:end]

    users = [
        UserProfile(
            id=start + i,
            features=_denorm(row),
            interests=sorted(TAGS_LIST[start + i]),
            gender=GENDERS_LIST[start + i],
        )
        for i, row in enumerate(slice_)
    ]
    return UsersResponse(users=users, total=POOL_SIZE, page=page, page_size=page_size)


@app.get("/users/{user_id}", response_model=UserProfile)
def get_user(user_id: int):
    if user_id < 0 or user_id >= POOL_SIZE:
        raise HTTPException(
            status_code=404,
            detail=f"User {user_id} not found (pool has {POOL_SIZE} users).",
        )
    return UserProfile(
        id=user_id,
        features=_denorm(PROFILES_NORM[user_id]),
        interests=sorted(TAGS_LIST[user_id]),
        gender=GENDERS_LIST[user_id],
    )
