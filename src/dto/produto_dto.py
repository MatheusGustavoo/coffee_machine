from pydantic import BaseModel
from src.dto.tipos import Dinheiro


class ProdutoResponse(BaseModel):
    id: int
    nome: str
    preco: Dinheiro
    tempo_preparo_s: int
    disponivel: bool


