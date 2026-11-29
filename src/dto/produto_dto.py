from pydantic import BaseModel

from decimal import Decimal

class ProdutoResponse(BaseModel):
    id: int
    nome: str
    preco: Decimal
    tempo_preparo_s: int
    disponivel: bool


