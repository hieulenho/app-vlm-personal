from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .core.config import settings
from .api import routes, review_routes
from .middleware import ApiKeyMiddleware, CorrelationMiddleware

# Create FastAPI app
app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="Military Aircraft & Warship Detection API using YOLOv8m (Optimized for Demo)",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Correlation and optional fail-closed API key middleware.
app.add_middleware(CorrelationMiddleware)
app.add_middleware(ApiKeyMiddleware)

# Configure CORS. Wildcard origins never use credentials.
_origins = settings.BACKEND_CORS_ORIGINS
app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_credentials="*" not in _origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(routes.router, prefix=settings.API_V1_STR, tags=["Inference"])
app.include_router(review_routes.router, prefix=settings.API_V1_STR)


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Military Aircraft & Warship Detection API (YOLOv8x)",
        "version": settings.VERSION,
        "docs": "/docs",
        "health": f"{settings.API_V1_STR}/health"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=True
    )
