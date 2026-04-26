from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..database import get_db
from .. import crud, schemas

router = APIRouter()

@router.get("/patients/{patient_id}/vitals", response_model=list[schemas.VitalsResponse])
def get_vitals(patient_id: int, db: Session = Depends(get_db)):
    return crud.get_patient_vitals(db, patient_id)