from fastapi import FastAPI, Depends, HTTPException  # type: ignore
from fastapi.middleware.cors import CORSMiddleware  # type: ignore
from sqlalchemy.orm import Session  # type: ignore
from datetime import datetime

from database import SessionLocal, ScanResult, init_db

app = FastAPI(title="Container Vulnerability Scanner API")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    init_db()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.get("/")
def health():
    return {"status": "API is running"}


@app.post("/scan")
def scan_image(image_name: str, db: Session = Depends(get_db)):
    scan = ScanResult(
        image_name=image_name,
        scan_date=datetime.utcnow(),
        status="pending"
    )
    db.add(scan)
    db.commit()
    db.refresh(scan)

    return {
        "message": "Scan request added to queue",
        "scan_id": scan.id,
        "image_name": scan.image_name,
        "status": scan.status
    }


@app.get("/history")
def get_history(db: Session = Depends(get_db)):
    results = db.query(ScanResult).order_by(ScanResult.scan_date.desc()).all()
    return [
        {
            "id": r.id,
            "image_name": r.image_name,
            "scan_date": r.scan_date.isoformat() if r.scan_date else None,
            "status": r.status,
            "total_vulnerabilities": r.total_vulnerabilities,
            "critical": r.critical_count,
            "high": r.high_count,
            "medium": r.medium_count,
            "low": r.low_count
        }
        for r in results
    ]


@app.get("/scan/{scan_id}")
def get_scan(scan_id: int, db: Session = Depends(get_db)):
    scan = db.query(ScanResult).filter(ScanResult.id == scan_id).first()
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")
    return {
        "id": scan.id,
        "image_name": scan.image_name,
        "scan_date": scan.scan_date.isoformat() if scan.scan_date else None,
        "status": scan.status,
        "total_vulnerabilities": scan.total_vulnerabilities,
        "critical": scan.critical_count,
        "high": scan.high_count,
        "medium": scan.medium_count,
        "low": scan.low_count
    }

