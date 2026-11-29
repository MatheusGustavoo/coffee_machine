from decimal import Decimal

import pytest
from sqlalchemy import select

from src.excessoes.excessoes import (
    MaquinaIndisponivelError,
    PrecoInvalidoError,
    ProdutoNaoEncontradoError,
)
from src.models.estoque_model import Estoque
from src.services.maquina_service import Maquina
from src.services.produto_service import ProdutoService


def definir_estoque(db, item: str, atual: int) -> None:
    reservatorio = db.scalars(select(Estoque).where(Estoque.item == item)).one()
    reservatorio.atual = atual
    db.commit()


def test_listar_cardapio_com_cinco_bebidas_disponiveis(db) -> None:
    cardapio = ProdutoService(db).listar_produtos()

    assert [p.nome for p in cardapio] == [
        "Café expresso",
        "Café longo",
        "Café com leite",
        "Cappuccino",
        "Chocolate quente",
    ]
    assert all(p.disponivel for p in cardapio)
    assert cardapio[3].preco == Decimal("6.50")
    assert cardapio[3].tempo_preparo_s == 12


def test_bebida_fica_indisponivel_sem_ingrediente(db) -> None:
    definir_estoque(db, "chocolate", 4)

    disponiveis = {p.nome: p.disponivel for p in ProdutoService(db).listar_produtos()}

    assert disponiveis["Cappuccino"] is False
    assert disponiveis["Chocolate quente"] is False
    assert disponiveis["Café expresso"] is True


def test_todas_ficam_indisponiveis_sem_copo(db) -> None:
    definir_estoque(db, "copos", 0)

    assert not any(p.disponivel for p in ProdutoService(db).listar_produtos())


def test_obter_produto(db) -> None:
    assert ProdutoService(db).obter(5).nome == "Chocolate quente"


def test_obter_produto_inexistente(db) -> None:
    with pytest.raises(ProdutoNaoEncontradoError):
        ProdutoService(db).obter(99)


def test_atualizar_preco_exige_manutencao(db) -> None:
    with pytest.raises(MaquinaIndisponivelError):
        ProdutoService(db).atualizar_preco_por_id(1, Decimal("5.00"))


def test_atualizar_preco_em_manutencao(db) -> None:
    Maquina.atualizada(db).alterar_manutencao(True)

    resposta = ProdutoService(db).atualizar_preco_por_id(1, Decimal("5.25"))

    assert resposta.preco == Decimal("5.25")
    assert resposta.nome == "Café expresso"
    assert ProdutoService(db).listar_produtos()[0].preco == Decimal("5.25")


def test_atualizar_preco_rejeita_valor_invalido_e_bebida_inexistente(db) -> None:
    Maquina.atualizada(db).alterar_manutencao(True)
    service = ProdutoService(db)

    with pytest.raises(PrecoInvalidoError):
        service.atualizar_preco_bebida("Café expresso", Decimal("0"))
    with pytest.raises(ProdutoNaoEncontradoError):
        service.atualizar_preco_bebida("Chá", Decimal("5.00"))
    with pytest.raises(ProdutoNaoEncontradoError):
        service.atualizar_preco_por_id(99, Decimal("5.00"))
