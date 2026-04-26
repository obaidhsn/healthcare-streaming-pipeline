from sqlalchemy import Column, Integer, String, Float, Date, TIMESTAMP, ForeignKey
from sqlalchemy.orm import relationship
from .database import Base

class Patient(Base):
    __tablename__ = "patients"

    patient_id = Column(Integer, primary_key=True, index=True)
    first_name = Column(String)
    last_name = Column(String)
    gender = Column(String)
    date_of_birth = Column(Date)
    blood_group = Column(String)
    marital_status = Column(String)
    city = Column(String)
    country = Column(String)

    diagnosis = relationship("Diagnosis", back_populates="patient")
    vitals = relationship("Vitals", back_populates="patient")


class Diagnosis(Base):
    __tablename__ = "diagnosis"

    diagnosis_id = Column(Integer, primary_key=True)
    patient_id = Column(Integer, ForeignKey("patients.patient_id"))
    diagnosis_code = Column(String)
    diagnosis_name = Column(String)
    diagnosis_date = Column(Date)
    severity = Column(String)
    status = Column(String)

    patient = relationship("Patient", back_populates="diagnosis")


class Vitals(Base):
    __tablename__ = "vitals"

    vital_id = Column(Integer, primary_key=True)
    patient_id = Column(Integer, ForeignKey("patients.patient_id"))
    recorded_at = Column(TIMESTAMP)

    heart_rate = Column(Integer)
    systolic_bp = Column(Integer)
    diastolic_bp = Column(Integer)
    temperature = Column(Float)
    respiratory_rate = Column(Integer)
    oxygen_saturation = Column(Float)
    blood_glucose = Column(Float)
    bmi = Column(Float)

    patient = relationship("Patient", back_populates="vitals")