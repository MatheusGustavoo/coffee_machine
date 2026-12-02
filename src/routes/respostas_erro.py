from src.dto.erro_dto import ErroResponse

DESCRICOES = {
    400: "Dados inválidos (DADOS_INVALIDOS, VALOR_CREDITO_INVALIDO, PRECO_INVALIDO, PERIODO_INVALIDO)",
    401: "Operador sem token válido (NAO_AUTORIZADO)",
    402: "Crédito insuficiente para o pedido (CREDITO_INSUFICIENTE)",
    404: "Bebida ou pedido inexistente (PRODUTO_NAO_ENCONTRADO, PEDIDO_NAO_ENCONTRADO)",
    409: "Conflito com o estado atual (MAQUINA_OCUPADA, ESTOQUE_INSUFICIENTE, "
    "LIMITE_CREDITO_EXCEDIDO, PEDIDO_NAO_CANCELAVEL, MANUTENCAO_INVALIDA)",
    422: "Reabastecimento acima da capacidade (REABASTECIMENTO_EXCEDE_CAPACIDADE)",
    503: "Máquina em manutenção ou aguardando limpeza (MAQUINA_INDISPONIVEL)",
}


def erros(*codigos: int) -> dict[int | str, dict]:
    """Respostas de erro da rota, para a documentação do Swagger."""
    return {
        codigo: {"model": ErroResponse, "description": DESCRICOES[codigo]}
        for codigo in codigos
    }
