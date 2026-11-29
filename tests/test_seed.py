from decimal import Decimal

import pytest
from sqlalchemy import func, select

from src.database.init_db import popular_estoque, popular_maquina, popular_produtos
from src.models.estoque_model import Estoque
from src.models.maquina_model import EstadoMaquina, Maquina
from src.models.produto_model import Produto

CARDAPIO_DO_ENUNCIADO = [
    ("Café expresso", "4.00", 5, 40, 8, 0, 0),
    ("Café longo", "4.50", 8, 120, 8, 0, 0),
    ("Café com leite", "6.00", 10, 40, 8, 150, 0),
    ("Cappuccino", "6.50", 12, 40, 8, 100, 5),
    ("Chocolate quente", "7.00", 12, 50, 0, 120, 30),
]

ESTOQUE_DO_ENUNCIADO = {
    "agua": (2000, 400),
    "cafe": (500, 100),
    "leite": (1000, 200),
    "chocolate": (400, 80),
    "acucar": (300, 60),
    "copos": (50, 10),
}


def test_cardapio_inicial_segue_a_tabela_do_enunciado(db) -> None:
    produtos = db.scalars(select(Produto).order_by(Produto.id)).all()

    obtido = [
        (p.nome, str(p.preco), p.tempo_preparo_s, p.agua_ml, p.cafe_g, p.leite_ml, p.chocolate_g)
        for p in produtos
    ]
    assert obtido == [
        (nome, str(Decimal(preco)), tempo, agua, cafe, leite, chocolate)
        for nome, preco, tempo, agua, cafe, leite, chocolate in CARDAPIO_DO_ENUNCIADO
    ]


def test_estoque_inicial_cheio_com_os_limites_do_enunciado(db) -> None:
    reservatorios = {e.item: e for e in db.scalars(select(Estoque))}

    assert set(reservatorios) == set(ESTOQUE_DO_ENUNCIADO)
    for item, (capacidade, alerta) in ESTOQUE_DO_ENUNCIADO.items():
        assert reservatorios[item].capacidade == capacidade
        assert reservatorios[item].atual == capacidade
        assert reservatorios[item].limite_alerta == alerta


def test_maquina_inicial_pronta_sem_credito(db) -> None:
    maquina = db.get(Maquina, 1)

    assert maquina.estado == EstadoMaquina.PRONTA
    assert maquina.credito == Decimal("0.00")
    assert maquina.preparos_desde_limpeza == 0


def test_seed_e_idempotente(db) -> None:
    popular_produtos(db)
    popular_estoque(db)
    popular_maquina(db)
    db.commit()

    assert db.scalar(select(func.count()).select_from(Produto)) == 5
    assert db.scalar(select(func.count()).select_from(Estoque)) == 6
    assert db.scalar(select(func.count()).select_from(Maquina)) == 1
