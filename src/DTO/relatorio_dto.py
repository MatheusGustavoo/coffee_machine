from decimal import Decimal

from pydantic import BaseModel


class RelatorioBebida(BaseModel):
    produto: str
    quantidade: int
    faturamento: Decimal


class RelatorioResponse(BaseModel):
    quantidade_total: int
    faturamento_total: Decimal
    por_bebida: list[RelatorioBebida]