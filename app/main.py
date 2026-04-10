from fastapi import FastAPI
from app.modules.categoria.routers import router as categoria_router
from app.modules.cliente.routers import router as cliente_router
from app.modules.producto.routers import router as producto_router


def create_app() -> FastAPI:
    app = FastAPI(
        title="API Integradora - Unidad 1",
        description="Conceptos: Path, Query, Body, Pydantic, Errores.",
        version="1.0.0"
    )
    
    app.include_router(producto_router)
    app.include_router(categoria_router)
    app.include_router(cliente_router)
    
    return app

app = create_app()
