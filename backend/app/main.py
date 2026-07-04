from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.endpoints import auth
from app.api.endpoints import experiments
from app.api.endpoints import loops
from app.api.endpoints import ws

app = FastAPI(title="Autonomous Molecular Discovery Platform", version="0.1")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://web:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, tags=["auth"])
app.include_router(experiments.router, prefix="/experiments", tags=["experiments"])
app.include_router(loops.router, prefix="/loops", tags=["loops"])
app.include_router(ws.router, tags=["websockets"])

@app.get("/health")
def health_check():
    return {"status": "ok"}
