from sqlalchemy import create_engine, text
import pandas as pd
import uuid

DEMOGRAPHICS_COLS = [
    "batch_id", "patient_id", "first_name", "last_name", "gender",
    "marital_status", "date_of_birth", "age", "blood_group", "city", "country"
]
DIAGNOSIS_COLS = [
    "patient_id", "diagnosis_id", "diagnosis_code", "diagnosis_name",
    "diagnosis_date", "severity", "status", "disease_recovery_status"
]
VITALS_COLS = [
    "patient_id", "vital_id", "recorded_at", "heart_rate",
    "systolic_bp", "diastolic_bp", "temperature", "respiratory_rate",
    "oxygen_saturation", "blood_glucose", "bmi"
]


class PostgreSQLHandler:
    def __init__(self, db_url: str):
        self.engine = create_engine(db_url)

    # ------------------------------------------------------------------ #
    #  Internal helpers                                                    #
    # ------------------------------------------------------------------ #

    def _get_existing_ids(self, table_name: str, id_column: str) -> set:
        """Fetch all existing primary-key values from a table in the DB."""
        try:
            with self.engine.connect() as conn:
                result = conn.execute(
                    text(f"SELECT DISTINCT {id_column} FROM {table_name}")
                )
                return {str(row[0]) for row in result}
        except Exception:
            # Table may not exist yet on first run — treat as empty
            return set()

    def _insert_dataframe(self, df: pd.DataFrame, table_name: str) -> int:
        """Append df rows to table. Returns number of rows inserted."""
        if df.empty:
            return 0
        try:
            df.to_sql(table_name, self.engine, if_exists="append", index=False)
            return len(df)
        except Exception as e:
            print(f"[PostgreSQLHandler] Error inserting into '{table_name}': {e}")
            return 0

    def _assign_missing_ids(self, df: pd.DataFrame, id_column: str) -> pd.DataFrame:
        """Generate UUIDs for any rows where id_column is null or empty."""
        if id_column not in df.columns:
            return df
        missing = df[id_column].isna() | df[id_column].astype(str).str.strip().eq("")
        if missing.any():
            df.loc[missing, id_column] = [
                str(uuid.uuid4()) for _ in range(missing.sum())
            ]
        return df

    def _quarantine_duplicates(
        self,
        df: pd.DataFrame,
        id_column: str,
        table_name: str,
        quarantine_reason_db: str,
        quarantine_reason_batch: str,
    ) -> tuple[pd.DataFrame, pd.DataFrame]:
        """
        Two-stage duplicate removal for a single domain table.

        Stage 1 — DB check:
            Rows whose id_column value already exists in the database
            are quarantined with quarantine_reason_db.

        Stage 2 — Batch check:
            Among the survivors, rows that are duplicated within this
            batch (keep first) are quarantined with quarantine_reason_batch.

        Returns (clean_df, quarantine_df).
        """
        if df.empty or id_column not in df.columns:
            return df, pd.DataFrame(columns=df.columns)

        quarantine_parts: list[pd.DataFrame] = []

        # ---- Stage 1: against the database ----
        existing_ids = self._get_existing_ids(table_name, id_column)
        if existing_ids:
            db_dup_mask = df[id_column].astype(str).isin(existing_ids)
            if db_dup_mask.any():
                db_dups = df[db_dup_mask].copy()
                db_dups["quarantine_reason"] = quarantine_reason_db
                quarantine_parts.append(db_dups)
                df = df[~db_dup_mask].copy()
                print(
                    f"[PostgreSQLHandler] '{table_name}': "
                    f"{len(db_dups)} rows quarantined (already in DB on '{id_column}')"
                )

        # ---- Stage 2: within the batch ----
        if not df.empty:
            batch_dup_mask = df.duplicated(subset=[id_column], keep="first")
            if batch_dup_mask.any():
                batch_dups = df[batch_dup_mask].copy()
                batch_dups["quarantine_reason"] = quarantine_reason_batch
                quarantine_parts.append(batch_dups)
                df = df[~batch_dup_mask].copy()
                print(
                    f"[PostgreSQLHandler] '{table_name}': "
                    f"{len(batch_dups)} rows quarantined (duplicate within batch on '{id_column}')"
                )

        quarantine_df = (
            pd.concat(quarantine_parts, ignore_index=True)
            if quarantine_parts
            else pd.DataFrame(columns=df.columns)
        )

        return df, quarantine_df

    def _split_into_tables(
        self, df: pd.DataFrame
    ) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
        """Project the flat DataFrame into the three domain DataFrames."""
        if df.empty:
            return pd.DataFrame(), pd.DataFrame(), pd.DataFrame()

        demo_df   = df[[c for c in DEMOGRAPHICS_COLS if c in df.columns]].copy()
        diag_df   = df[[c for c in DIAGNOSIS_COLS    if c in df.columns]].copy()
        vitals_df = df[[c for c in VITALS_COLS       if c in df.columns]].copy()

        return demo_df, diag_df, vitals_df

    # ------------------------------------------------------------------ #
    #  Public API                                                          #
    # ------------------------------------------------------------------ #

    def get_existing_patient_ids(self, table_name: str = "demographics") -> set:
        return self._get_existing_ids(table_name, "patient_id")

    def get_existing_batch_ids(self, table_name: str = "raw_healthcare_data") -> set:
        return self._get_existing_ids(table_name, "batch_id")

    def insert_raw(self, df: pd.DataFrame, table_name: str) -> int:
        return self._insert_dataframe(df, table_name)

    def insert_processed(
        self,
        df: pd.DataFrame,
        demo_table:   str,
        diag_table:   str,
        vitals_table: str,
    ) -> tuple[int, int, int, pd.DataFrame]:
        """
        Split df into three domain tables, assign missing IDs, remove intra-batch duplicates,
        and insert all data without quarantine.

        Returns (demo_rows, diag_rows, vitals_rows, empty_quarantine_df).
        """
        if df.empty:
            return 0, 0, 0, pd.DataFrame()

        # 1. Split into domain tables
        demo_df, diag_df, vitals_df = self._split_into_tables(df)

        # 2. Assign missing IDs before deduplication
        diag_df   = self._assign_missing_ids(diag_df,   "diagnosis_id")
        vitals_df = self._assign_missing_ids(vitals_df, "vital_id")

        # 3. Remove duplicates within batch only (keep last occurrence)
        if not demo_df.empty and "patient_id" in demo_df.columns:
            demo_df = demo_df.drop_duplicates(subset=["patient_id"], keep="last")

        if not diag_df.empty and "diagnosis_id" in diag_df.columns:
            diag_df = diag_df.drop_duplicates(subset=["diagnosis_id"], keep="last")

        if not vitals_df.empty and "vital_id" in vitals_df.columns:
            vitals_df = vitals_df.drop_duplicates(subset=["vital_id"], keep="last")

        # 4. Insert all data
        demo_rows   = self._insert_dataframe(demo_df,   demo_table)
        diag_rows   = self._insert_dataframe(diag_df,   diag_table)
        vitals_rows = self._insert_dataframe(vitals_df, vitals_table)

        print(
            f"[PostgreSQLHandler] Inserted: {demo_rows} demographics, "
            f"{diag_rows} diagnosis, {vitals_rows} vitals rows."
        )

        # Return empty quarantine (no quarantine in this flow)
        return demo_rows, diag_rows, vitals_rows, pd.DataFrame()