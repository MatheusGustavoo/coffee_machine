from pydantic import BaseModel, Field

from datetime import datetime
from decimal import Decimal


class PedidoRequest(BaseModel):
    produto_id: int
    acucar: int = Field(ge=0, le=3)


class PedidoResponse(BaseModel):
    id: int
    produto: str
    acucar: int
    status: str
    preco: Decimal
    credito_restante: Decimal
    previsao_termino: datetime

class PedidoStatusResponse(BaseModel):
    id: int
    produto: str
    status: str