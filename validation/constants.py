"""Shared validation constants for healthcare data."""

# ------------------------------------------------------------------
# Columns
# ------------------------------------------------------------------
REQUIRED_COLUMNS = [
    "batch_id",
    "patient_id",
    "first_name",
    "last_name",
    "gender",
    "date_of_birth",
    "age",
    "blood_group",
    "marital_status",
    "city",
    "country",
    "diagnosis_id",
    "diagnosis_code",
    "diagnosis_name",
    "diagnosis_date",
    "severity",
    "status",
    "disease_recovery_status",
    "vital_id",
    "recorded_at",
    "heart_rate",
    "systolic_bp",
    "diastolic_bp",
    "temperature",
    "respiratory_rate",
    "oxygen_saturation",
    "blood_glucose",
    "bmi",
]

REQUIRED_KEY_COLUMNS = [
    "batch_id",
    "patient_id",
    "diagnosis_id",
    "vital_id",
]

STRING_COLUMNS = [
    "batch_id",
    "patient_id",
    "first_name",
    "last_name",
    "gender",
    "blood_group",
    "marital_status",
    "city",
    "country",
    "diagnosis_id",
    "diagnosis_code",
    "diagnosis_name",
    "severity",
    "status",
    "disease_recovery_status",
    "vital_id",
]

INTEGER_LIKE_COLUMNS = [
    "age",
    "heart_rate",
    "systolic_bp",
    "diastolic_bp",
    "respiratory_rate",
    "oxygen_saturation",
    "blood_glucose",
]

FLOAT_LIKE_COLUMNS = [
    "temperature",
    "bmi",
]

DATE_COLUMNS = [
    "diagnosis_date",
    "recorded_at",
]

NUMERIC_COLUMNS = INTEGER_LIKE_COLUMNS + FLOAT_LIKE_COLUMNS

# ------------------------------------------------------------------
# Regexes
# ------------------------------------------------------------------
VALID_NAME_REGEX = r"^(Not declared|[A-Z][a-z]*(?: [A-Z][a-z]*)*)$"

BATCH_ID_REGEX = r"^BATCH-\d{6}$"
PATIENT_ID_REGEX = r"^PAT-\d{6}$"
DIAGNOSIS_ID_REGEX = r"^DIAG-\d{6}$"
VITAL_ID_REGEX = r"^VITAL-\d{6}$"

DATE_REGEX = r"^\d{4}-\d{2}-\d{2}$"
DATETIME_REGEX = r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}$"
DOB_REGEX = r"^(\d{4}-\d{2}-\d{2}|Not declared)$"

# ------------------------------------------------------------------
# Valid value sets
# ------------------------------------------------------------------
VALID_GENDERS = ["Male", "Female", "Other", "Not declared"]
VALID_BLOOD_GROUPS = ["A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-", "Not declared"]
VALID_MARITAL_STATUS = ["Single", "Married", "Divorced", "Widowed", "Not declared"]
VALID_CITIES = [
    "Karachi", "Lahore", "Islamabad", "Rawalpindi",
    "Faisalabad", "Multan", "Peshawar", "Quetta",
    "Sialkot", "Gujranwala", "Hyderabad", "Not declared",
]
VALID_COUNTRY = ["Pakistan"]
VALID_SEVERITY = ["Low", "Medium", "High", "Need Doctor Evaluation"]
VALID_STATUS = ["Active", "Inactive", "under treatment"]
VALID_STATUS_AFTER = ["Active", "Inactive"]
VALID_RECOVERY_STATUS = ["Recovered", "Not Recovered"]

VALID_DIAGNOSIS_MAP = {
    "E11": "Type 2 Diabetes",
    "I10": "Hypertension",
    "J45": "Asthma",
    "E78": "Hyperlipidemia",
    "K21": "GERD",
    "M54": "Back Pain",
    "N18": "Chronic Kidney Disease",
    "I25": "Coronary Artery Disease",
    "J44": "COPD",
    "M19": "Osteoarthritis",
    "E03": "Hypothyroidism",
    "D64": "Anemia",
}

VALID_DIAGNOSIS_CODES = list(VALID_DIAGNOSIS_MAP.keys()) + ["Need Doctor Evaluation"]
VALID_DIAGNOSIS_CODES_AFTER = list(VALID_DIAGNOSIS_MAP.keys())
VALID_DIAGNOSIS_NAMES = list(VALID_DIAGNOSIS_MAP.values())

# ------------------------------------------------------------------
# Numeric ranges
# ------------------------------------------------------------------
AGE_RANGE = (1, 100)
HEART_RATE_RANGE = (40, 140)
SYSTOLIC_BP_RANGE = (80, 220)
DIASTOLIC_BP_RANGE = (40, 130)
TEMPERATURE_RANGE = (34, 42)
RESPIRATORY_RATE_RANGE = (8, 40)
OXYGEN_SATURATION_RANGE = (70, 100)
BLOOD_GLUCOSE_RANGE = (40, 400)
BMI_RANGE = (10, 60)
