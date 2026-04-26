from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..database import get_db
from .. import crud, schemas

router = APIRouter()

@router.get("/patients/{patient_id}/diagnosis", response_model=list[schemas.DiagnosisResponse])
def get_diagnosis(patient_id: int, db: Session = Depends(get_db)):
    return crud.get_patient_diagnosis(db, patient_id)