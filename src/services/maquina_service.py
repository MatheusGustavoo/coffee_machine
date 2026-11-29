import logging
from datetime import datetime

from sqlalchemy.orm import Session

from src.database.transacao import transacao
from src.dto.status_dto import StatusResponse
from src.excessoes.excessoes import MaquinaIndisponivelError, ManutencaoInvalidaError
from src.models.maquina_model import EstadoMaquina
from src.models.pedido_model import StatusPedido
from src.repository.maquina_repository import MaquinaRepository
from src.repository.pedido_repository import PedidoRepository

logger = logging.getLogger(__name__)

LIMITE_PREPAROS_LIMPEZA = 30

DESCRICAO_ESTADO = {
    EstadoMaquina.PRONTA: "aceita crédito e pedidos",
    EstadoMaquina.AGUARDANDO_LIMPEZA: (
        "atingido o limite de 30 preparos desde a última limpeza; pedidos bloqueados."
    ),
    EstadoMaquina.MANUTENCAO: (
        "colocada pelo operador para reabastecer ou limpar; pedidos bloqueados."
    ),
    EstadoMaquina.PREPARANDO: (
        "há uma bebida em preparo; novos pedidos são recusados até o término."
    ),
}

ESTADOS_QUE_PERMITEM_MANUTENCAO = (
    EstadoMaquina.PRONTA,
    EstadoMaquina.AGUARDANDO_LIMPEZA,
)


# RN04, RN07, RN08
class Maquina:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._pedidos = PedidoRepository(db)
        self.registro = MaquinaRepository(db).obter()

    @classmethod
    def atualizada(cls, db: Session) -> "Maquina":
        maquina = cls(db)
        maquina._concluir_preparo_vencido()
        return maquina

    @property
    def estado(self) -> EstadoMaquina:
        return self.registro.estado

    @property
    def _preparo_desde_limpeza(self) -> int:
        return self.registro.preparos_desde_limpeza

    @_preparo_desde_limpeza.setter
    def _preparo_desde_limpeza(self, valor: int) -> None:
        self.registro.preparos_desde_limpeza = valor

    def set_estado(self, estado: EstadoMaquina) -> None:
        self.registro.estado = estado
        logger.info(
            "Estado da máquina alterado para %s: %s", estado.name, DESCRICAO_ESTADO[estado]
        )

    def status(self) -> StatusResponse:
        return StatusResponse(estado=self.estado.name, credito=self.registro.credito)

    # RN08
    def alterar_manutencao(self, ativar: bool) -> StatusResponse:
        novo_estado = (
            self._entrar_em_manutencao() if ativar else self._sair_da_manutencao()
        )
        with transacao(self._db):
            self.set_estado(novo_estado)
        return self.status()

    # RN07, RN09
    def exigir_manutencao(self) -> None:
        if self.estado != EstadoMaquina.MANUTENCAO:
            raise MaquinaIndisponivelError(
                f"A máquina não está em manutenção. Estado atual: {self.estado.name}"
            )

    # RN04, RN07
    def registrar_preparo_concluido(self) -> None:
        self._preparo_desde_limpeza += 1
        self.set_estado(self._estado_ocioso())

    # RN07
    def registrar_limpeza(self) -> StatusResponse:
        self.exigir_manutencao()
        with transacao(self._db):
            self._preparo_desde_limpeza = 0
        return self.status()

    # RN04
    def _concluir_preparo_vencido(self) -> None:
        pedido = self._pedidos.buscar_em_preparo()
        if pedido is None or pedido.previsao_termino > datetime.now():
            return
        with transacao(self._db):
            pedido.status = StatusPedido.CONCLUIDO
            self.registrar_preparo_concluido()

    # RN08
    def _entrar_em_manutencao(self) -> EstadoMaquina:
        if self.estado not in ESTADOS_QUE_PERMITEM_MANUTENCAO:
            raise ManutencaoInvalidaError(
                f"Não é possível entrar em manutenção. Estado atual: {self.estado.name}"
            )
        return EstadoMaquina.MANUTENCAO

    # RN08
    def _sair_da_manutencao(self) -> EstadoMaquina:
        if self.estado != EstadoMaquina.MANUTENCAO:
            raise ManutencaoInvalidaError("A máquina não está em manutenção.")
        return self._estado_ocioso()

    # RN07, RN08
    def _estado_ocioso(self) -> EstadoMaquina:
        if self._preparo_desde_limpeza >= LIMITE_PREPAROS_LIMPEZA:
            return EstadoMaquina.AGUARDANDO_LIMPEZA
        return EstadoMaquina.PRONTA
