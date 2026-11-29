from sqlalchemy import select
from sqlalchemy.orm import Session

from src.models.estoque_model import Estoque


class EstoqueRepository:
    def __init__(self, db: Session):
        self.db = db

    def listar(self) -> list[Estoque]:
        return list(self.db.scalars(select(Estoque).order_by(Estoque.id)))

    def buscar_por_item(self, item: str) -> Estoque | None:
        return self.db.scalar(select(Estoque).where(Estoque.item == item))
