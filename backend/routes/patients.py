from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..database import get_db
from .. import crud, schemas

router = APIRouter()

@router.get("/patients", response_model=list[schemas.PatientResponse])
def get_all_patients(db: Session = Depends(get_db)):
    return crud.get_patients(db)

@router.get("/patients/{patient_id}", response_model=schemas.PatientResponse)
def get_patient(patient_id: int, db: Session = Depends(get_db)):
    return crud.get_patient(db, patient_id)