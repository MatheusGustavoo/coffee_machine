from decimal import Decimal

import pytest

from src.dto.pedido_dto import PedidoRequest
from src.excessoes.excessoes import MaquinaIndisponivelError, ManutencaoInvalidaError
from src.models.maquina_model import EstadoMaquina
from src.services.maquina_service import Maquina
from src.services.pedido_service import PedidoService


def test_status_inicial(maquina) -> None:
    status = maquina.status()

    assert status.estado == "PRONTA"
    assert status.credito == Decimal("0.00")


def test_entrar_e_sair_da_manutencao(maquina) -> None:
    assert maquina.alterar_manutencao(True).estado == "MANUTENCAO"
    assert maquina.alterar_manutencao(False).estado == "PRONTA"


def test_nao_entra_em_manutencao_durante_preparo(db, com_credito) -> None:
    com_credito("5.00")
    PedidoService(db).criar_pedido(PedidoRequest(produto_id=1, acucar=0))

    with pytest.raises(ManutencaoInvalidaError):
        Maquina.atualizada(db).alterar_manutencao(True)


def test_nao_entra_em_manutencao_duas_vezes(maquina) -> None:
    maquina.alterar_manutencao(True)

    with pytest.raises(ManutencaoInvalidaError):
        maquina.alterar_manutencao(True)


def test_nao_sai_de_manutencao_sem_estar_nela(maquina) -> None:
    with pytest.raises(ManutencaoInvalidaError):
        maquina.alterar_manutencao(False)


def test_exigir_manutencao_fora_de_manutencao(maquina) -> None:
    with pytest.raises(MaquinaIndisponivelError):
        maquina.exigir_manutencao()


def test_limpeza_so_em_manutencao(maquina) -> None:
    with pytest.raises(MaquinaIndisponivelError):
        maquina.registrar_limpeza()


def test_fluxo_de_limpeza_obrigatoria(db, registro) -> None:
    registro.estado = EstadoMaquina.AGUARDANDO_LIMPEZA
    registro.preparos_desde_limpeza = 30
    db.commit()
    maquina = Maquina.atualizada(db)

    maquina.alterar_manutencao(True)
    maquina.registrar_limpeza()
    status = maquina.alterar_manutencao(False)

    assert status.estado == "PRONTA"
    assert registro.preparos_desde_limpeza == 0


def test_sair_da_manutencao_sem_limpar_volta_a_aguardar_limpeza(db, registro) -> None:
    registro.estado = EstadoMaquina.AGUARDANDO_LIMPEZA
    registro.preparos_desde_limpeza = 30
    db.commit()
    maquina = Maquina.atualizada(db)
    maquina.alterar_manutencao(True)

    assert maquina.alterar_manutencao(False).estado == "AGUARDANDO_LIMPEZA"


def test_preparo_concluido_volta_a_pronta_e_conta_preparo(
    db, registro, com_credito, concluir_preparo
) -> None:
    com_credito("5.00")
    PedidoService(db).criar_pedido(PedidoRequest(produto_id=1, acucar=0))
    concluir_preparo()

    assert Maquina.atualizada(db).status().estado == "PRONTA"
    assert registro.preparos_desde_limpeza == 1


def test_trigesimo_preparo_exige_limpeza(db, registro, com_credito, concluir_preparo) -> None:
    registro.preparos_desde_limpeza = 29
    db.commit()
    com_credito("10.00")
    PedidoService(db).criar_pedido(PedidoRequest(produto_id=1, acucar=0))

    concluir_preparo()

    assert Maquina.atualizada(db).status().estado == "AGUARDANDO_LIMPEZA"
    assert registro.preparos_desde_limpeza == 30


def test_vigesimo_nono_preparo_ainda_nao_exige_limpeza(
    db, registro, com_credito, concluir_preparo
) -> None:
    registro.preparos_desde_limpeza = 28
    db.commit()
    com_credito("10.00")
    PedidoService(db).criar_pedido(PedidoRequest(produto_id=1, acucar=0))

    concluir_preparo()

    assert Maquina.atualizada(db).status().estado == "PRONTA"
    assert registro.preparos_desde_limpeza == 29


def test_limpeza_zera_o_contador_e_libera_pedidos(db, registro, com_credito) -> None:
    registro.estado = EstadoMaquina.AGUARDANDO_LIMPEZA
    registro.preparos_desde_limpeza = 30
    db.commit()
    maquina = Maquina.atualizada(db)
    maquina.alterar_manutencao(True)
    maquina.registrar_limpeza()
    maquina.alterar_manutencao(False)
    com_credito("5.00")

    resposta = PedidoService(db).criar_pedido(PedidoRequest(produto_id=1, acucar=0))

    assert resposta.status == "EM_PREPARO"
