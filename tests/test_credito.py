from decimal import Decimal

import pytest

from src.excessoes.excessoes import (
    CreditoInsuficienteError,
    LimiteCreditoExcedidoError,
    ValorCreditoInvalidoError,
)
from src.services.credito_service import Credito, CreditoService, Valores


@pytest.mark.parametrize(
    ("valor", "esperado"),
    [
        (Decimal("0.50"), Valores.CINQUENTA_CENTAVOS),
        (Decimal("1.00"), Valores.UM_REAL),
        (Decimal("2"), Valores.DOIS_REAIS),
        (5.00, Valores.CINCO_REAIS),
        (10, Valores.DEZ_REAIS),
        (Decimal("20.00"), Valores.VINTE_REAIS),
    ],
)
def test_converter_denominacoes_validas(valor, esperado: Valores) -> None:
    assert Valores.de_valor(valor) is esperado


@pytest.mark.parametrize("valor", [Decimal("0.25"), Decimal("3.00"), 100])
def test_rejeitar_denominacao_nao_permitida(valor) -> None:
    with pytest.raises(ValorCreditoInvalidoError, match="não permitido"):
        Valores.de_valor(valor)


@pytest.mark.parametrize("valor", [True, "1.00"])
def test_rejeitar_credito_que_nao_seja_numero(valor: object) -> None:
    with pytest.raises(TypeError, match="deve ser numérico"):
        Valores.de_valor(valor)  # type: ignore[arg-type]


def test_inserir_credito_ate_o_limite_e_rejeitar_excesso(registro) -> None:
    credito = Credito(registro)
    credito.inserir_valor(Valores.VINTE_REAIS)
    credito.inserir_valor(Valores.VINTE_REAIS)
    credito.inserir_valor(Valores.DEZ_REAIS)

    assert credito.disponivel == Decimal("50.00")

    with pytest.raises(LimiteCreditoExcedidoError, match="Limite de crédito excedido"):
        credito.inserir_valor(Valores.CINQUENTA_CENTAVOS)

    assert credito.disponivel == Decimal("50.00")


def test_debitar_e_zerar_credito(registro) -> None:
    credito = Credito(registro)
    credito.inserir_valor(Valores.DEZ_REAIS)
    credito.retirar_valor(Decimal("6.50"))

    assert credito.disponivel == Decimal("3.50")

    credito.zerar()

    assert credito.disponivel == Decimal("0.00")


def test_rejeitar_debito_sem_saldo_suficiente_sem_alterar_saldo(registro) -> None:
    credito = Credito(registro)
    credito.inserir_valor(Valores.CINCO_REAIS)

    with pytest.raises(CreditoInsuficienteError, match="Crédito insuficiente"):
        credito.retirar_valor(Decimal("7.00"))

    assert credito.disponivel == Decimal("5.00")


def test_debito_aceita_denominacao(registro) -> None:
    credito = Credito(registro)
    credito.inserir_valor(Valores.DEZ_REAIS)

    credito.retirar_valor(Valores.CINCO_REAIS)

    assert credito.disponivel == Decimal("5.00")


def test_debito_rejeita_tipo_invalido(registro) -> None:
    with pytest.raises(TypeError, match="Valor inválido"):
        Credito(registro).retirar_valor(2.00)  # type: ignore[arg-type]


def test_devolver_valor_soma_ao_credito(registro) -> None:
    credito = Credito(registro)

    credito.devolver_valor(Decimal("6.50"))

    assert credito.disponivel == Decimal("6.50")


def test_service_inserir_credito_acumula_valores(db, registro) -> None:
    service = CreditoService(db)

    service.inserir_credito(Decimal("10.00"))
    resposta = service.inserir_credito(Decimal("0.50"))

    assert resposta.credito == Decimal("10.50")
    assert registro.credito == Decimal("10.50")


def test_service_inserir_credito_respeita_o_limite(db, registro) -> None:
    service = CreditoService(db)
    for valor in ("20.00", "20.00", "10.00"):
        service.inserir_credito(Decimal(valor))

    with pytest.raises(LimiteCreditoExcedidoError):
        service.inserir_credito(Decimal("0.50"))

    assert registro.credito == Decimal("50.00")


def test_service_inserir_valor_invalido_nao_altera_credito(db, registro) -> None:
    with pytest.raises(ValorCreditoInvalidoError):
        CreditoService(db).inserir_credito(Decimal("3.00"))

    assert registro.credito == Decimal("0.00")


def test_service_devolver_credito_zera_o_saldo(db, registro) -> None:
    service = CreditoService(db)
    service.inserir_credito(Decimal("5.00"))

    troco = service.devolver_credito()

    assert troco.valor_devolvido == Decimal("5.00")
    assert troco.credito == Decimal("0.00")
    assert registro.credito == Decimal("0.00")
