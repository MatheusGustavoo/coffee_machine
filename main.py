import asyncio
import logging

from fastapi import FastAPI

from src.excessoes.handlers import registrar_handlers
from src.routes.credito_route import credito_router
from src.routes.operador_route import operador_router
from src.routes.pedidos_route import pedidos_router
from src.routes.produtos_route import produtos_router
from src.routes.status_route import status_router
from src.routes.troco_route import troco_router

logging.basicConfig(level=logging.INFO)

app = FastAPI(
    title="API da Máquina de Café",
    description="Cardápio, crédito, pedidos e operação (estoque, manutenção, preço e relatório).",
    version="1.0.0",
)
registrar_handlers(app)

_lock_requisicoes = asyncio.Lock()


@app.middleware("http")
async def serializar_requisicoes(request, call_next):
    async with _lock_requisicoes:
        return await call_next(request)


for router in (
    produtos_router,
    status_router,
    credito_router,
    troco_router,
    pedidos_router,
    operador_router,
):
    app.include_router(router)

_openapi_padrao = app.openapi


def openapi_sem_422_automatico() -> dict:
    """Remove o 422 que o FastAPI documenta para erros de validação.

    A API responde esses erros com 400 (ver excessoes/handlers.py).
    """
    esquema = _openapi_padrao()
    for operacoes in esquema["paths"].values():
        for operacao in operacoes.values():
            if operacao["responses"].get("422", {}).get("description") == "Validation Error":
                del operacao["responses"]["422"]
    for nome in ("HTTPValidationError", "ValidationError"):
        esquema["components"]["schemas"].pop(nome, None)
    return esquema


app.openapi = openapi_sem_422_automatico
