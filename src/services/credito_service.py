import logging
from decimal import Decimal
from enum import Enum

from sqlalchemy.orm import Session

from src.database.transacao import transacao
from src.dto.credito_dto import CreditoResponse, TrocoResponse
from src.excessoes.excessoes import (
    CreditoInsuficienteError,
    LimiteCreditoExcedidoError,
    ValorCreditoInvalidoError,
)
from src.models.maquina_model import Maquina as MaquinaModel
from src.repository.maquina_repository import MaquinaRepository

logger = logging.getLogger(__name__)


def formatar_real(valor: Decimal) -> str:
    return f"R$ {valor:.2f}".replace(".", ",")


# RN01
class Valores(Enum):
    CINQUENTA_CENTAVOS = Decimal("0.50")
    UM_REAL = Decimal("1.00")
    DOIS_REAIS = Decimal("2.00")
    CINCO_REAIS = Decimal("5.00")
    DEZ_REAIS = Decimal("10.00")
    VINTE_REAIS = Decimal("20.00")

    @classmethod
    def de_valor(cls, valor: Decimal | float) -> "Valores":
        if isinstance(valor, bool) or not isinstance(valor, (Decimal, float, int)):
            raise TypeError("O valor do crédito deve ser numérico")

        valor = Decimal(str(valor))
        try:
            return cls(valor)
        except ValueError as erro:
            raise ValorCreditoInvalidoError(
                f"Valor de crédito não permitido: {valor:.2f}"
            ) from erro


# RN01, RN03, RN05, RN06
class Credito:
    MAXIMO = Decimal("50.00")
    MINIMO = Decimal("0.00")

    def __init__(self, maquina: MaquinaModel):
        self._maquina = maquina

    @property
    def disponivel(self) -> Decimal:
        return self._maquina.credito

    # RN01
    def inserir_valor(self, valor: Valores) -> None:
        if not isinstance(valor, Valores):
            raise TypeError("Valor inválido")

        if self.disponivel + valor.value > self.MAXIMO:
            raise LimiteCreditoExcedidoError("Limite de crédito excedido")

        self._maquina.credito += valor.value

    # RN06
    def zerar(self) -> None:
        self._maquina.credito = Decimal("0.00")

    # RN02, RN03
    def retirar_valor(self, valor: Decimal | Valores) -> None:
        if isinstance(valor, Valores):
            valor = valor.value
        elif not isinstance(valor, Decimal):
            raise TypeError("Valor inválido")

        if self.disponivel - valor < self.MINIMO:
            raise CreditoInsuficienteError(
                f"Crédito insuficiente: {formatar_real(self.disponivel)} não cobre "
                f"o preço de {formatar_real(valor)}."
            )

        self._maquina.credito -= valor

    # RN05
    def devolver_valor(self, valor: Decimal) -> None:
        self._maquina.credito += valor


# RN01, RN06
class CreditoService:
    def __init__(self, db: Session):
        self._db = db
        self._maquinas = MaquinaRepository(db)

    # RN01
    def inserir_credito(self, valor: Decimal) -> CreditoResponse:
        valor_tipado = Valores.de_valor(valor)
        credito = Credito(self._maquinas.obter())
        with transacao(self._db):
            credito.inserir_valor(valor_tipado)
        logger.info(
            "Crédito inserido: %s. Crédito disponível: %s",
            formatar_real(valor_tipado.value),
            formatar_real(credito.disponivel),
        )
        return CreditoResponse(credito=credito.disponivel)

    # RN06
    def devolver_credito(self) -> TrocoResponse:
        credito = Credito(self._maquinas.obter())
        devolvido = credito.disponivel
        with transacao(self._db):
            credito.zerar()
        logger.info("Crédito devolvido: %s", formatar_real(devolvido))
        return TrocoResponse(valor_devolvido=devolvido, credito=credito.disponivel)
