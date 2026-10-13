from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import listings

app = FastAPI(title="ENSF 607/608 API")

# Allow the Vite dev server to call the API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/health")
def health():
    return {"status": "ok"}

app.include_router(listings.router)
