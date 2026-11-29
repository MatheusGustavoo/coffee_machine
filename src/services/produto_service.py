import logging
from decimal import Decimal

from sqlalchemy.orm import Session

from src.database.transacao import transacao
from src.dto.produto_dto import ProdutoResponse
from src.excessoes.excessoes import PrecoInvalidoError, ProdutoNaoEncontradoError
from src.models.produto_model import Produto
from src.repository.produto_repository import ProdutoRepository
from src.services.estoque_service import Estoque
from src.services.maquina_service import Maquina

logger = logging.getLogger(__name__)


# RN10
class ProdutoService:
    def __init__(self, db: Session):
        self._db = db
        self.produtos = ProdutoRepository(db)
        self.estoque = Estoque(db)

    # RN10
    def listar_produtos(self) -> list[ProdutoResponse]:
        return [self._para_response(p) for p in self.produtos.listar()]

    def obter(self, produto_id: int) -> ProdutoResponse:
        return self._para_response(self._buscar_por_id(produto_id))

    # RN10
    def atualizar_preco_bebida(self, bebida: str, novo_preco: Decimal) -> None:
        self._atualizar_preco(self._buscar_por_nome(bebida), novo_preco)

    # RN10
    def atualizar_preco_por_id(
        self, produto_id: int, novo_preco: Decimal
    ) -> ProdutoResponse:
        produto = self._buscar_por_id(produto_id)
        self._atualizar_preco(produto, novo_preco)
        return self._para_response(produto)

    def _atualizar_preco(self, produto: Produto, novo_preco: Decimal) -> None:
        Maquina.atualizada(self._db).exigir_manutencao()
        self._validar_preco(novo_preco)
        with transacao(self._db):
            produto.preco = novo_preco
        logger.info("Preço da bebida %s atualizado para %s", produto.nome, novo_preco)

    @staticmethod
    def _validar_preco(preco: Decimal) -> None:
        if preco <= 0:
            raise PrecoInvalidoError("O preço deve ser maior que zero.")

    def _buscar_por_id(self, produto_id: int) -> Produto:
        produto = self.produtos.buscar_por_id(produto_id)
        if produto is None:
            raise ProdutoNaoEncontradoError(f"Bebida {produto_id} não existe.")
        return produto

    def _buscar_por_nome(self, nome: str) -> Produto:
        chave = nome.strip().casefold()
        for produto in self.produtos.listar():
            if produto.nome.casefold() == chave:
                return produto
        raise ProdutoNaoEncontradoError(f"Bebida não encontrada no catálogo: {nome}")

    def _para_response(self, produto: Produto) -> ProdutoResponse:
        return ProdutoResponse(
            id=produto.id,
            nome=produto.nome,
            preco=produto.preco,
            tempo_preparo_s=produto.tempo_preparo_s,
            disponivel=self.estoque.verificar_disponibilidade_bebida(produto, 1),
        )
