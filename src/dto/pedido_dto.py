
from pydantic import BaseModel, Field
from datetime import datetime
from src.dto.tipos import Dinheiro, MAXIMO_ID_BANCO, MINIMO_ID_BANCO


class PedidoRequest(BaseModel):
    produto_id: int = Field(ge=MINIMO_ID_BANCO, le=MAXIMO_ID_BANCO)
    acucar: int = Field(ge=0, le=3)


class PedidoResponse(BaseModel):
    id: int
    produto: str
    acucar: int
    status: str
    preco: Dinheiro
    credito_restante: Dinheiro
    previsao_termino: datetime

class PedidoStatusResponse(BaseModel):
    id: int
    produto: str
    status: str