
from pydantic import BaseModel
from src.dto.tipos import Dinheiro


class RelatorioBebida(BaseModel):
    produto: str
    quantidade: int
    faturamento: Dinheiro


class RelatorioResponse(BaseModel):
    quantidade_total: int
    faturamento_total: Dinheiro
    por_bebida: list[RelatorioBebida]