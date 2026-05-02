from backend.database import SessionLocal
from backend.models import Patient
from datetime import date

def seed_patients():
    db = SessionLocal()
    try:
        # Check if patients already exist
        existing = db.query(Patient).first()
        if existing:
            print("Patients already exist in database")
            return

        # Sample patients
        patients = [
            Patient(
                first_name="John",
                last_name="Doe",
                gender="Male",
                date_of_birth=date(1980, 1, 1),
                blood_group="O+",
                marital_status="Married",
                city="Karachi",
                country="Pakistan"
            ),
            Patient(
                first_name="Jane",
                last_name="Smith",
                gender="Female",
                date_of_birth=date(1990, 5, 15),
                blood_group="A+",
                marital_status="Single",
                city="Lahore",
                country="Pakistan"
            ),
            Patient(
                first_name="Ahmed",
                last_name="Khan",
                gender="Male",
                date_of_birth=date(1975, 12, 10),
                blood_group="B+",
                marital_status="Married",
                city="Islamabad",
                country="Pakistan"
            )
        ]

        for patient in patients:
            db.add(patient)

        db.commit()
        print("Successfully seeded 3 sample patients")

    except Exception as e:
        db.rollback()
        print(f"Error seeding patients: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    seed_patients()