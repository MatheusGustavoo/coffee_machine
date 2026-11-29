import logging

from sqlalchemy.orm import Session

from src.database.transacao import transacao
from src.dto.operador_dto import EstoqueResponse, ReservatorioResponse
from src.excessoes.excessoes import (
    ItemEstoqueNaoEncontradoError,
    ProdutoIndisponivelError,
    ReabastecimentoExcedeCapacidadeError,
)
from src.models.estoque_model import Estoque as EstoqueModel
from src.models.produto_model import Produto
from src.repository.estoque_repository import EstoqueRepository
from src.services.maquina_service import Maquina

logger = logging.getLogger(__name__)

GRAMAS_POR_PORCAO_ACUCAR = 5
ITEM_ACUCAR = "acucar"
ITEM_COPO = "copo"
COPOS_POR_BEBIDA = 1

CAMPOS_DO_PRODUTO = {
    "agua": "agua_ml",
    "cafe": "cafe_g",
    "leite": "leite_ml",
    "chocolate": "chocolate_g",
}


# RN02, RN03, RN09
class Estoque:
    def __init__(self, db: Session):
        self._repositorio = EstoqueRepository(db)
        self._lista_produtos: dict[str, EstoqueModel] = {
            reservatorio.item: reservatorio for reservatorio in self._repositorio.listar()
        }

    def listar_produtos(self) -> dict[str, EstoqueModel]:
        return self._lista_produtos.copy()

    # RN02, RN03
    def decrementar_quantidade(
        self, produto: Produto, quantidade: int, acucar: int = 0
    ) -> None:
        for item, necessario in self._consumo(produto, acucar).items():
            if item in self._lista_produtos:
                try:
                    self._consumir(self._lista_produtos[item], necessario * quantidade)
                except ValueError as erro:
                    raise ProdutoIndisponivelError(
                        f"Erro ao decrementar quantidade do produto {item}: {erro}"
                    ) from erro

    # RN09
    def reabastecer_produto(self, item: str, quantidade: int) -> EstoqueModel:
        reservatorio = self._lista_produtos.get(item)
        if reservatorio is None:
            raise ItemEstoqueNaoEncontradoError(f"Item {item} não existe.")
        if reservatorio.atual + quantidade > reservatorio.capacidade:
            raise ReabastecimentoExcedeCapacidadeError(
                f"Reabastecer {quantidade} de {item} excede a capacidade de "
                f"{reservatorio.capacidade}."
            )
        reservatorio.atual += quantidade
        return reservatorio

    # RN02, RN10
    def verificar_disponibilidade_bebida(
        self, produto: Produto, quantidade: int, acucar: int = 0
    ) -> bool:
        return all(
            self._lista_produtos[item].atual >= necessario * quantidade
            for item, necessario in self._consumo(produto, acucar).items()
            if item in self._lista_produtos
        )

    def listar_estoque(self) -> EstoqueResponse:
        return EstoqueResponse(
            reservatorios=[
                self.para_reservatorio(reservatorio)
                for reservatorio in self._lista_produtos.values()
            ]
        )

    @staticmethod
    def para_reservatorio(reservatorio: EstoqueModel) -> ReservatorioResponse:
        return ReservatorioResponse(
            item=reservatorio.item,
            atual=reservatorio.atual,
            capacidade=reservatorio.capacidade,
            nivel_baixo=reservatorio.atual < reservatorio.limite_alerta,
        )

    # RN03
    @staticmethod
    def _consumo(produto: Produto, acucar: int) -> dict[str, int]:
        consumo = {
            item: getattr(produto, campo) for item, campo in CAMPOS_DO_PRODUTO.items()
        }
        consumo[ITEM_ACUCAR] = acucar * GRAMAS_POR_PORCAO_ACUCAR
        consumo[ITEM_COPO] = COPOS_POR_BEBIDA
        return consumo

    @staticmethod
    def _consumir(reservatorio: EstoqueModel, quantidade: int) -> None:
        if quantidade < 0:
            raise ValueError("A quantidade não pode ser negativa.")
        if quantidade > reservatorio.atual:
            raise ValueError("Quantidade insuficiente em estoque.")
        reservatorio.atual -= quantidade


# RN09
class EstoqueService:
    def __init__(self, db: Session):
        self._db = db

    # Níveis e alertas de nível baixo (seção Estoque do PDF)
    def listar_estoque(self) -> EstoqueResponse:
        return Estoque(self._db).listar_estoque()

    # RN09
    def reabastecer_estoque(self, item: str, quantidade: int) -> ReservatorioResponse:
        Maquina.atualizada(self._db).exigir_manutencao()
        estoque = Estoque(self._db)
        with transacao(self._db):
            reservatorio = estoque.reabastecer_produto(item, quantidade)
        logger.info("Estoque reabastecido: %s (+%s)", item, quantidade)
        return estoque.para_reservatorio(reservatorio)
