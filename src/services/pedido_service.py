import logging
from datetime import datetime, timedelta
from decimal import Decimal

from sqlalchemy.orm import Session

from src.database.transacao import transacao
from src.dto.pedido_dto import PedidoRequest, PedidoResponse, PedidoStatusResponse
from src.excessoes.excessoes import (
    ErroDominio,
    MaquinaIndisponivelError,
    MaquinaOcupadaError,
    PedidoNaoCancelavelError,
    PedidoNaoEncontradoError,
    ProdutoNaoEncontradoError,
)
from src.models.maquina_model import EstadoMaquina
from src.models.pedido_model import Pedido as PedidoModel
from src.models.pedido_model import StatusPedido
from src.models.produto_model import Produto
from src.repository.pedido_repository import PedidoRepository
from src.repository.produto_repository import ProdutoRepository
from src.services.credito_service import Credito
from src.services.estoque_service import Estoque
from src.services.maquina_service import DESCRICAO_ESTADO, Maquina

logger = logging.getLogger(__name__)


# RN02, RN03, RN04
class Pedido:
    _valor_total: Decimal
    _itens_pedido: list[Produto]
    _estoque: Estoque
    _status: StatusPedido

    def __init__(self, estoque: Estoque, produtos: ProdutoRepository) -> None:
        self._itens_pedido = []
        self._valor_total = Decimal("0.00")
        self._estoque = estoque
        self._produtos = produtos
        self._status = StatusPedido.EM_PREPARO
        self._acucar = 0

    # RN02, RN03
    def incluir_item(self, pedido_request: PedidoRequest) -> None:
        try:
            produto = self._buscar_produto(pedido_request.produto_id)
            self._estoque.decrementar_quantidade(produto, 1, pedido_request.acucar)
            self._itens_pedido.append(produto)
            self._acucar = pedido_request.acucar
            self._valor_total += produto.preco
            self._verificar_status(StatusPedido.EM_PREPARO)
        except ErroDominio:
            raise
        except Exception as erro:
            raise ValueError(f"Erro ao incluir item {pedido_request}: {erro!s}") from erro

    def get_valor_total(self) -> Decimal:
        return self._valor_total

    def get_itens_pedido(self) -> list[Produto]:
        return self._itens_pedido

    # RN04
    def registrar(self, repositorio: PedidoRepository) -> PedidoModel:
        produto = self._itens_pedido[0]
        agora = datetime.now().replace(microsecond=0)
        return repositorio.criar(
            PedidoModel(
                produto_id=produto.id,
                acucar=self._acucar,
                preco=self._valor_total,
                status=self._status,
                criado_em=agora,
                previsao_termino=agora + timedelta(seconds=produto.tempo_preparo_s),
            )
        )

    def _buscar_produto(self, produto_id: int) -> Produto:
        produto = self._produtos.buscar_por_id(produto_id)
        if produto is None:
            raise ProdutoNaoEncontradoError(f"Bebida {produto_id} não existe.")
        return produto

    def _verificar_status(self, esperado: StatusPedido) -> None:
        if self._status != esperado:
            raise ValueError(
                f"Status do pedido inválido. Esperado: {esperado.value}, Atual: {self._status.value}"
            )


# RN02, RN03, RN04, RN05
class PedidoService:
    def __init__(self, db: Session):
        self._db = db
        self._pedidos = PedidoRepository(db)
        self._produtos = ProdutoRepository(db)

    # RN02, RN03, RN04
    def criar_pedido(self, pedido_request: PedidoRequest) -> PedidoResponse:
        maquina = Maquina.atualizada(self._db)
        self._validar_maquina_disponivel(maquina)
        credito = Credito(maquina.registro)
        pedido = Pedido(Estoque(self._db), self._produtos)
        with transacao(self._db):
            pedido.incluir_item(pedido_request)
            credito.retirar_valor(pedido.get_valor_total())
            maquina.set_estado(EstadoMaquina.PREPARANDO)
            registro = pedido.registrar(self._pedidos)
        return self._para_resposta(registro, pedido, credito)

    # RN04
    def consultar_pedido(self, id: int) -> PedidoStatusResponse:
        Maquina.atualizada(self._db)
        return self._para_status(self._buscar_pedido(id))

    # RN05
    def cancelar_pedido(self, id: int) -> PedidoStatusResponse:
        maquina = Maquina.atualizada(self._db)
        pedido = self._buscar_pedido(id)
        self._validar_cancelavel(pedido)
        with transacao(self._db):
            pedido.status = StatusPedido.CANCELADO
            Credito(maquina.registro).devolver_valor(pedido.preco)
            maquina.set_estado(EstadoMaquina.PRONTA)
        logger.info("Pedido %s cancelado. Crédito reembolsado.", id)
        return self._para_status(pedido)

    def _buscar_pedido(self, id: int) -> PedidoModel:
        pedido = self._pedidos.buscar_por_id(id)
        if pedido is None:
            raise PedidoNaoEncontradoError(f"Pedido {id} não existe.")
        return pedido

    # RN02
    @staticmethod
    def _validar_maquina_disponivel(maquina: Maquina) -> None:
        if maquina.estado == EstadoMaquina.PREPARANDO:
            raise MaquinaOcupadaError("A máquina está preparando outra bebida.")
        if maquina.estado != EstadoMaquina.PRONTA:
            raise MaquinaIndisponivelError(
                "A máquina não está disponível para iniciar um pedido. "
                f"Estado atual: {maquina.estado.name} ({DESCRICAO_ESTADO[maquina.estado]})"
            )

    # RN05
    @staticmethod
    def _validar_cancelavel(pedido: PedidoModel) -> None:
        if pedido.status != StatusPedido.EM_PREPARO:
            raise PedidoNaoCancelavelError(
                f"O pedido {pedido.id} está {pedido.status.value} e não pode ser cancelado."
            )

    @staticmethod
    def _para_resposta(
        registro: PedidoModel, pedido: Pedido, credito: Credito
    ) -> PedidoResponse:
        return PedidoResponse(
            id=registro.id,
            produto=pedido.get_itens_pedido()[0].nome,
            acucar=registro.acucar,
            status=registro.status.value,
            preco=registro.preco,
            credito_restante=credito.disponivel,
            previsao_termino=registro.previsao_termino,
        )

    def _para_status(self, pedido: PedidoModel) -> PedidoStatusResponse:
        produto = self._produtos.buscar_por_id(pedido.produto_id)
        return PedidoStatusResponse(
            id=pedido.id, produto=produto.nome, status=pedido.status.value
        )
