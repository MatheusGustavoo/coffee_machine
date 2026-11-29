import os
from collections.abc import Iterator
from datetime import datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

os.environ.setdefault("DB_USER", "teste")
os.environ.setdefault("DB_PASSWORD", "teste")
os.environ.setdefault("DB_HOST", "127.0.0.1")
os.environ.setdefault("DB_PORT", "5432")
os.environ.setdefault("DB_NAME", "teste")

from src.database.base import Base  # noqa: E402
from src.database.init_db import (  # noqa: E402
    popular_estoque,
    popular_maquina,
    popular_produtos,
)
from src.models.maquina_model import Maquina as MaquinaModel  # noqa: E402
from src.models.pedido_model import Pedido as PedidoModel  # noqa: E402
from src.models.pedido_model import StatusPedido  # noqa: E402
from src.services.estoque_service import Estoque  # noqa: E402
from src.services.credito_service import CreditoService  # noqa: E402
from src.services.maquina_service import Maquina  # noqa: E402


@pytest.fixture
def db() -> Iterator[Session]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    with sessionmaker(bind=engine)() as sessao:
        popular_produtos(sessao)
        popular_estoque(sessao)
        popular_maquina(sessao)
        sessao.commit()
        yield sessao
    engine.dispose()


@pytest.fixture
def registro(db: Session) -> MaquinaModel:
    return db.get(MaquinaModel, 1)


@pytest.fixture
def estoque(db: Session) -> Estoque:
    return Estoque(db)


@pytest.fixture
def maquina(db: Session) -> Maquina:
    return Maquina.atualizada(db)


@pytest.fixture
def concluir_preparo(db: Session):
    def _concluir() -> None:
        pedido = db.scalars(
            select(PedidoModel).where(PedidoModel.status == StatusPedido.EM_PREPARO)
        ).first()
        pedido.previsao_termino = datetime.now() - timedelta(seconds=1)
        db.commit()

    return _concluir


@pytest.fixture
def com_credito(db: Session):
    def _inserir(*valores: str) -> None:
        service = CreditoService(db)
        for valor in valores:
            service.inserir_credito(Decimal(valor))

    return _inserir
