from fastapi import FastAPI
from app.api.routes import router
from app.core.config import settings
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title=settings.app_name, version="0.1.0")
app.add_middleware(CORSMiddleware,
                allow_origins=[
                    "http://localhost:5173",
                    "http://127.0.0.1:5173",
                ],
                allow_credentials=True,
                allow_methods=["*"],
                allow_headers=["*"],
                )

app.include_router(router)

@app.get("/health", tags=["system"])
def health_check():
    return {"status": "ok", "service": "grandmaster-ai"}
