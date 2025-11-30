from contextlib import asynccontextmanager
from fastapi import FastAPI
from .routes import router
from ..core.config import settings
from ..inference.client import InferenceClient

# OPTIMIZATION: Lifecycle Manager
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Logic (if any needed, e.g., Pre-loading models)
    print("🚀 System Starting Up...")
    yield
    # Shutdown: Close connections
    print("🛑 System Shutting Down... Closing connections.")
    await InferenceClient.close()

app = FastAPI(title=settings.PROJECT_NAME, version=settings.VERSION, lifespan=lifespan )

app.include_router(router, prefix="/api/v1")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)