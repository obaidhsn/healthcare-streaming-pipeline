from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..database import get_db
from .. import crud, schemas

router = APIRouter()

@router.get("/patients", response_model=list[schemas.PatientResponse])
def get_all_patients(db: Session = Depends(get_db)):
    patients_data = crud.get_patients(db)
    # Convert Row objects to dicts that match PatientResponse
    patients = []
    for row in patients_data:
        patients.append({
            "patient_id": row[0],
            "first_name": row[1],
            "last_name": row[2],
            "gender": row[3],
            "date_of_birth": row[4],
            "blood_group": row[5],
            "city": row[7],
            "country": row[8]
        })
    return patients

@router.get("/patients/{patient_id}", response_model=schemas.PatientResponse)
def get_patient(patient_id: int, db: Session = Depends(get_db)):
    return crud.get_patient(db, patient_id)