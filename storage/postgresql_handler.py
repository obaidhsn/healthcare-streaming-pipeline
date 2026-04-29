import logging
from typing import Optional

import pandas as pd
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine


class PostgreSQLHandler:
    def __init__(self, db_url: str):
        self.engine: Engine = self._create_engine(db_url)

    # ----------------------------
    # Setup
    # ----------------------------
    def _create_engine(self, db_url: str) -> Engine:
        try:
            engine = create_engine(db_url, pool_pre_ping=True)
            logging.info("PostgreSQL engine created successfully")
            return engine
        except Exception as exc:
            logging.exception("Failed to create PostgreSQL engine: %s", exc)
            raise

    # ----------------------------
    # Public API
    # ----------------------------
    def insert_dataframe(
        self,
        df: pd.DataFrame,
        table_name: str,
        chunksize: int = 1000,
        if_exists: str = "append",
    ) -> int:
        if df is None or df.empty:
            logging.warning("No data to insert into %s", table_name)
            return 0

        try:
            df.to_sql(
                name=table_name,
                con=self.engine,
                if_exists=if_exists,
                index=False,
                chunksize=chunksize,
                method="multi",
            )

            row_count = len(df)
            logging.info("Inserted %s rows into %s", row_count, table_name)
            return row_count

        except Exception as exc:
            logging.exception(
                "Error inserting data into %s: %s", table_name, exc
            )
            raise RuntimeError(f"Insert failed for {table_name}") from exc

    # ----------------------------
    # Utility
    # ----------------------------
    def test_connection(self) -> bool:
        try:
            with self.engine.connect() as conn:
                conn.execute("SELECT 1")
            logging.info("Database connection successful")
            return True
        except Exception as exc:
            logging.exception("Database connection failed: %s", exc)
            return False