from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.models.pedido_model import Pedido, StatusPedido


class PedidoRepository:
    def __init__(self, db: Session):
        self.db = db

    def criar(self, pedido: Pedido) -> Pedido:
        self.db.add(pedido)
        self.db.flush()
        return pedido

    def buscar_por_id(self, pedido_id: int) -> Pedido | None:
        return self.db.get(Pedido, pedido_id)

    def buscar_em_preparo(self) -> Pedido | None:
        stmt = select(Pedido).where(Pedido.status == StatusPedido.EM_PREPARO)
        return self.db.scalars(stmt).first()

    def listar_por_periodo(self, inicio: datetime, fim: datetime) -> list[Pedido]:
        stmt = select(Pedido).where(Pedido.criado_em >= inicio, Pedido.criado_em <= fim)
        return list(self.db.scalars(stmt))
