from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.database.base import Base
from src.database.connection import SessionLocal, engine
from src.models.estoque_model import Estoque, TipoMedida
from src.models.maquina_model import EstadoMaquina, Maquina
from src.models.pedido_model import Pedido  
from src.models.produto_model import Produto

PRODUTOS = [
    dict(nome="Café expresso", preco=Decimal("4.00"), tempo_preparo_s=5,
         agua_ml=40, cafe_g=8, leite_ml=0, chocolate_g=0),
    dict(nome="Café longo", preco=Decimal("4.50"), tempo_preparo_s=8,
         agua_ml=120, cafe_g=8, leite_ml=0, chocolate_g=0),
    dict(nome="Café com leite", preco=Decimal("6.00"), tempo_preparo_s=10,
         agua_ml=40, cafe_g=8, leite_ml=150, chocolate_g=0),
    dict(nome="Cappuccino", preco=Decimal("6.50"), tempo_preparo_s=12,
         agua_ml=40, cafe_g=8, leite_ml=100, chocolate_g=5),
    dict(nome="Chocolate quente", preco=Decimal("7.00"), tempo_preparo_s=12,
         agua_ml=50, cafe_g=0, leite_ml=120, chocolate_g=30),
]

ESTOQUE = [
    ("agua", TipoMedida.ML, 2000, 400),
    ("cafe", TipoMedida.G, 500, 100),
    ("leite", TipoMedida.ML, 1000, 200),
    ("chocolate", TipoMedida.G, 400, 80),
    ("acucar", TipoMedida.G, 300, 60),
    ("copos", TipoMedida.UNIDADE, 50, 10),
]


def criar_tabelas() -> None:
    Base.metadata.create_all(engine)


def popular_produtos(db: Session) -> None:
    if db.scalar(select(Produto.id).limit(1)) is None:
        db.add_all(Produto(**dados) for dados in PRODUTOS)


def popular_estoque(db: Session) -> None:
    if db.scalar(select(Estoque.id).limit(1)) is None:
        db.add_all(
            Estoque(item=item, unidade=unidade, atual=cap, capacidade=cap, limite_alerta=alerta)
            for item, unidade, cap, alerta in ESTOQUE
        )


def popular_maquina(db: Session) -> None:
    if db.get(Maquina, 1) is None:
        db.add(
            Maquina(
                id=1,
                estado=EstadoMaquina.PRONTA,
                credito=Decimal("0.00"),
                preparos_desde_limpeza=0,
            )
        )


def init_db() -> None:
    criar_tabelas()
    with SessionLocal() as db:
        popular_produtos(db)
        popular_estoque(db)
        popular_maquina(db)
        db.commit()


if __name__ == "__main__":
    init_db()
    print("Banco inicializado.")
