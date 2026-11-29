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

for router in (
    produtos_router,
    status_router,
    credito_router,
    troco_router,
    pedidos_router,
    operador_router,
):
    app.include_router(router)
