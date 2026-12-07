# Modelagem dos dados

## 1. Tratamento dos dados (ETL)

| Etapa | O que foi feito |
|---|---|
| Leitura | O ODS (22 MB, ~915 MB de XML interno) é lido em streaming com `lxml` e convertido em CSV UTF-8; linhas idênticas consecutivas, que o ODS guarda como "repetidas", são expandidas. Resultado: 695.711 linhas, 10 colunas |
| Cabeçalho | Normalizado (BOM, espaços e acentos em NFC) para não depender da codificação do arquivo |
| Tipos | `DATA_CONTRATAÇÃO` → `datetime` (o original não tem hora); `COD_MUNICIPIO_EMPREEDIMENTO` → inteiro; `VALOR_CONTRATADO` → `float`; textos com espaços removidos |
| Validação | Linhas com campo vazio, UF inválida ou valor negativo seriam ignoradas e contadas. Na importação, **0 linhas foram ignoradas** |
| Mantido | 113 linhas totalmente idênticas (podem ser contratos legítimos de mesmo valor) e 64 contratos de 2021 (a base vai de 28/06/2021 a 30/12/2022) |
| Enriquecimento | Nome e hierarquia territorial dos municípios vêm do IBGE (os 2.061 códigos do FNE foram encontrados, sem divergência de UF) |

## 2. Coleções e atributos

### `contratos` (695.711 documentos)

| Campo | Tipo | Descrição |
|---|---|---|
| `_id` | ObjectId | Gerado pelo MongoDB (não há chave natural) |
| `data_contratacao` | datetime | Data da contratação |
| `codigo_contrato` | string | Código do contrato (parcialmente mascarado; **não é único**) |
| `cod_municipio` | int | Referência a `municipios._id` |
| `uf` | string | Referência a `ufs._id` |
| `urbano_rural` | string | `Urbano` ou `Rural` |
| `tipo_pessoa` | string | `PF` ou `PJ` |
| `porte` | string | Porte do tomador (8 valores) |
| `programa` | string | Referência a `programas.nome` |
| `setor` | string | Referência a `setores.nome` |
| `valor_contratado` | float | Valor em reais (de R$ 150,00 a R$ 332.646.680,00) |

```js
{ data_contratacao: ISODate("2022-08-18T00:00:00Z"), codigo_contrato: "002.XXXX.2022003982.XXX",
  cod_municipio: 2501104, uf: "PB", urbano_rural: "Urbano", tipo_pessoa: "PF", porte: "Micro",
  programa: "FNE PNMPO", setor: "Comércio e Serviços", valor_contratado: 14000 }
```

### `municipios` (2.061 documentos)

| Campo | Tipo | Descrição |
|---|---|---|
| `_id` | int | Código IBGE de 7 dígitos |
| `nome` | string | Nome do município |
| `uf` | string | Sigla da UF |
| `regiao` | objeto `{sigla, nome}` | Grande região (embutido) |
| `mesorregiao` | objeto `{id, nome}` | Mesorregião (embutido) |
| `microrregiao` | objeto `{id, nome}` | Microrregião (embutido) |
| `regiao_imediata` | objeto `{id, nome}` | Região geográfica imediata (embutido) |
| `regiao_intermediaria` | objeto `{id, nome}` | Região geográfica intermediária (embutido) |
| `qtd_contratos` | int | Agregado (calculado) |
| `valor_total` | float | Agregado (calculado) |

```js
{ _id: 2304400, nome: "Fortaleza", uf: "CE", regiao: {sigla: "NE", nome: "Nordeste"},
  mesorregiao: {id: 2303, nome: "Metropolitana de Fortaleza"}, microrregiao: {id: 23016, nome: "Fortaleza"},
  regiao_imediata: {id: 230001, nome: "Fortaleza"}, regiao_intermediaria: {id: 2301, nome: "Fortaleza"},
  qtd_contratos: 2559, valor_total: 501339493.93 }
```

### `ufs` (11 documentos)

| Campo | Tipo | Descrição |
|---|---|---|
| `_id` | string | Sigla da UF |
| `nome` | string | Nome da UF |
| `regiao` | objeto `{sigla, nome}` | Grande região |
| `qtd_municipios` | int | Municípios com contrato (calculado) |
| `qtd_contratos`, `valor_total`, `valor_medio` | int, float, float | Agregados (calculados) |
| `data_primeiro_contrato`, `data_ultimo_contrato` | datetime | Período dos contratos (calculado) |

```js
{ _id: "CE", nome: "Ceará", regiao: {sigla: "NE", nome: "Nordeste"}, qtd_municipios: 184,
  qtd_contratos: 90530, valor_total: 4463922696.94, valor_medio: 49308.77,
  data_primeiro_contrato: ISODate("2021-12-14"), data_ultimo_contrato: ISODate("2022-12-30") }
```

### `programas` (15 documentos) e `setores` (8 documentos)

| Campo | Tipo | Descrição |
|---|---|---|
| `_id` | ObjectId | Gerado pelo MongoDB |
| `nome` | string | Nome (índice **único**) |
| `qtd_contratos`, `valor_total`, `valor_medio`, `valor_maximo` | int, float | Agregados (calculados) |
| `qtd_pf`, `qtd_pj` | int | Contratos por tipo de pessoa (calculado) |
| `ufs_atuantes` | array de string | UFs com contratos (calculado) |
| `setores` (em `programas`) / `programas` (em `setores`) | array de string | Lado N:N da relação (calculado) |

```js
{ nome: "FNE Verde", qtd_contratos: 2012, valor_total: 6036294843.72, valor_medio: 3000146.54,
  valor_maximo: 300000000, qtd_pf: 97, qtd_pj: 1915,
  ufs_atuantes: ["AL","BA","CE","ES","MA","MG","PB","PE","PI","RN","SE"],
  setores: ["Agroindústria","Agrícola","Comércio e Serviços","Indústria","Infraestrutura","Pecuária","Turismo"] }
```

## 3. Relacionamentos

| Tipo | Relação | Implementação |
|---|---|---|
| 1:N | `ufs` → `municipios` | Referência: `municipios.uf` |
| 1:N | `municipios` → `contratos` | Referência: `contratos.cod_municipio` = `municipios._id` (usada no `$lookup`) |
| 1:N | `ufs` → `contratos` | Referência: `contratos.uf` |
| 1:N | `programas`, `setores` → `contratos` | Referência por nome: `contratos.programa` e `contratos.setor` |
| N:N | `programas` ↔ `setores` | Arrays de nomes em cada lado, derivados dos contratos (34 combinações existentes) |
| Embedding | `municipios` → hierarquia IBGE | Sub-documentos `regiao`, `mesorregiao`, `microrregiao`, `regiao_imediata`, `regiao_intermediaria` |

Não há relacionamento 1:1 natural nos dados; o enunciado permite justificar a ausência.

## 4. Justificativa das decisões

- **Referência em `contratos`, e não embutir em `municipios`:** são 695 mil documentos e alguns municípios têm milhares de contratos (Fortaleza: 2.559). Embutir faria os documentos crescerem sem controle e dificultaria as atualizações pela API.
- **Embutir a hierarquia do IBGE:** é pequena, quase imutável e sempre lida junto com o município; evita `$lookup` extra.
- **Chaves naturais como `_id`** em `municipios` (código IBGE) e `ufs` (sigla): o `$lookup` usa o `_id` direto, sem índice adicional. Em `contratos` usa-se `ObjectId`, porque não há chave natural.
- **Referência por nome em `programa` e `setor`:** são poucos valores estáveis e legíveis; o nome tem índice único e permite filtrar sem `$lookup`.
- **N:N com arrays:** a cardinalidade é pequena (15 programas × 8 setores), então os arrays são leves e dispensam coleção associativa.
- **Campos agregados nas dimensões (computed pattern):** evitam recalcular totais a cada leitura. O custo é o recálculo após alterações, feito por `app/estatisticas.py`. Os relatórios em `/relatorios` não dependem desses campos: usam `aggregate()` sobre `contratos` em tempo real.
- **Só os 2.061 municípios com contrato:** os outros 664 municípios do IBGE nas 11 UFs (617 de MG e 47 do ES, fora da área de atuação do FNE) não teriam uso.
- **`valor_contratado` como `float`:** o maior valor é R$ 332 milhões com 2 casas decimais, dentro da precisão do `float` de 64 bits, e é mais simples com Pydantic.

## 5. Índices (`app/database.py`)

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