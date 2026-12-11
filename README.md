# API FNE 2022 – Dados Abertos com FastAPI e MongoDB

Trabalho Prático 3 – QXD0099 Desenvolvimento de Software para Persistência
Universidade Federal do Ceará, Campus Quixadá – Prof. Francisco Victor da Silva Pinheiro

**Integrantes:** José Alan de Oliveira Silva - 581933 e Daniel Fernandes Ferreira - 590065

**Vídeo de apresentação:** https://drive.google.com/drive/folders/1zCS30bn0tcIZvu7LntTbt9-Fr1ETnTyV?usp=drive_link

## 1. Visão geral

API RESTful que permite consultar, inserir, atualizar e remover os contratos do **Fundo Constitucional de Financiamento do Nordeste (FNE)** de 2022, com agregações estatísticas e um módulo de análises com gráficos. Os dados ficam em um banco MongoDB com 5 coleções.

Números da base: 695.711 contratos, R$ 32,25 bilhões contratados, 2.061 municípios, 11 UFs, 15 programas e 8 setores.

## 2. Fonte dos dados

| Dado | Fonte | Link |
|---|---|---|
| Contratações do FNE em 2022 (arquivo `FNE_2022.ods`) | Portal Brasileiro de Dados Abertos (dados.gov.br), conjunto "Fundo Constitucional de Financiamento do Nordeste (FNE)", publicado pela SUDENE | Conjunto: https://dados.gov.br/dados/conjuntos-dados/fundo-constitucional-de-financiamento-do-nordeste-fne <br> Seção da SUDENE: https://www.gov.br/sudene/pt-br/acesso-a-informacao/dados-abertos <br> Baixado em: 05/12/2026 |
| Municípios e hierarquia territorial | IBGE – API de Localidades | Documentação: https://servicodados.ibge.gov.br/api/docs/localidades <br> Endpoint: https://servicodados.ibge.gov.br/api/v1/localidades/municipios <br> Baixado em: 05/12/2026 |

**Conferência:** a soma de `VALOR_CONTRATADO` (R$ 32.254.507.236,75) corresponde aos R$ 32,3 bilhões de contratações em 2022 informados no relatório de acompanhamento da SUDENE (https://www.gov.br/sudene/pt-br/centrais-de-conteudo/0471707.pdf).

## 3. Tecnologias

| Tecnologia | Uso |
|---|---|
| Python 3.10+ | Linguagem |
| FastAPI + Uvicorn | API REST e documentação interativa (`/docs`) |
| Pydantic | Validação de entradas e modelos de resposta |
| MongoDB + PyMongo | Persistência, consultas e agregações |
| python-dotenv | Variáveis de ambiente |
| lxml | Leitura do ODS em streaming (o XML interno tem ~915 MB) |
| matplotlib | Gráficos do módulo de análises |

## 4. Organização do projeto

```
apidadosabertos-tbp3/
├── app/
│   ├── main.py            # aplicação FastAPI, logging e middleware
│   ├── config.py          # leitura do .env
│   ├── database.py        # conexão com o MongoDB e criação dos índices
│   ├── errors.py          # handlers globais de exceções
│   ├── estatisticas.py    # recálculo dos campos agregados
│   ├── models.py          # modelos Pydantic
│   ├── utils.py           # helpers (validação de ObjectId, paginação etc.)
│   └── routers/
│       ├── relatorios.py  # agregações ($match, $group, $lookup...)
│       ├── estatisticas.py # recálculo dos agregados
│       ├── contratos.py   # CRUD, filtros avançados, consulta por período e exclusão em lote
│       ├── municipios.py  # CRUD de municípios (chave IBGE)
│       ├── ufs.py         # CRUD de unidades federativas (chave sigla)
│       ├── programas.py   # CRUD de programas do FNE
│       └── setores.py     # CRUD de setores econômicos
├── scripts/
│   ├── converter_ods.py       # ODS -> CSV em streaming
│   ├── fne_transformacao.py   # limpeza e transformação em documentos
│   └── importar_fne.py        # importação para o MongoDB
├── analises/
│   ├── consultas.py       # agregações estatísticas
│   ├── graficos.py        # gráficos (PNG)
│   ├── gerar_relatorio.py # gera gráficos + relatorio.md
│   └── graficos/          # saída gerada
├── dados/                 # arquivos de dados (fora do Git)
├── docs/                  # modelagem e exemplos de consultas
├── requirements.txt
└── .env.example
```

## 5. Instalação e execução

**Pré-requisitos:** Python 3.10 ou superior e MongoDB Community Server instalado e **em execução** em `localhost:27017` (o serviço `mongod` precisa estar ativo antes da importação).

```powershell
# 1. ambiente virtual e dependências
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 2. variáveis de ambiente
Copy-Item .env.example .env

# 3. dados (a pasta dados/ fica fora do Git)
#    3.1 baixe FNE_2022.ods no link da seção 2 e salve em dados\
#    3.2 baixe os municípios do IBGE:
New-Item -ItemType Directory -Force dados | Out-Null
Invoke-WebRequest https://servicodados.ibge.gov.br/api/v1/localidades/municipios -OutFile dados\municipios.json

python -m scripts.converter_ods     # gera dados/fne_2022.csv (~1 min)
python -m scripts.importar_fne      # importa, calcula agregados e cria índices

# 4. API
uvicorn app.main:app --reload
```

Abra `http://127.0.0.1:8000/docs` para testar os endpoints. Para gerar gráficos e relatório:

```powershell
python -m analises.gerar_relatorio  # saída em analises/graficos/
```

**Variáveis de ambiente (`.env.example`):**

| Variável | Valor padrão | Descrição |
|---|---|---|
| `MONGO_URI` | `mongodb://127.0.0.1:27017` | String de conexão do MongoDB |
| `MONGO_DB` | `fne_2022` | Nome do banco de dados |

**Resultado esperado da importação:** `contratos` 695.711, `municipios` 2.061, `ufs` 11, `programas` 15, `setores` 8.

> A importação **recria** a coleção `contratos` a cada execução (não há chave natural para fazer upsert). Alterações feitas pela API nessa coleção se perdem numa reimportação.

## 6. Modelagem dos dados

Detalhes completos (ETL, atributos de cada coleção, exemplos de documentos e justificativas) em [`docs/modelagem.md`](docs/modelagem.md). Resumo:

| Coleção | Documentos | Chave (`_id`) | Conteúdo |
|---|---|---|---|
| `contratos` | 695.711 | ObjectId | Contratos do FNE: data, código, município, UF, urbano/rural, tipo de pessoa, porte, programa, setor e valor (11 campos) |
| `municipios` | 2.061 | Código IBGE (int) | Nome, UF, hierarquia territorial do IBGE (embutida) e agregados |
| `ufs` | 11 | Sigla | Nome, região e agregados (contratos, valores, período) |
| `programas` | 15 | ObjectId | Nome (único), agregados, UFs atuantes e setores |
| `setores` | 8 | ObjectId | Nome (único), agregados, UFs atuantes e programas |

**Relacionamentos**

| Tipo | Relação | Implementação |
|---|---|---|
| 1:N | `ufs` → `municipios` | Referência: `municipios.uf` |
| 1:N | `municipios` → `contratos` | Referência: `contratos.cod_municipio` (usada no `$lookup`) |
| 1:N | `ufs` → `contratos` | Referência: `contratos.uf` |
| 1:N | `programas`, `setores` → `contratos` | Referência por nome: `contratos.programa` e `contratos.setor` |
| N:N | `programas` ↔ `setores` | Arrays de nomes em cada lado, derivados dos contratos (34 combinações) |
| Embedding | `municipios` → hierarquia IBGE | Sub-documentos `regiao`, `mesorregiao`, `microrregiao`, `regiao_imediata`, `regiao_intermediaria` |

Não há relacionamento 1:1 natural nos dados; o enunciado permite justificar a ausência.

**Principais decisões de modelagem**

- **Referência em `contratos`** (e não embutir em `municipios`): são 695 mil documentos e Fortaleza sozinha tem 2.559; embutir faria os documentos crescerem sem controle.
- **Embedding da hierarquia do IBGE:** pequena, quase imutável e sempre lida junto com o município, o que evita `$lookup` extra.
- **Chaves naturais como `_id`** em `municipios` e `ufs`: o `$lookup` usa o `_id` direto, sem índice adicional.
- **N:N com arrays:** a cardinalidade é pequena (15 × 8), dispensando coleção associativa.
- **Campos agregados nas dimensões** (computed pattern): evitam recalcular totais a cada leitura. O custo é o recálculo após alterações (`POST /estatisticas/recalcular`). Os relatórios usam `aggregate()` em tempo real e não dependem desses campos.

## 7. Persistência com MongoDB

| Operação | Onde |
|---|---|
| `insert_many()` / `bulk_write()` | `scripts/importar_fne.py` (importação em lotes); `bulk_write()` também em `app/estatisticas.py` |
| `insert_one()` | `POST` em `contratos.py`, `municipios.py`, `programas.py`, `setores.py` e `ufs.py` |
| `find()` / `find_one()` | `find_one()` nos routers de `contratos`, `municipios`, `programas`, `setores` e `ufs`; `find()` e `find_one()` em `app/utils.py` |
| `update_one()` | `PATCH` em `contratos.py`, `municipios.py`, `programas.py`, `setores.py` e `ufs.py` |
| `update_many()` | `app/estatisticas.py` (recálculo dos agregados) |
| `delete_one()` | `DELETE` em `contratos.py`, `municipios.py`, `programas.py`, `setores.py` e `ufs.py` |
| `delete_many()` | `DELETE /contratos/lote` em `contratos.py` (exclusão em lote por filtros) |
| `aggregate()` | `app/routers/relatorios.py`, `app/estatisticas.py` e `analises/consultas.py` |

**Índices** (criados em `app/database.py`)

| Coleção | Índice | Consulta otimizada |
|---|---|---|
| `contratos` | `data_contratacao` | Intervalo de datas |
| `contratos` | `cod_municipio`, `data_contratacao` | Contratos de um município e `$lookup` |
| `contratos` | `uf`, `programa` | Filtros e agregações por UF/programa |
| `contratos` | `programa`, `setor` | Cruzamento N:N |
| `contratos` | `valor_contratado` | Faixas de valor (`$gte`, `$lte`) |
| `contratos` | `codigo_contrato` | Busca por código |
| `municipios` | `uf`, `nome` e `nome` | Filtro por UF e busca textual (`$regex`) |
| `programas`, `setores` | `nome` (único) | Garante nomes sem duplicidade |

**Efeito do índice** (`explain()` em `contratos`, contratos de março/2022, 60.916 retornados):

| | Estágio | Documentos examinados | Tempo |
|---|---|---|---|
| Com índice em `data_contratacao` | `FETCH` > `IXSCAN` | 60.916 | 114 ms |
| Sem índice | `COLLSCAN` | 695.711 | 493 ms |

## 8. Endpoints

| Grupo | Método e rota | Descrição |
|---|---|---|
| Sistema | `GET /`, `GET /saude` | Status da API e do MongoDB |
| Relatórios | `GET /relatorios/resumo` | Totais gerais (quantidade, soma, média, mínimo, máximo, período) |
| Relatórios | `GET /relatorios/agrupado?por=` | Estatísticas por `uf`, `programa`, `setor`, `porte`, `tipo_pessoa` ou `urbano_rural` |
| Estatísticas | `POST /estatisticas/recalcular` | Recalcula os campos agregados de `ufs`, `municipios`, `programas` e `setores` após alterações em `contratos` (200, 409 se já houver um recálculo em andamento, 503 se o banco estiver indisponível) |
| Relatórios | `GET /relatorios/evolucao-mensal` | Série mensal de contratos e valores |
| Relatórios | `GET /relatorios/top-municipios` | Ranking de municípios (`$lookup`) |
| Relatórios | `GET /relatorios/por-mesorregiao` | Agregação por mesorregião (`$lookup` + `$unwind` + `$group`) |
| Relatórios | `GET /relatorios/programa-setor` | Cruzamento programa x setor (relação N:N) |
| Contratos (CRUD) | `POST /contratos`, `GET /contratos`, `GET /contratos/por-periodo`, `GET /contratos/{id}`, `PATCH /contratos/{id}`, `DELETE /contratos/lote`, `DELETE /contratos/{id}` | CRUD completo, filtros avançados (`$gt`, `$gte`, `$lt`, `$lte`, `$ne`, `$in`, `$and`, `$or`, `$regex`), ordenação, paginação, consulta por intervalo de datas (`data_inicio` e `data_fim`, obrigatórios em `/por-periodo`) e exclusão em lote (`delete_many`) |
| Municípios (CRUD) | `POST /municipios`, `GET /municipios`, `GET /municipios/{cod_municipio}`, `PATCH /municipios/{cod_municipio}`, `DELETE /municipios/{cod_municipio}` | CRUD de municípios por código IBGE, filtro por UF e busca textual por nome (`$regex`) |
| UFs (CRUD) | `POST /ufs`, `GET /ufs`, `GET /ufs/{sigla}`, `PATCH /ufs/{sigla}`, `DELETE /ufs/{sigla}` | CRUD de UFs por sigla com proteção contra exclusão se houver vínculos |
| Programas (CRUD) | `POST /programas`, `GET /programas`, `GET /programas/{id}`, `PATCH /programas/{id}`, `DELETE /programas/{id}` | CRUD de programas do FNE com busca textual (`$regex`) e filtro por UF atuante |
| Setores (CRUD) | `POST /setores`, `GET /setores`, `GET /setores/{id}`, `PATCH /setores/{id}`, `DELETE /setores/{id}` | CRUD de setores econômicos com busca textual (`$regex`) e filtro por UF atuante |

**Filtros comuns dos relatórios:** `uf` (um ou mais), `programa`, `setor`, `porte`, `tipo_pessoa` (PF/PJ), `urbano_rural`, `inicio` e `fim` (AAAA-MM-DD), `valor_min`, `valor_max`.

**Exclusão em lote:** `DELETE /contratos/lote` aceita `uf` (uma ou mais), `cod_municipio`, `programa`, `setor`, `data_inicio` e `data_fim`. Exige ao menos um filtro (sem nenhum, responde 400, para não apagar a coleção inteira) e devolve `{"removidos": N}` com status 200. Zero removidos não é erro. A rota é declarada antes de `DELETE /contratos/{id}` para que `lote` não seja interpretado como um identificador.

**Códigos HTTP:** 200 (sucesso), 201 (recurso criado), 204 (removido sem conteúdo), 400 (ObjectId ou referência inválida, ou exclusão em lote sem nenhum filtro), 404 (recurso não encontrado), 409 (conflito de chave duplicada ou vínculo ativo na exclusão), 422 (parâmetro inválido, com mensagem em português), 503 (banco indisponível).

## 9. Exemplos de consultas

Mais exemplos em [`docs/consultas.md`](docs/consultas.md).

**Consulta por intervalo de datas**

```powershell
curl.exe "http://127.0.0.1:8000/contratos/por-periodo?data_inicio=2022-03-01&data_fim=2022-03-31&limit=2"
```

Retorna os contratos de março/2022 (60.916 no total), paginados. Os dois parâmetros de data são obrigatórios; sem eles a API responde 422 com mensagem em português.

**Ranking de municípios com `$lookup`**

```powershell
curl.exe "http://127.0.0.1:8000/relatorios/top-municipios?uf=CE"
```

Junta `contratos` e `municipios` pelo código IBGE. Resposta (3 primeiros de 10):

```json
[
  {"cod_municipio": 2307007, "municipio": "Jaguaruana", "uf": "CE", "microrregiao": "Baixo Jaguaribe", "qtd_contratos": 1277, "valor_total": 580730969.83},
  {"cod_municipio": 2304400, "municipio": "Fortaleza", "uf": "CE", "microrregiao": "Fortaleza", "qtd_contratos": 2559, "valor_total": 501339493.93},
  {"cod_municipio": 2305357, "municipio": "Icapuí", "uf": "CE", "microrregiao": "Litoral de Aracati", "qtd_contratos": 514, "valor_total": 431467262.14}
]
```

**Estatísticas agrupadas por programa**

```powershell
curl.exe "http://127.0.0.1:8000/relatorios/agrupado?por=programa"
```

Quantidade, soma, média e máximo por programa (3 primeiros de 15):

```json
[
  {"grupo": "FNE RURAL", "qtd_contratos": 11124, "valor_total": 8143592764.06, "valor_medio": 732074.14, "valor_maximo": 116276889.85},
  {"grupo": "FNE Verde", "qtd_contratos": 2012, "valor_total": 6036294843.72, "valor_medio": 3000146.54, "valor_maximo": 300000000.0},
  {"grupo": "PRONAF", "qtd_contratos": 613548, "valor_total": 4740579397.46, "valor_medio": 7726.5, "valor_maximo": 399999.8}
]
```

**Exclusão em lote (`delete_many`)**

```powershell
curl.exe -X DELETE "http://127.0.0.1:8000/contratos/lote?cod_municipio=2304400&data_inicio=2022-03-01&data_fim=2022-03-31"
```

Remove todos os contratos de Fortaleza em março/2022 e responde `{"removidos": N}`. Sem nenhum filtro a API responde 400. Como a base é recriada a cada importação, o efeito se desfaz reimportando os dados; para manter os agregados coerentes, rode `POST /estatisticas/recalcular` depois.

**Tratamento de erro** (parâmetros obrigatórios ausentes):

```json
{"erro": "Dados de entrada ou parâmetros inválidos", "detalhes": [{"campo": "query -> data_inicio", "mensagem": "Field required"}, {"campo": "query -> data_fim", "mensagem": "Field required"}]}
```

## 10. Logging e tratamento de erros

- **Logging:** configurado em `app/main.py`, com middleware que registra método, rota, status e tempo de cada requisição.
- **Exceções:** handlers globais em `app/errors.py` devolvem mensagens amigáveis em português, sem expor detalhes internos: `InvalidId` (400), `DuplicateKeyError` (409), `PyMongoError` (503) e `RequestValidationError` (422).
- **Validação:** entradas validadas com modelos Pydantic; `ObjectId` e referências são checados antes de qualquer operação no MongoDB.

## 11. Análises e visualizações

O módulo `analises/` usa agregações do MongoDB para gerar estatísticas e gráficos (PNG) em `analises/graficos/`, além do relatório `analises/graficos/relatorio.md`.

```powershell
python -m analises.gerar_relatorio
```

## 12. Limitações conhecidas

- O campo `CONTRATO` do arquivo original **não é único** (40.295 códigos distintos em 695.711 linhas) e vem parcialmente mascarado, por isso não é usado como chave.
- O arquivo não traz nome do município nem identificação do beneficiário; o nome vem do IBGE.
- Os campos agregados (`qtd_contratos`, `valor_total` etc. em `ufs`, `municipios`, `programas` e `setores`) são um retrato do momento da importação e ficam desatualizados após alterações na coleção `contratos`; use `POST /estatisticas/recalcular` (lógica em `app/estatisticas.py`).
- `DELETE /contratos/lote` não atualiza os campos agregados; após usá-lo, rode `POST /estatisticas/recalcular`.