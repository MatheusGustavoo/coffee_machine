from sqlalchemy import select
from sqlalchemy.orm import Session

from src.models.produto_model import Produto


class ProdutoRepository:
    def __init__(self, db: Session):
        self.db = db

    def listar(self) -> list[Produto]:
        return list(self.db.scalars(select(Produto).order_by(Produto.id)))

    def buscar_por_id(self, produto_id: int) -> Produto | None:
        return self.db.get(Produto, produto_id)
