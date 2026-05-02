from sqlalchemy import Column, Integer, String, Float, Date, TIMESTAMP, ForeignKey
from sqlalchemy.orm import relationship
from .database import Base

class Patient(Base):
    __tablename__ = "healthcare_data"

    patient_id = Column(Integer, primary_key=True, index=True)
    first_name = Column(String)
    last_name = Column(String)
    gender = Column(String)
    date_of_birth = Column(Date)
    blood_group = Column(String)
    marital_status = Column(String)
    city = Column(String)
    country = Column(String)

    # Note: Since all data is in one table, we'll query distinct patients
    # diagnosis and vitals will be queried separately from the same table


class Diagnosis(Base):
    __tablename__ = "healthcare_data"

    diagnosis_id = Column(Integer, primary_key=True)
    patient_id = Column(Integer)
    diagnosis_code = Column(String)
    diagnosis_name = Column(String)
    diagnosis_date = Column(Date)
    severity = Column(String)
    status = Column(String)


class Vitals(Base):
    __tablename__ = "healthcare_data"

    vital_id = Column(Integer, primary_key=True)
    patient_id = Column(Integer)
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