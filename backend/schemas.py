from pydantic import BaseModel
from datetime import date, datetime

class PatientBase(BaseModel):
    first_name: str
    last_name: str
    gender: str
    date_of_birth: date
    blood_group: str
    city: str
    country: str

class PatientResponse(PatientBase):
    patient_id: int

    class Config:
        from_attributes = True


class VitalsResponse(BaseModel):
    vital_id: int
    recorded_at: datetime
    heart_rate: int
    systolic_bp: int
    diastolic_bp: int
    blood_glucose: float
    bmi: float

    class Config:
        from_attributes = True


class DiagnosisResponse(BaseModel):
    diagnosis_id: int
    diagnosis_name: str
    severity: str
    status: str

    class Config:
        from_attributes = True