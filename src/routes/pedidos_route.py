from typing import Annotated

from fastapi import APIRouter, Depends, Path
from sqlalchemy.orm import Session

from src.dto.tipos import MAXIMO_ID_BANCO, MINIMO_ID_BANCO
from src.dto.pedido_dto import PedidoResponse, PedidoRequest, PedidoStatusResponse
from src.services.pedido_service import PedidoService
from src.database.connection import get_db
from src.routes.respostas_erro import erros

pedidos_router = APIRouter(prefix="/pedidos", tags=["pedidos"])

@pedidos_router.post(
    "", status_code=201, response_model=PedidoResponse,
    responses=erros(400, 402, 404, 409, 503),
)
def criar_pedido(request: PedidoRequest, db: Session = Depends(get_db)):
    return PedidoService(db).criar_pedido(request)

@pedidos_router.get("/{id}", response_model=PedidoStatusResponse, responses=erros(400, 404))
def consultar_pedido(
    id: Annotated[int, Path(ge=MINIMO_ID_BANCO, le=MAXIMO_ID_BANCO)],
    db: Session = Depends(get_db),
):
    return PedidoService(db).consultar_pedido(id)

@pedidos_router.post(
    "/{id}/cancelar", response_model=PedidoStatusResponse, responses=erros(400, 404, 409)
)
def cancelar_pedido(
    id: Annotated[int, Path(ge=MINIMO_ID_BANCO, le=MAXIMO_ID_BANCO)],
    db: Session = Depends(get_db),
):
    return PedidoService(db).cancelar_pedido(id)


