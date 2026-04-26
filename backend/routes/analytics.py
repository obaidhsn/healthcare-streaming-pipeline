from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from ..database import get_db
from .. import models

router = APIRouter()

# Disease distribution
@router.get("/analytics/disease-distribution")
def disease_distribution(db: Session = Depends(get_db)):
    result = (
        db.query(models.Diagnosis.diagnosis_name, func.count().label("count"))
        .group_by(models.Diagnosis.diagnosis_name)
        .all()
    )

    return [{"disease": r[0], "count": r[1]} for r in result]


# Risk score
@router.get("/analytics/risk-score/{patient_id}")
def risk_score(patient_id: int, db: Session = Depends(get_db)):
    vitals = (
        db.query(models.Vitals)
        .filter(models.Vitals.patient_id == patient_id)
        .order_by(models.Vitals.recorded_at.desc())
        .first()
    )

    if not vitals:
        return {"risk_score": 0}

    score = 0

    if vitals.systolic_bp > 140:
        score += 1
    if vitals.blood_glucose > 140:
        score += 1
    if vitals.bmi > 30:
        score += 1

    return {"risk_score": score}