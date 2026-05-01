import psycopg2
from config import Config

conn = psycopg2.connect(**Config.POSTGRES_CONFIG)
print("Connected successfully!")
conn.close()