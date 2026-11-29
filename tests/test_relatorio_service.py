from datetime import date, datetime
from decimal import Decimal

import pytest
from sqlalchemy import select

from src.dto.pedido_dto import PedidoRequest
from src.excessoes.excessoes import PeriodoInvalidoError
from src.models.pedido_model import Pedido, StatusPedido
from src.services.credito_service import CreditoService
from src.services.pedido_service import PedidoService
from src.services.relatorio_service import RelatorioService


def vender(db, concluir_preparo, produto_id: int) -> None:
    CreditoService(db).inserir_credito(Decimal("10.00"))
    PedidoService(db).criar_pedido(PedidoRequest(produto_id=produto_id, acucar=0))
    concluir_preparo()
    CreditoService(db).devolver_credito()


def test_relatorio_vazio(db) -> None:
    hoje = date.today()

    relatorio = RelatorioService(db).gerar(hoje, hoje)

    assert relatorio.quantidade_total == 0
    assert relatorio.faturamento_total == Decimal("0.00")
    assert relatorio.por_bebida == []


def test_relatorio_soma_por_bebida_e_total(db, concluir_preparo) -> None:
    vender(db, concluir_preparo, 1)
    vender(db, concluir_preparo, 1)
    vender(db, concluir_preparo, 4)
    hoje = date.today()

    relatorio = RelatorioService(db).gerar(hoje, hoje)

    assert relatorio.quantidade_total == 3
    assert relatorio.faturamento_total == Decimal("14.50")
    por_bebida = {i.produto: i for i in relatorio.por_bebida}
    assert por_bebida["Café expresso"].quantidade == 2
    assert por_bebida["Café expresso"].faturamento == Decimal("8.00")
    assert por_bebida["Cappuccino"].faturamento == Decimal("6.50")


def test_relatorio_ignora_pedidos_cancelados(db, concluir_preparo) -> None:
    vender(db, concluir_preparo, 1)
    CreditoService(db).inserir_credito(Decimal("10.00"))
    pedido = PedidoService(db).criar_pedido(PedidoRequest(produto_id=4, acucar=0))
    PedidoService(db).cancelar_pedido(pedido.id)
    hoje = date.today()

    relatorio = RelatorioService(db).gerar(hoje, hoje)

    assert relatorio.quantidade_total == 1
    assert relatorio.faturamento_total == Decimal("4.00")


def test_relatorio_inclui_o_ultimo_dia_inteiro(db, concluir_preparo) -> None:
    vender(db, concluir_preparo, 1)
    pedido = db.scalars(select(Pedido)).one()
    pedido.criado_em = datetime(2026, 3, 10, 23, 59, 59)
    pedido.status = StatusPedido.CONCLUIDO
    db.commit()

    service = RelatorioService(db)

    assert service.gerar(date(2026, 3, 10), date(2026, 3, 10)).quantidade_total == 1
    assert service.gerar(date(2026, 3, 1), date(2026, 3, 9)).quantidade_total == 0
    assert service.gerar(date(2026, 3, 11), date(2026, 3, 12)).quantidade_total == 0


def test_relatorio_rejeita_periodo_invertido(db) -> None:
    with pytest.raises(PeriodoInvalidoError):
        RelatorioService(db).gerar(date(2026, 3, 10), date(2026, 3, 9))
