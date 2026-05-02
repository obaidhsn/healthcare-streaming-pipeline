from sqlalchemy.orm import Session
from . import models

# Patients
def get_patients(db: Session):
    # Get distinct patients from healthcare_data table
    # Group by all patient fields to get one record per patient
    return db.query(
        models.Patient.patient_id,
        models.Patient.first_name,
        models.Patient.last_name,
        models.Patient.gender,
        models.Patient.date_of_birth,
        models.Patient.blood_group,
        models.Patient.marital_status,
        models.Patient.city,
        models.Patient.country
    ).group_by(
        models.Patient.patient_id,
        models.Patient.first_name,
        models.Patient.last_name,
        models.Patient.gender,
        models.Patient.date_of_birth,
        models.Patient.blood_group,
        models.Patient.marital_status,
        models.Patient.city,
        models.Patient.country
    ).all()

def get_patient(db: Session, patient_id: int):
    # Get a specific patient
    return db.query(models.Patient).filter(models.Patient.patient_id == patient_id).first()


# Diagnosis
def get_patient_diagnosis(db: Session, patient_id: int):
    # Get diagnosis records for a patient (where diagnosis fields are not null)
    return db.query(models.Diagnosis).filter(
        models.Diagnosis.patient_id == patient_id,
        models.Diagnosis.diagnosis_id.isnot(None)
    ).all()


# Vitals
def get_patient_vitals(db: Session, patient_id: int):
    # Get vitals records for a patient (where vital fields are not null)
    return db.query(models.Vitals).filter(
        models.Vitals.patient_id == patient_id,
        models.Vitals.vital_id.isnot(None)
    ).all()