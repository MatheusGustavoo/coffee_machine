from datetime import date, datetime, time
from decimal import Decimal

from sqlalchemy.orm import Session

from src.dto.relatorio_dto import RelatorioBebida, RelatorioResponse
from src.excessoes.excessoes import PeriodoInvalidoError
from src.models.pedido_model import StatusPedido
from src.repository.pedido_repository import PedidoRepository
from src.repository.produto_repository import ProdutoRepository


class RelatorioService:
    def __init__(self, db: Session):
        self.pedidos = PedidoRepository(db)
        self.produtos = ProdutoRepository(db)

    # RN12
    def gerar(self, inicio: date, fim: date) -> RelatorioResponse:
        if inicio > fim:
            raise PeriodoInvalidoError("A data inicial não pode ser maior que a final.")

        pedidos = self.pedidos.listar_por_periodo(
            datetime.combine(inicio, time.min), datetime.combine(fim, time.max)
        )
        nomes = {p.id: p.nome for p in self.produtos.listar()}

        por_bebida: dict[int, RelatorioBebida] = {}
        for pedido in pedidos:
            if pedido.status == StatusPedido.CANCELADO:
                continue
            item = por_bebida.setdefault(
                pedido.produto_id,
                RelatorioBebida(
                    produto=nomes[pedido.produto_id],
                    quantidade=0,
                    faturamento=Decimal("0.00"),
                ),
            )
            item.quantidade += 1
            item.faturamento += pedido.preco

        itens = list(por_bebida.values())
        return RelatorioResponse(
            quantidade_total=sum(i.quantidade for i in itens),
            faturamento_total=sum((i.faturamento for i in itens), Decimal("0.00")),
            por_bebida=itens,
        )
