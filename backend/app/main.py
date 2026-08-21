from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import api_router

app = FastAPI(
    title="EchoLoop API",
    description="Backend API for EchoLoop - Voice-Agent Failure Analysis, Simulation Twin & Regression Harness",
    version="1.0.0",
)

# Enable CORS for frontend development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount all domain routers
app.include_router(api_router)


@app.get("/health")
def health_check():
    return {"status": "ok"}