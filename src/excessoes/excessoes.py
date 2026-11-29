class ErroDominio(Exception):
    status_code: int = 500
    codigo: str = "ERRO_INTERNO"


class ProdutoNaoEncontradoError(ErroDominio):
    status_code = 404
    codigo = "PRODUTO_NAO_ENCONTRADO"


class PedidoNaoEncontradoError(ErroDominio):
    status_code = 404
    codigo = "PEDIDO_NAO_ENCONTRADO"


class ItemEstoqueNaoEncontradoError(ErroDominio):
    status_code = 404
    codigo = "ITEM_ESTOQUE_NAO_ENCONTRADO"


class ValorCreditoInvalidoError(ErroDominio):
    status_code = 400
    codigo = "VALOR_CREDITO_INVALIDO"


class PrecoInvalidoError(ErroDominio):
    status_code = 400
    codigo = "PRECO_INVALIDO"


class PeriodoInvalidoError(ErroDominio):
    status_code = 400
    codigo = "PERIODO_INVALIDO"


class NaoAutorizadoError(ErroDominio):
    status_code = 401
    codigo = "NAO_AUTORIZADO"


class CreditoInsuficienteError(ErroDominio):
    status_code = 402
    codigo = "CREDITO_INSUFICIENTE"


class ProdutoIndisponivelError(ErroDominio):
    status_code = 409
    codigo = "ESTOQUE_INSUFICIENTE"


class MaquinaOcupadaError(ErroDominio):
    status_code = 409
    codigo = "MAQUINA_OCUPADA"


class LimiteCreditoExcedidoError(ErroDominio):
    status_code = 409
    codigo = "LIMITE_CREDITO_EXCEDIDO"


class PedidoNaoCancelavelError(ErroDominio):
    status_code = 409
    codigo = "PEDIDO_NAO_CANCELAVEL"


class ManutencaoInvalidaError(ErroDominio):
    status_code = 409
    codigo = "MANUTENCAO_INVALIDA"


class ForaDeManutencaoError(ErroDominio):
    status_code = 409
    codigo = "FORA_DE_MANUTENCAO"


class MaquinaIndisponivelError(ErroDominio):
    status_code = 503
    codigo = "MAQUINA_INDISPONIVEL"


class ReabastecimentoExcedeCapacidadeError(ErroDominio):
    status_code = 422
    codigo = "REABASTECIMENTO_EXCEDE_CAPACIDADE"
