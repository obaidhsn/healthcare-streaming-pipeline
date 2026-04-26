from fastapi import FastAPI
from .database import engine
from .models import Base
from .routes import patients, vitals, diagnosis, analytics

app = FastAPI(title="Healthcare API")

# ✅ Create tables on startup
@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)

app.include_router(patients.router)
app.include_router(vitals.router)
app.include_router(diagnosis.router)
app.include_router(analytics.router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)