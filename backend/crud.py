from sqlalchemy.orm import Session
from . import models

# Patients
def get_patients(db: Session):
    return db.query(models.Patient).all()

def get_patient(db: Session, patient_id: int):
    return db.query(models.Patient).filter(models.Patient.patient_id == patient_id).first()


# Vitals
def get_patient_vitals(db: Session, patient_id: int):
    return db.query(models.Vitals).filter(models.Vitals.patient_id == patient_id).all()


# Diagnosis
def get_patient_diagnosis(db: Session, patient_id: int):
    return db.query(models.Diagnosis).filter(models.Diagnosis.patient_id == patient_id).all()