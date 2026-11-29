import pytest
from sqlalchemy import select

from src.excessoes.excessoes import (
    ItemEstoqueNaoEncontradoError,
    MaquinaIndisponivelError,
    ProdutoIndisponivelError,
    ReabastecimentoExcedeCapacidadeError,
)
from src.models.estoque_model import Estoque as EstoqueModel
from src.models.produto_model import Produto
from src.services.estoque_service import Estoque, EstoqueService
from src.services.maquina_service import Maquina


def produto(db, nome: str) -> Produto:
    return db.scalars(select(Produto).where(Produto.nome == nome)).one()


def test_estoque_inicia_com_capacidade_total(estoque) -> None:
    produtos = estoque.listar_produtos()

    assert produtos
    assert all(r.atual == r.capacidade for r in produtos.values())


def test_listar_produtos_nao_expoe_o_dicionario_interno(estoque) -> None:
    produtos = estoque.listar_produtos()
    produtos.clear()

    assert estoque.listar_produtos()


def test_verificar_disponibilidade_e_consumir_ingredientes(db, estoque) -> None:
    cappuccino = produto(db, "Cappuccino")

    assert estoque.verificar_disponibilidade_bebida(cappuccino, 1, 2)

    estoque.decrementar_quantidade(cappuccino, 1, 2)
    produtos = estoque.listar_produtos()

    assert produtos["agua"].atual == 1960
    assert produtos["cafe"].atual == 492
    assert produtos["leite"].atual == 900
    assert produtos["chocolate"].atual == 395
    assert produtos["acucar"].atual == 290
    assert produtos["copos"].atual == 49


def test_indisponibilidade_quando_quantidade_excede_estoque(db, estoque) -> None:
    assert not estoque.verificar_disponibilidade_bebida(
        produto(db, "Café expresso"), 51
    )


def test_decremento_insuficiente_informa_produto(db, estoque) -> None:
    estoque.listar_produtos()["agua"].atual = 10

    with pytest.raises(ProdutoIndisponivelError, match="produto agua"):
        estoque.decrementar_quantidade(produto(db, "Café expresso"), 1)


def test_consumo_e_persistido_no_banco(db, estoque) -> None:
    estoque.decrementar_quantidade(produto(db, "Café expresso"), 1)
    db.commit()

    assert Estoque(db).listar_produtos()["agua"].atual == 1960


def test_reabastecer_produto_repoe_quantidade(estoque) -> None:
    cafe = estoque.listar_produtos()["cafe"]
    cafe.atual = 300

    estoque.reabastecer_produto("cafe", 200)

    assert cafe.atual == 500


def test_reabastecer_produto_nao_passa_da_capacidade(estoque) -> None:
    with pytest.raises(ReabastecimentoExcedeCapacidadeError):
        estoque.reabastecer_produto("cafe", 1)


def test_reabastecer_item_inexistente(estoque) -> None:
    with pytest.raises(ItemEstoqueNaoEncontradoError):
        estoque.reabastecer_produto("gelo", 1)


def test_service_listar_estoque_com_alerta_de_nivel_baixo(db) -> None:
    for item, atual in (("agua", 399), ("cafe", 100)):
        reservatorio = db.scalars(select(EstoqueModel).where(EstoqueModel.item == item)).one()
        reservatorio.atual = atual
    db.commit()

    niveis = {r.item: r.nivel_baixo for r in EstoqueService(db).listar_estoque().reservatorios}

    assert len(niveis) == 6
    assert niveis["agua"] is True
    assert niveis["cafe"] is False


def test_service_reabastecer_exige_manutencao(db) -> None:
    with pytest.raises(MaquinaIndisponivelError):
        EstoqueService(db).reabastecer_estoque("agua", 10)


def test_service_reabastecer_repoe_o_item_e_respeita_a_capacidade(db) -> None:
    cafe = db.scalars(select(EstoqueModel).where(EstoqueModel.item == "cafe")).one()
    cafe.atual = 400
    db.commit()
    Maquina.atualizada(db).alterar_manutencao(True)
    service = EstoqueService(db)

    assert service.reabastecer_estoque("cafe", 100).atual == 500

    with pytest.raises(ReabastecimentoExcedeCapacidadeError):
        service.reabastecer_estoque("cafe", 1)
    with pytest.raises(ItemEstoqueNaoEncontradoError):
        service.reabastecer_estoque("gelo", 1)
