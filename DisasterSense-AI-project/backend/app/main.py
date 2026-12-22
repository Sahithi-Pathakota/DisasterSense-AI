import base64
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal
from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import DateTime, Float, String, Text, create_engine, inspect, select, text
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from dotenv import load_dotenv
import os
from app.nlp_agent import analyze_emergency_report
from app.geo_agent import locate
from app.vision_agent import analyze_image
from app.rag_agent import retrieve_guidance
from app.weather_agent import SAMPLE_WEATHER, fetch_rainfall_forecast_24h, fetch_weather_assessment
from app.live_cyclone import fetch_latest_advisory

load_dotenv()

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://disastersense:devpassword@127.0.0.1:5432/disastersense",
)
PROJECT_DIR = Path(__file__).resolve().parents[1]
UPLOAD_DIR = PROJECT_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def make_engine(url: str):
    if url.startswith("sqlite"):
        return create_engine(url, connect_args={"check_same_thread": False})
    return create_engine(url, pool_pre_ping=True, connect_args={"connect_timeout": 3})


engine = make_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

Severity = Literal["Low", "Medium", "High", "Critical"]


class Base(DeclarativeBase):
    pass


class IncidentRecord(Base):
    __tablename__ = "incidents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    hazard_type: Mapped[str] = mapped_column(String(50), nullable=False)
    severity: Mapped[str] = mapped_column(String(10), nullable=False, index=True)
    location: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    source_name: Mapped[str] = mapped_column(String(120), nullable=False, default="User submitted")
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    image_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class IncidentCreate(BaseModel):
    title: str = Field(min_length=3, max_length=120)
    hazard_type: str = Field(min_length=2, max_length=50)
    severity: Severity
    location: str = Field(min_length=2, max_length=120)
    description: str = Field(min_length=5, max_length=1000)
    source_name: str = Field(default="User submitted", min_length=2, max_length=120)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    image_url: str | None = Field(default=None, max_length=300)


class Incident(IncidentCreate):
    id: str
    created_at: datetime

    model_config = {"from_attributes": True}


class NLPAnalyzeRequest(BaseModel):
    report: str = Field(min_length=5, max_length=2000)


class ImageUpload(BaseModel):
    data_url: str = Field(min_length=30, max_length=4_300_000)


class GuidanceRequest(BaseModel):
    query: str = Field(min_length=3, max_length=2000)
    hazard: str = Field(default="", max_length=50)


app = FastAPI(title="DisasterSense AI API", version="0.2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")


def get_db():
    with SessionLocal() as session:
        yield session


def seed_demo_data(session: Session):
    if session.scalar(select(IncidentRecord.id).limit(1)) is not None:
        return
    examples = [
        IncidentRecord(
            id="demo-flood-001",
            title="Sample: rising river near a market",
            hazard_type="Flood",
            severity="High",
            location="Hyderabad, Telangana",
            description="Fictional demonstration scenario set in Hyderabad. This does not describe a current event.",
            source_name="Fictional sample",
            latitude=17.3850,
            longitude=78.4867,
            created_at=datetime.now(timezone.utc),
        ),
        IncidentRecord(
            id="demo-storm-002",
            title="Sample: strong winds on the coast",
            hazard_type="Cyclone",
            severity="Medium",
            location="Visakhapatnam, Andhra Pradesh",
            description="Fictional demonstration scenario set in Visakhapatnam. This does not describe a current event.",
            source_name="Fictional sample",
            latitude=17.6868,
            longitude=83.2185,
            created_at=datetime.now(timezone.utc),
        ),
    ]
    session.add_all(examples)
    session.commit()


def update_demo_locations(session: Session):
    """Replace old placeholder labels on the two built-in demo rows only."""
    replacements = {
        "demo-flood-001": {
            "title": "Sample: rising river near a market",
            "location": "Hyderabad, Telangana",
            "description": "Fictional demonstration scenario set in Hyderabad. This does not describe a current event.",
            "source_name": "Fictional sample",
            "latitude": 17.385,
            "longitude": 78.4867,
        },
        "demo-storm-002": {
            "title": "Sample: strong winds on the coast",
            "location": "Visakhapatnam, Andhra Pradesh",
            "description": "Fictional demonstration scenario set in Visakhapatnam. This does not describe a current event.",
            "source_name": "Fictional sample",
            "latitude": 17.6868,
            "longitude": 83.2185,
        },
    }
    changed = False
    for incident_id, fields in replacements.items():
        incident = session.get(IncidentRecord, incident_id)
        if incident is not None:
            for name, value in fields.items():
                setattr(incident, name, value)
            changed = True
    if changed:
        session.commit()


@app.on_event("startup")
def initialize_database():
    global engine, SessionLocal
    try:
        Base.metadata.create_all(bind=engine)
        with engine.begin() as connection:
            columns = {column["name"] for column in inspect(connection).get_columns("incidents")}
            if "image_url" not in columns:
                connection.execute(text("ALTER TABLE incidents ADD COLUMN image_url TEXT"))
    except Exception as exc:
        if DATABASE_URL.startswith("sqlite"):
            print(f"Local incident database unavailable: {exc}")
            return
        print(f"PostgreSQL unavailable; using local SQLite for this development run: {exc}")
        engine.dispose()
        sqlite_path = PROJECT_DIR / "disastersense.db"
        engine = make_engine(f"sqlite:///{sqlite_path.as_posix()}")
        SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
        Base.metadata.create_all(bind=engine)
        with engine.begin() as connection:
            columns = {column["name"] for column in inspect(connection).get_columns("incidents")}
            if "image_url" not in columns:
                connection.execute(text("ALTER TABLE incidents ADD COLUMN image_url TEXT"))
    with SessionLocal() as session:
        seed_demo_data(session)
        update_demo_locations(session)


@app.post("/api/nlp/analyze")
def analyze_report(payload: NLPAnalyzeRequest):
    return analyze_emergency_report(payload.report)



@app.post("/api/geo/locate")
def locate_report(payload: NLPAnalyzeRequest):
    return locate(payload.report)

@app.post("/api/rag/guidance")
def guidance(payload: GuidanceRequest):
    try:
        return retrieve_guidance(payload.query, payload.hazard)
    except (ImportError, OSError, RuntimeError) as exc:
        raise HTTPException(status_code=503, detail="Semantic RAG unavailable. Install requirements-rag.txt and check model download access.") from exc

@app.post("/api/vision/analyze")
def vision_analyze(payload: ImageUpload):
    try:
        return analyze_image(payload.data_url)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except (ImportError, OSError, RuntimeError) as exc:
        raise HTTPException(status_code=503, detail="Install requirements-vision.txt and check model download access.") from exc

@app.get("/api/weather/risk")
def weather_risk(
    latitude: float = Query(ge=-90, le=90),
    longitude: float = Query(ge=-180, le=180),
):
    try:
        return fetch_rainfall_forecast_24h(latitude, longitude)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Weather source unavailable: {exc}")


@app.get("/api/weather/assessment")
def weather_assessment(
    latitude: float = Query(ge=-90, le=90),
    longitude: float = Query(ge=-180, le=180),
):
    try:
        return fetch_weather_assessment(latitude, longitude)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Weather source unavailable: {exc}")


@app.get("/api/weather/sample")
def weather_sample():
    return SAMPLE_WEATHER


@app.post("/api/images", status_code=201)
def upload_image(payload: ImageUpload):
    match = re.fullmatch(r"data:(image/(?:jpeg|png|webp|gif));base64,([A-Za-z0-9+/=]+)", payload.data_url)
    if not match:
        raise HTTPException(status_code=415, detail="Use a JPG, PNG, WebP, or GIF image.")
    mime_type, encoded = match.groups()
    try:
        image_bytes = base64.b64decode(encoded, validate=True)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Image data is invalid.") from exc
    if not image_bytes or len(image_bytes) > 3 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Images must be smaller than 3 MB.")
    signatures = {
        "image/jpeg": image_bytes.startswith(b"\xff\xd8\xff"),
        "image/png": image_bytes.startswith(b"\x89PNG\r\n\x1a\n"),
        "image/webp": len(image_bytes) > 12 and image_bytes.startswith(b"RIFF") and image_bytes[8:12] == b"WEBP",
        "image/gif": image_bytes.startswith((b"GIF87a", b"GIF89a")),
    }
    if not signatures[mime_type]:
        raise HTTPException(status_code=415, detail="Image content does not match its file type.")
    extension = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp", "image/gif": "gif"}[mime_type]
    filename = f"{uuid4()}.{extension}"
    (UPLOAD_DIR / filename).write_bytes(image_bytes)
    return {"image_url": f"/uploads/{filename}", "mime_type": mime_type, "size_bytes": len(image_bytes)}


@app.get("/api/cyclone/latest")
def latest_cyclone_advisory():
    try:
        return fetch_latest_advisory()
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Latest official IMD bulletin unavailable: {exc}")


@app.get("/api/health")
def health_check(db: Session = Depends(get_db)):
    try:
        db.execute(select(1))
        return {"status": "ok", "database": "connected", "service": "DisasterSense AI API"}
    except Exception:
        raise HTTPException(status_code=503, detail="Database is unavailable")


@app.get("/api/incidents", response_model=list[Incident])
def list_incidents(
    severity: Severity | None = Query(default=None),
    db: Session = Depends(get_db),
):
    query = select(IncidentRecord).order_by(IncidentRecord.created_at.desc())
    if severity is not None:
        query = query.where(IncidentRecord.severity == severity)
    return db.scalars(query).all()


@app.post("/api/incidents", response_model=Incident, status_code=201)
def create_incident(payload: IncidentCreate, db: Session = Depends(get_db)):
    incident = IncidentRecord(
        id=str(uuid4()),
        created_at=datetime.now(timezone.utc),
        **payload.model_dump(),
    )
    db.add(incident)
    db.commit()
    db.refresh(incident)
    return incident


@app.get("/api/incidents/{incident_id}", response_model=Incident)
def get_incident(incident_id: str, db: Session = Depends(get_db)):
    incident = db.get(IncidentRecord, incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    return incident
