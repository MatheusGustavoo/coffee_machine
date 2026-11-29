from decimal import Decimal

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.dto.pedido_dto import PedidoRequest
from src.excessoes.excessoes import ProdutoIndisponivelError
from src.models.estoque_model import Estoque
from src.models.maquina_model import EstadoMaquina
from src.models.pedido_model import Pedido, StatusPedido
from src.services.maquina_service import Maquina
from src.services.pedido_service import PedidoService


def nova_sessao(db: Session) -> Session:
    return Session(db.get_bind())


def test_estado_credito_estoque_e_pedido_sobrevivem_a_reinicializacao(db, com_credito) -> None:
    com_credito("10.00")
    PedidoService(db).criar_pedido(PedidoRequest(produto_id=4, acucar=2))

    with nova_sessao(db) as sessao:
        maquina = Maquina.atualizada(sessao)
        assert maquina.estado == EstadoMaquina.PREPARANDO
        assert maquina.registro.credito == Decimal("3.50")
        assert sessao.scalars(select(Estoque).where(Estoque.item == "agua")).one().atual == 1960
        assert sessao.scalars(select(Pedido)).one().status == StatusPedido.EM_PREPARO


def test_falha_no_meio_do_pedido_nao_grava_nada(db, registro, com_credito) -> None:
    com_credito("10.00")
    leite = db.scalars(select(Estoque).where(Estoque.item == "leite")).one()
    leite.atual = 0
    db.commit()

    with pytest.raises(ProdutoIndisponivelError):
        PedidoService(db).criar_pedido(PedidoRequest(produto_id=4, acucar=0))

    with nova_sessao(db) as sessao:
        assert sessao.scalar(select(func.count()).select_from(Pedido)) == 0
        assert sessao.scalars(select(Estoque).where(Estoque.item == "agua")).one().atual == 2000
        assert Maquina.atualizada(sessao).registro.credito == Decimal("10.00")
        assert Maquina.atualizada(sessao).estado == EstadoMaquina.PRONTA
