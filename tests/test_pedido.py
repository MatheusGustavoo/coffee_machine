from datetime import timedelta
from decimal import Decimal

import pytest
from sqlalchemy import select

from src.dto.pedido_dto import PedidoRequest
from src.excessoes.excessoes import (
    CreditoInsuficienteError,
    MaquinaIndisponivelError,
    MaquinaOcupadaError,
    PedidoNaoCancelavelError,
    PedidoNaoEncontradoError,
    ProdutoIndisponivelError,
    ProdutoNaoEncontradoError,
)
from src.models.estoque_model import Estoque as EstoqueModel
from src.models.maquina_model import EstadoMaquina
from src.models.pedido_model import Pedido as PedidoModel
from src.repository.produto_repository import ProdutoRepository
from src.services.maquina_service import Maquina
from src.services.pedido_service import Pedido, PedidoService
from src.services.produto_service import ProdutoService


@pytest.mark.integration
def test_pedido_consome_estoque_e_calcula_preco(db, estoque) -> None:
    pedido = Pedido(estoque, ProdutoRepository(db))
    pedido_request = PedidoRequest(produto_id=4, acucar=2)

    pedido.incluir_item(pedido_request)

    assert pedido.get_valor_total() == Decimal("6.50")
    produtos = estoque.listar_produtos()
    assert produtos["agua"].atual == 1960
    assert produtos["cafe"].atual == 492
    assert produtos["leite"].atual == 900
    assert produtos["chocolate"].atual == 395
    assert produtos["acucar"].atual == 290
    assert produtos["copos"].atual == 49


def test_pedido_invalido_levanta_erro_sem_consumir_estoque(db, estoque) -> None:
    pedido = Pedido(estoque, ProdutoRepository(db))
    pedido_request = PedidoRequest(produto_id=99, acucar=0)

    with pytest.raises(ProdutoNaoEncontradoError):
        pedido.incluir_item(pedido_request)

    assert pedido.get_valor_total() == Decimal("0.00")
    assert estoque.listar_produtos()["agua"].atual == 2000


def test_pedido_nasce_em_preparo(db, estoque) -> None:
    pedido = Pedido(estoque, ProdutoRepository(db))

    pedido.incluir_item(PedidoRequest(produto_id=1, acucar=0))

    assert pedido.get_itens_pedido()[0].nome == "Café expresso"


CAFE_EXPRESSO = 1
CAPPUCCINO = 4
CHOCOLATE_QUENTE = 5


def saldo(db) -> dict[str, int]:
    return {e.item: e.atual for e in db.scalars(select(EstoqueModel))}


def test_service_criar_pedido_do_fluxo_do_enunciado(db, registro, com_credito) -> None:
    com_credito("10.00")

    resposta = PedidoService(db).criar_pedido(PedidoRequest(produto_id=CAPPUCCINO, acucar=2))

    assert resposta.id == 1
    assert resposta.produto == "Cappuccino"
    assert resposta.acucar == 2
    assert resposta.status == "EM_PREPARO"
    assert resposta.preco == Decimal("6.50")
    assert resposta.credito_restante == Decimal("3.50")
    assert registro.estado == EstadoMaquina.PREPARANDO
    assert saldo(db) == {
        "agua": 1960,
        "cafe": 492,
        "leite": 900,
        "chocolate": 395,
        "acucar": 290,
        "copos": 49,
    }


def test_novo_pedido_durante_preparo_e_recusado(db, com_credito) -> None:
    com_credito("20.00")
    PedidoService(db).criar_pedido(PedidoRequest(produto_id=CAPPUCCINO, acucar=0))

    with pytest.raises(MaquinaOcupadaError):
        PedidoService(db).criar_pedido(PedidoRequest(produto_id=CAFE_EXPRESSO, acucar=0))


def test_pedido_conclui_apos_o_tempo_de_preparo(db, registro, com_credito, concluir_preparo) -> None:
    com_credito("10.00")
    pedido = PedidoService(db).criar_pedido(PedidoRequest(produto_id=CAPPUCCINO, acucar=0))

    assert PedidoService(db).consultar_pedido(pedido.id).status == "EM_PREPARO"

    concluir_preparo()

    assert PedidoService(db).consultar_pedido(pedido.id).status == "CONCLUIDO"
    assert registro.estado == EstadoMaquina.PRONTA


def test_credito_que_sobra_fica_para_novo_pedido(db, com_credito, concluir_preparo) -> None:
    com_credito("10.00")
    PedidoService(db).criar_pedido(PedidoRequest(produto_id=CAFE_EXPRESSO, acucar=0))
    concluir_preparo()

    resposta = PedidoService(db).criar_pedido(PedidoRequest(produto_id=CAFE_EXPRESSO, acucar=0))

    assert resposta.credito_restante == Decimal("2.00")


def test_credito_insuficiente_nao_altera_estado_nem_estoque(db, registro, com_credito) -> None:
    com_credito("5.00")

    with pytest.raises(CreditoInsuficienteError, match=r"R\$ 5,00 não cobre o preço de R\$ 7,00"):
        PedidoService(db).criar_pedido(PedidoRequest(produto_id=CHOCOLATE_QUENTE, acucar=0))

    assert registro.credito == Decimal("5.00")
    assert registro.estado == EstadoMaquina.PRONTA
    assert saldo(db)["agua"] == 2000


def test_service_produto_inexistente(db) -> None:
    with pytest.raises(ProdutoNaoEncontradoError):
        PedidoService(db).criar_pedido(PedidoRequest(produto_id=99, acucar=0))


def test_estoque_insuficiente_nao_debita_credito(db, registro, com_credito) -> None:
    com_credito("10.00")
    copo = db.scalars(select(EstoqueModel).where(EstoqueModel.item == "copos")).one()
    copo.atual = 0
    db.commit()

    with pytest.raises(ProdutoIndisponivelError, match="copos"):
        PedidoService(db).criar_pedido(PedidoRequest(produto_id=CAFE_EXPRESSO, acucar=0))

    assert registro.credito == Decimal("10.00")
    assert registro.estado == EstadoMaquina.PRONTA
    assert saldo(db)["agua"] == 2000


def test_acucar_consome_cinco_gramas_por_porcao(db, com_credito) -> None:
    com_credito("10.00")

    PedidoService(db).criar_pedido(PedidoRequest(produto_id=CAFE_EXPRESSO, acucar=3))

    assert saldo(db)["acucar"] == 285


@pytest.mark.parametrize(
    "estado", [EstadoMaquina.MANUTENCAO, EstadoMaquina.AGUARDANDO_LIMPEZA]
)
def test_pedido_bloqueado_em_manutencao_ou_aguardando_limpeza(
    db, registro, com_credito, estado
) -> None:
    com_credito("10.00")
    registro.estado = estado
    db.commit()

    with pytest.raises(MaquinaIndisponivelError):
        PedidoService(db).criar_pedido(PedidoRequest(produto_id=CAFE_EXPRESSO, acucar=0))


def test_cancelar_devolve_credito_sem_repor_estoque(db, registro, com_credito) -> None:
    com_credito("10.00")
    pedido = PedidoService(db).criar_pedido(PedidoRequest(produto_id=CAPPUCCINO, acucar=0))

    resposta = PedidoService(db).cancelar_pedido(pedido.id)

    assert resposta.status == "CANCELADO"
    assert registro.credito == Decimal("10.00")
    assert registro.estado == EstadoMaquina.PRONTA
    assert saldo(db)["agua"] == 1960


def test_cancelar_pedido_concluido_e_recusado(db, com_credito, concluir_preparo) -> None:
    com_credito("10.00")
    pedido = PedidoService(db).criar_pedido(PedidoRequest(produto_id=CAFE_EXPRESSO, acucar=0))
    concluir_preparo()

    with pytest.raises(PedidoNaoCancelavelError):
        PedidoService(db).cancelar_pedido(pedido.id)


def test_pedido_inexistente(db) -> None:
    service = PedidoService(db)

    with pytest.raises(PedidoNaoEncontradoError):
        service.consultar_pedido(99)
    with pytest.raises(PedidoNaoEncontradoError):
        service.cancelar_pedido(99)


RECEITAS = [
    (1, 40, 8, 0, 0),
    (2, 120, 8, 0, 0),
    (3, 40, 8, 150, 0),
    (4, 40, 8, 100, 5),
    (5, 50, 0, 120, 30),
]


@pytest.mark.parametrize(("produto_id", "agua", "cafe", "leite", "chocolate"), RECEITAS)
def test_cada_bebida_consome_a_receita_do_enunciado(
    db, com_credito, produto_id, agua, cafe, leite, chocolate
) -> None:
    com_credito("10.00")

    PedidoService(db).criar_pedido(PedidoRequest(produto_id=produto_id, acucar=1))

    assert saldo(db) == {
        "agua": 2000 - agua,
        "cafe": 500 - cafe,
        "leite": 1000 - leite,
        "chocolate": 400 - chocolate,
        "acucar": 295,
        "copos": 49,
    }


@pytest.mark.parametrize(
    ("produto_id", "tempo"), [(1, 5), (2, 8), (3, 10), (4, 12), (5, 12)]
)
def test_previsao_de_termino_usa_o_tempo_de_preparo_da_bebida(
    db, com_credito, produto_id, tempo
) -> None:
    com_credito("10.00")

    resposta = PedidoService(db).criar_pedido(PedidoRequest(produto_id=produto_id, acucar=0))

    registro = db.get(PedidoModel, resposta.id)
    assert registro.previsao_termino - registro.criado_em == timedelta(seconds=tempo)


def test_credito_exatamente_igual_ao_preco_e_aceito(db, registro, com_credito) -> None:
    com_credito("2.00", "2.00")

    resposta = PedidoService(db).criar_pedido(PedidoRequest(produto_id=CAFE_EXPRESSO, acucar=0))

    assert resposta.credito_restante == Decimal("0.00")
    assert registro.credito == Decimal("0.00")


def test_credito_um_degrau_abaixo_do_preco_e_recusado(db, registro, com_credito) -> None:
    com_credito("2.00", "1.00", "0.50")

    with pytest.raises(CreditoInsuficienteError):
        PedidoService(db).criar_pedido(PedidoRequest(produto_id=CAFE_EXPRESSO, acucar=0))

    assert registro.credito == Decimal("3.50")


def test_estoque_exatamente_suficiente_e_aceito(db, com_credito) -> None:
    com_credito("5.00")
    agua = db.scalars(select(EstoqueModel).where(EstoqueModel.item == "agua")).one()
    agua.atual = 40
    db.commit()

    PedidoService(db).criar_pedido(PedidoRequest(produto_id=CAFE_EXPRESSO, acucar=0))

    assert saldo(db)["agua"] == 0


def test_estoque_um_abaixo_do_necessario_e_recusado(db, registro, com_credito) -> None:
    com_credito("5.00")
    agua = db.scalars(select(EstoqueModel).where(EstoqueModel.item == "agua")).one()
    agua.atual = 39
    db.commit()

    with pytest.raises(ProdutoIndisponivelError, match="agua"):
        PedidoService(db).criar_pedido(PedidoRequest(produto_id=CAFE_EXPRESSO, acucar=0))

    assert registro.credito == Decimal("5.00")
    assert saldo(db)["agua"] == 39


def test_acucar_nos_limites_do_enunciado(db, com_credito, concluir_preparo) -> None:
    com_credito("20.00")

    PedidoService(db).criar_pedido(PedidoRequest(produto_id=CAFE_EXPRESSO, acucar=0))
    assert saldo(db)["acucar"] == 300
    concluir_preparo()

    PedidoService(db).criar_pedido(PedidoRequest(produto_id=CAFE_EXPRESSO, acucar=3))
    assert saldo(db)["acucar"] == 285


def test_preco_alterado_vale_para_o_proximo_pedido(db, com_credito) -> None:
    com_credito("10.00")
    Maquina.atualizada(db).alterar_manutencao(True)
    ProdutoService(db).atualizar_preco_por_id(CAFE_EXPRESSO, Decimal("5.25"))
    Maquina.atualizada(db).alterar_manutencao(False)

    resposta = PedidoService(db).criar_pedido(PedidoRequest(produto_id=CAFE_EXPRESSO, acucar=0))

    assert resposta.preco == Decimal("5.25")
    assert resposta.credito_restante == Decimal("4.75")


def test_cancelar_duas_vezes_e_recusado(db, com_credito) -> None:
    com_credito("10.00")
    pedido = PedidoService(db).criar_pedido(PedidoRequest(produto_id=CAFE_EXPRESSO, acucar=0))
    PedidoService(db).cancelar_pedido(pedido.id)

    with pytest.raises(PedidoNaoCancelavelError):
        PedidoService(db).cancelar_pedido(pedido.id)
