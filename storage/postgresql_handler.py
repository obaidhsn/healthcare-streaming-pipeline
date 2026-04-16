from sqlalchemy import create_engine

class PostgreSQLHandler:
    def __init__(self, db_url):
        self.engine = create_engine(db_url)

    def insert_dataframe(self, df, table_name):
        try:
            df.to_sql(table_name, self.engine, if_exists='append', index=False)
            print(f"Data inserted into {table_name} successfully.")
        except Exception as e:
            print(f"Error inserting data into {table_name}: {e}")