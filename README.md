# Coffee Machine

API e domínio de uma máquina de café.

## Requisitos

- Python 3.13 ou superior
- [uv](https://docs.astral.sh/uv/) para instalar dependências e executar o projeto
- Docker e Docker Compose, somente para iniciar o PostgreSQL local

## Configuração e execução

Instale as dependências do projeto e do conjunto de testes:

```powershell
uv sync --group test
```

Inicie a API FastAPI com Uvicorn:

```powershell
uv run uvicorn main:app --reload
```

A aplicação fica disponível em <http://127.0.0.1:8000>. A documentação
interativa do FastAPI fica em <http://127.0.0.1:8000/docs>.

### Concorrência

As requisições HTTP são serializadas por um `asyncio.Lock` local ao processo.
Isso evita atualizações perdidas e pedidos simultâneos quando a API roda em um
único processo Uvicorn. O bloqueio não é compartilhado entre processos ou
réplicas; portanto, usar múltiplos workers ou instâncias exige coordenação no
banco de dados para manter essa garantia.


### PostgreSQL local

Para iniciar o PostgreSQL 16 definido no Docker Compose, crie o arquivo `.env` a partir do
exemplo e preencha as credenciais:

```powershell
Copy-Item .env.example .env
```

Defina `DB_USER`, `DB_PASSWORD` e `DB_NAME`. `DB_HOST` deve ser `127.0.0.1` e
`DB_PORT` deve corresponder à porta local publicada. Defina também
`OPERADOR_USUARIO` e `OPERADOR_SENHA`, o usuário e a senha fixos do operador (RN11).
Depois, suba o serviço:

```powershell
docker compose up -d db
```

O banco pode ser acessado localmente em `127.0.0.1:<DB_PORT>`; os dados são
mantidos no volume Docker `coffee_machine_pgdata`.

Crie as tabelas e os dados iniciais (cardápio, estoque cheio e máquina `PRONTA`):

```powershell
uv run python -m src.database.init_db
```

### Usando a API pelo Swagger

1. Abra <http://127.0.0.1:8000/docs>.
2. Os endpoints públicos (`/produtos`, `/status`, `/credito`, `/troco`, `/pedidos`)
   funcionam direto.
3. Para o operador, chame `POST /operador/login` com o usuário e a senha do `.env`,
   copie o `token` da resposta, clique em **Authorize** e cole o token.
4. Os JSONs usam snake_case (por exemplo `{"produto_id": 4, "acucar": 2}`).

## Testes

Execute toda a suíte com relatório de cobertura:

```powershell
uv run pytest
```

Para executar somente os testes de integração:

```powershell
uv run pytest -m integration --no-cov
```

O teste de concorrência também pode ser executado contra um PostgreSQL ao
definir `TEST_DATABASE_URL` para um banco de teste; ele cria e remove um schema
temporário exclusivo:

```powershell
$env:TEST_DATABASE_URL = "postgresql+psycopg://usuario:senha@127.0.0.1:5432/banco_teste"
uv run pytest tests/test_concorrencia.py --no-cov
```


## Arquitetura

```text

main.py
└── FastAPI
    ├── routes/produtos_route.py
    ├── routes/status_route.py
    ├── routes/credito_route.py
    ├── routes/troco_route.py
    ├── routes/pedidos_route.py
    └── routes/operador_route.py

Regras de negócio
├── services/ (auth, crédito, estoque, máquina, pedido, produto e relatório)
├── dto/ (contratos de entrada e saída da API)
└── excessoes/ (erros de domínio com código HTTP e handlers)

Persistência
├── repository/ (consultas e gravações)
├── models/ (Produto, Pedido, Estoque e Maquina)
└── database/ (Base, engine, sessão, transação e seed inicial)
```
```mermaid
flowchart TB
    Cliente([Cliente / Operador<br/>Swagger, Bruno, HTTP])

    subgraph API["API (FastAPI)"]
        direction TB
        Main["main.py<br/>app + registrar_handlers"]
        subgraph Routers["routes/"]
            Produtos["produtos_route<br/>/produtos"]
            Status["status_route<br/>/status"]
            Credito["credito_route<br/>/credito"]
            Troco["troco_route<br/>/troco"]
            Pedidos["pedidos_route<br/>/pedidos"]
            Operador["operador_route<br/>/operador"]
        end
        Seguranca["seguranca.py<br/>exigir_operador (Bearer)"]
        Handlers["excessoes/handlers.py<br/>ErroDominio e validação"]
    end

    subgraph Dominio["Regras de negócio"]
        direction TB
        Services["services/<br/>Auth, Crédito, Estoque, Máquina,<br/>Pedido, Produto, Relatório"]
        DTO["dto/<br/>Request e Response"]
        Excecoes["excessoes/<br/>ErroDominio e derivadas"]
    end

    subgraph Persistencia["Persistência"]
        direction TB
        Repos["repository/<br/>Produto, Pedido, Estoque, Máquina"]
        Models["models/<br/>Produto, Pedido, Estoque, Maquina"]
        DB["database/<br/>engine, sessão, transação, init_db"]
    end

    Postgres[("PostgreSQL 16<br/>Docker Compose")]

    Cliente -->|HTTP / JSON| Main
    Main --> Routers
    Operador -.->|Depends| Seguranca
    Seguranca --> Services
    Routers --> DTO
    Routers --> Services
    Services --> Repos
    Services -.->|lança| Excecoes
    Excecoes -.->|convertidas em HTTP| Handlers
    Repos --> Models
    Repos --> DB
    Models --> DB
    DB --> Postgres
```

### API e fluxo da aplicação

`main.py` instancia o `FastAPI`, registra os handlers de erros e inclui os seis
routers listados acima. As rotas chamam os services, que aplicam as regras de
negócio e usam repositories para acessar o banco. Os caminhos abaixo estão
disponíveis no app:

| Caminho | Operações |
| --- | --- |
| `/produtos` | `GET` lista o catálogo e disponibilidade |
| `/status` | `GET` consulta o estado da máquina |
| `/credito` | `POST` adiciona crédito |
| `/troco` | `POST` devolve o crédito disponível |
| `/pedidos` | `POST` cria pedido; `GET /{id}` consulta; `POST /{id}/cancelar` cancela |
| `/operador` | `POST /login`; rotas protegidas para estoque, reabastecimento, preço, manutenção, limpeza e relatório |

Consulte `/docs` para os schemas de entrada e saída. As rotas do operador
exigem o bearer token retornado pelo login.

A regra de negócio fica nos services, que usam os repositories para ler e
gravar no banco. Cada operação roda dentro de `database/transacao.py`, que faz
commit no fim ou rollback em caso de erro. Os services registram eventos com
`logging`, sem `print`.

- `maquina_service.py` (`Maquina`): estados, conclusão do preparo pelo horário
  previsto, limpeza obrigatória e manutenção (RN04, RN07, RN08).
- `credito_service.py` (`Credito`, `CreditoService`): denominações, limite de
  R$ 50,00, cobrança e troco (RN01, RN03, RN05, RN06).
- `pedido_service.py` (`Pedido`, `PedidoService`): criar, consultar e cancelar
  pedidos (RN02 a RN05).
- `estoque_service.py` (`Estoque`, `EstoqueService`): consumo, disponibilidade,
  alertas e reabastecimento (RN02, RN03, RN09).
- `produto_service.py` (`ProdutoService`): cardápio com disponibilidade e
  alteração de preço (RN10).
- `relatorio_service.py`: vendas e faturamento por período (RN12).
- `auth_service.py`: login e token do operador (RN11).

Cada service marca com `# RNxx` as regras que cobre. O estado (crédito, estado
da máquina, estoque e pedidos) fica sempre no banco.

Os erros de domínio carregam o código HTTP e o identificador do PDF (por
exemplo `MAQUINA_OCUPADA`, 409) e são convertidos por
`excessoes/handlers.py`. As regras e os estados esperados estão descritos em
[`docs/regras_negocio.md`](docs/regras_negocio.md).

### Persistência

PostgreSQL 16 por Docker Compose, acesso via SQLAlchemy e modelos declarativos
para produto, pedido, estoque e máquina. Valores monetários usam
`Numeric(10, 2)`/`Decimal`. O estado da máquina, o crédito, o estoque e os
pedidos ficam no banco e sobrevivem a uma reinicialização. As tabelas e os
dados iniciais são criados por `python -m src.database.init_db`. As variáveis
de conexão e as credenciais do operador (`OPERADOR_USUARIO` e `OPERADOR_SENHA`)
estão exemplificadas em `.env.example`.

## Decisões técnicas e histórico

- **Separação do domínio por responsabilidade:** catálogo, estoque, crédito,
  pedido e máquina ficam em módulos próprios. O histórico inclui a criação da
  máquina e do estoque (`15c6abc`, `8809833`) e a reorganização das rotas
  (`ea84bf1`).
- **Repository:** o acesso ao banco fica isolado em `repository/`, sem regra de
  negócio, e os services controlam a transação.
- **DTOs na borda da API:** as estruturas de transferência ficam separadas dos
  modelos do banco (`b53c3bc`).
- **PostgreSQL e SQLAlchemy para persistência:** modelos relacionais
  (`98b0ab1`), com estado, crédito, estoque e pedidos no banco.
- **Conclusão do preparo sem timer:** o pedido guarda o horário previsto de
  término e o status é calculado nas consultas, como sugere o PDF (RN04).
- **Testes automatizados com pytest:** os testes dos services rodam contra um
  SQLite em memória; a cobertura mínima é de 75% (`7a1d091`).
- **Trunk Based Development:** o README anterior registra a transição de
  GitFlow para Trunk Based, motivada pela facilidade de integração. O histórico
  recente está na branch principal `main`.

## Padrão de projeto: Repository

**Problema:** o acesso ao banco (sessão, consultas SQL) ficava misturado com as
regras de negócio, o que dificultaria testar as regras e trocar a forma de
armazenamento.

**Padrão:** Repository (Fowler, *Patterns of Enterprise Application
Architecture*), com um repository por entidade (`ProdutoRepository`,
`EstoqueRepository`, `MaquinaRepository` e `PedidoRepository`). Os services
chamam métodos como `buscar_por_id` e `listar` e não conhecem o SQLAlchemy.

**Benefícios:** as regras ficam isoladas do banco, as consultas ficam em um só
lugar e os services podem ser testados com um banco em memória.

**Custos:** mais arquivos e uma camada a mais, e alguns métodos são só
repasses de uma consulta simples.

O diagrama de ideias da arquitetura está disponível no
[tldraw](https://www.tldraw.com/f/OXgSun1dadWqt3JxqSMQL?d=v-49.294.1733.1617.page).

## Regras de negócio

As regras funcionais detalhadas, incluindo estados da máquina, valores de
crédito, pedidos, cancelamento, limpeza e manutenção, estão em
[`docs/regras_negocio.md`](docs/regras_negocio.md). Esse arquivo descreve o
comportamento esperado do produto. A seção [Arquitetura](#arquitetura) resume
os routers conectados à aplicação; consulte `/docs` para os contratos HTTP
efetivamente expostos.
