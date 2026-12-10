# API FNE 2022 – Dados Abertos com FastAPI e MongoDB

Trabalho Prático 3 – QXD0099 Desenvolvimento de Software para Persistência
Universidade Federal do Ceará, Campus Quixadá – Prof. Francisco Victor da Silva Pinheiro

**Integrantes:** José Alan de Oliveira Silva - 581933 e Daniel Fernandes Ferreira - 590065

## 1. Visão geral

API RESTful que permite consultar, inserir, atualizar e remover os contratos do **Fundo Constitucional de Financiamento do Nordeste (FNE)** de 2022, com agregações estatísticas e um módulo de análises com gráficos. Os dados ficam em um banco MongoDB com 5 coleções.

Números da base: 695.711 contratos, R$ 32,25 bilhões contratados, 2.061 municípios, 11 UFs, 15 programas e 8 setores.

## 2. Fonte dos dados

| Dado | Fonte | Link |
|---|---|---|
| Contratações do FNE em 2022 (arquivo `FNE_2022.ods`) | SUDENE – Dados Abertos, item "Fundo Constitucional de Financiamento do Nordeste (FNE)" | Seção: https://www.gov.br/sudene/pt-br/acesso-a-informacao/dados-abertos <br> Arquivo: [PREENCHER: link direto] <br> Baixado em: [PREENCHER: data] |
| Municípios e hierarquia territorial | IBGE – API de Localidades | Documentação: https://servicodados.ibge.gov.br/api/docs/localidades <br> Endpoint: https://servicodados.ibge.gov.br/api/v1/localidades/municipios <br> Baixado em: [PREENCHER: data] |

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
│       ├── contratos.py   # CRUD, filtros avançados e consulta por período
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

**Pré-requisitos:** Python 3.10 ou superior e MongoDB Community Server rodando em `localhost:27017`.

```powershell
# 1. ambiente virtual e dependências
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 2. variáveis de ambiente
Copy-Item .env.example .env

# 3. dados: coloque FNE_2022.ods e municipios.json na pasta dados/
python -m scripts.converter_ods     # gera dados/fne_2022.csv (~1 min)
python -m scripts.importar_fne      # importa, calcula agregados e cria índices

# 4. API
uvicorn app.main:app --reload
```

Abra `http://127.0.0.1:8000/docs` para testar os endpoints. Para gerar gráficos e relatório:

```powershell
python -m analises.gerar_relatorio  # saída em analises/graficos/
```

**Resultado esperado da importação:** `contratos` 695.711, `municipios` 2.061, `ufs` 11, `programas` 15, `setores` 8.

> A importação **recria** a coleção `contratos` a cada execução (não há chave natural para fazer upsert). Alterações feitas pela API nessa coleção se perdem numa reimportação.

## 6. Endpoints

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
| Contratos (CRUD) | `POST /contratos`, `GET /contratos`, `GET /contratos/por-periodo`, `GET /contratos/{id}`, `PATCH /contratos/{id}`, `DELETE /contratos/{id}` | CRUD completo, filtros avançados (`$gt`, `$gte`, `$lt`, `$lte`, `$ne`, `$in`, `$and`, `$or`, `$regex`), ordenação, paginação e consulta por intervalo de datas |
| Municípios (CRUD) | `POST /municipios`, `GET /municipios`, `GET /municipios/{cod_municipio}`, `PATCH /municipios/{cod_municipio}`, `DELETE /municipios/{cod_municipio}` | CRUD de municípios por código IBGE, filtro por UF e busca textual por nome (`$regex`) |
| UFs (CRUD) | `POST /ufs`, `GET /ufs`, `GET /ufs/{sigla}`, `PATCH /ufs/{sigla}`, `DELETE /ufs/{sigla}` | CRUD de UFs por sigla com proteção contra exclusão se houver vínculos |
| Programas (CRUD) | `POST /programas`, `GET /programas`, `GET /programas/{id}`, `PATCH /programas/{id}`, `DELETE /programas/{id}` | CRUD de programas do FNE com busca textual (`$regex`) e filtro por UF atuante |
| Setores (CRUD) | `POST /setores`, `GET /setores`, `GET /setores/{id}`, `PATCH /setores/{id}`, `DELETE /setores/{id}` | CRUD de setores econômicos com busca textual (`$regex`) e filtro por UF atuante |

**Filtros comuns dos relatórios:** `uf` (um ou mais), `programa`, `setor`, `porte`, `tipo_pessoa` (PF/PJ), `urbano_rural`, `inicio` e `fim` (AAAA-MM-DD), `valor_min`, `valor_max`.

**Códigos HTTP:** 200 (sucesso), 201 (recurso criado), 204 (removido sem conteúdo), 400 (ObjectId ou referência inválida), 404 (recurso não encontrado), 409 (conflito de chave duplicada ou vínculo ativo na exclusão), 422 (parâmetro inválido, com mensagem em português), 503 (banco indisponível).

## 7. Mais documentação

- [`docs/modelagem.md`](docs/modelagem.md): coleções, atributos, relacionamentos, justificativas e índices.
- [`docs/consultas.md`](docs/consultas.md): exemplos de consultas com os resultados obtidos.
- `analises/graficos/relatorio.md`: relatório gerado automaticamente.

## 8. Limitações conhecidas

- O campo `CONTRATO` do arquivo original **não é único** (40.295 códigos distintos em 695.711 linhas) e vem parcialmente mascarado, por isso não é usado como chave.
- O arquivo não traz nome do município nem identificação do beneficiário; o nome vem do IBGE.
- Os campos agregados (`qtd_contratos`, `valor_total` etc. em `ufs`, `municipios`, `programas` e `setores`) são um retrato do momento da importação e ficam desa'tualizados após alterações na coleção `contratos`; o recálculo está em `app/estatisticas.py`.