# Exemplos de consultas e resultados

Resultados calculados sobre os 695.711 contratos da base. Os valores do banco devem coincidir; confira no `/docs`.

## 1. Totais gerais: `GET /relatorios/resumo`

Estágios: `$match`, `$group` (`$sum`, `$avg`, `$min`, `$max`), `$project`.

```json
{"qtd_contratos": 695711, "valor_total": 32254507236.75, "valor_medio": 46361.93,
 "valor_minimo": 150.0, "valor_maximo": 332646680.0,
 "primeiro_contrato": "2021-06-28T00:00:00", "ultimo_contrato": "2022-12-30T00:00:00"}
```

## 2. Filtros combinados: `GET /relatorios/resumo?uf=CE&inicio=2022-03-01&fim=2022-03-31`

Operadores: `$and`, `$in` (UF), `$gte` e `$lt` (intervalo de datas).

```json
{"qtd_contratos": 7561, "valor_total": 229716350.43, "valor_medio": 30381.74,
 "valor_minimo": 1140.0, "valor_maximo": 16965381.82, "primeiro_contrato": "...", "ultimo_contrato": "..."}
```

Validações: `inicio` maior que `fim`, `valor_min` maior que `valor_max`, UF inválida ou valor negativo retornam **422** com mensagem em português.

## 3. Agrupamento por programa: `GET /relatorios/agrupado?por=programa`

Estágios: `$match`, `$group`, `$sort` (por valor total, decrescente), `$project`.

| Programa | Contratos | Valor total |
|---|---|---|
| FNE RURAL | 11.124 | R$ 8,14 bi |
| FNE Verde | 2.012 | R$ 6,04 bi |
| PRONAF | 613.548 | R$ 4,74 bi |
| FNE MPE | 28.042 | R$ 4,12 bi |
| FNE Comércio e Serviços | 5.290 | R$ 2,85 bi |

**Padrão observado:** o PRONAF concentra 88,2% dos contratos, mas só 14,7% do valor. O FNE RURAL, com 1,6% dos contratos, responde por 25,2% do valor.

## 4. Agrupamento por UF: `GET /relatorios/agrupado?por=uf`

| UF | Contratos | Valor total |
|---|---|---|
| BA | 157.409 | R$ 7,98 bi |
| CE | 90.530 | R$ 4,46 bi |
| PE | 76.841 | R$ 3,52 bi |
| MA | 69.161 | R$ 3,51 bi |
| PI | 74.781 | R$ 3,38 bi |

## 5. `$lookup`: `GET /relatorios/top-municipios?limite=5`

Estágios: `$match`, `$group` (por município), `$sort`, `$limit`, `$lookup` em `municipios`, `$unwind`, `$project`.

```json
[
 {"cod_municipio": 2928901, "municipio": "São Desidério", "uf": "BA", "microrregiao": "Barreiras", "qtd_contratos": 181, "valor_total": 682081699.05},
 {"cod_municipio": 2911105, "municipio": "Formosa do Rio Preto", "uf": "BA", "qtd_contratos": 197, "valor_total": 594006800.99},
 {"cod_municipio": 2307007, "municipio": "Jaguaruana", "uf": "CE", "qtd_contratos": 1277, "valor_total": 580730969.83},
 {"cod_municipio": 2906501, "municipio": "Candeias", "uf": "BA", "qtd_contratos": 45, "valor_total": 553639348.54},
 {"cod_municipio": 2304400, "municipio": "Fortaleza", "uf": "CE", "qtd_contratos": 2559, "valor_total": 501339493.93}
]
```

(Campo `microrregiao` omitido nas linhas 2 a 5 por brevidade; [PREENCHER: confira a saída real no `/docs`].)

## 6. Ranking por quantidade com filtro: `GET /relatorios/top-municipios?limite=3&ordenar_por=qtd_contratos&programa=PRONAF`

| Município | UF | Contratos | Valor total |
|---|---|---|---|
| Araripina | PE | 2.476 | R$ 17.835.874,37 |
| Campo Formoso | BA | 2.041 | R$ 14.545.834,00 |
| Rio Pardo de Minas | MG | 2.024 | R$ 12.671.684,26 |

## 7. `$lookup` + `$unwind` + segundo `$group`: `GET /relatorios/por-mesorregiao?uf=CE`

| Mesorregião | Municípios | Contratos | Valor total |
|---|---|---|---|
| Metropolitana de Fortaleza | 11 | 5.597 | R$ 1,43 bi |
| Jaguaribe | 21 | 10.929 | R$ 1,22 bi |
| Norte Cearense | 36 | 15.422 | R$ 628,7 mi |
| Noroeste Cearense | 47 | 20.239 | R$ 391,3 mi |
| Sertões Cearenses | 30 | 17.126 | R$ 338,5 mi |
| Sul Cearense | 25 | 14.053 | R$ 333,7 mi |
| Centro-Sul Cearense | 14 | 7.164 | R$ 124,0 mi |

## 8. Série mensal: `GET /relatorios/evolucao-mensal`

Operador: `$dateToString` no `$group`.

| Mês | Contratos | Valor |
|---|---|---|
| 2022-01 | 50.475 | R$ 1,93 bi |
| 2022-02 | 47.309 | R$ 1,25 bi |
| 2022-03 | 60.916 | R$ 2,60 bi |
| 2022-04 | 52.317 | R$ 2,46 bi |
| 2022-05 | 60.435 | R$ 3,41 bi |
| 2022-06 | 68.793 | R$ 4,20 bi |
| 2022-07 | 53.017 | R$ 3,58 bi |
| 2022-08 | 60.201 | R$ 2,35 bi |
| 2022-09 | 61.424 | R$ 3,78 bi |
| 2022-10 | 59.333 | R$ 2,49 bi |
| 2022-11 | 61.093 | R$ 2,16 bi |
| 2022-12 | 60.334 | R$ 2,04 bi |

Os 64 contratos de 2021 (jun a dez) somam cerca de R$ 11,6 mi. **Junho de 2022 é o mês com mais contratos e com maior valor.**

## 9. Relação N:N: `GET /relatorios/programa-setor`

São 34 combinações programa x setor. As 4 de maior valor:

| Programa | Setor | Contratos | Valor total |
|---|---|---|---|
| FNE RURAL | Agrícola | 4.494 | R$ 5,70 bi |
| FNE Verde | Infraestrutura | 46 | R$ 5,01 bi |
| PRONAF | Pecuária | 502.383 | R$ 3,78 bi |
| FNE MPE | Comércio e Serviços | 23.757 | R$ 3,37 bi |

## 10. Pessoa física x jurídica (módulo de análises)

| Tipo | Contratos | % contratos | Valor | % valor |
|---|---|---|---|---|
| PF | 658.729 | 94,7% | R$ 12,93 bi | 40,1% |
| PJ | 36.982 | 5,3% | R$ 19,33 bi | 59,9% |

## 11. Operadores do CRUD (Membro B)

Os endpoints de listagem (`GET /contratos`, `GET /municipios`, `GET /ufs`, `GET /programas` e `GET /setores`) retornam resposta paginada com metadados (`total`, `skip`, `limit`, `itens`) e suportam filtros combinados em MongoDB:

### a) Operadores `$in`, `$gt`, `$lte`, `$and`, `sort` e `skip`/`limit`
```http
GET /contratos?uf=CE&uf=BA&valor_gt=100000&valor_lte=500000&sort_by=valor_contratado&ordem=desc&skip=0&limit=10
```
* **Filtro MongoDB gerado:** `{"$and": [{"uf": {"$in": ["CE", "BA"]}}, {"valor_contratado": {"$gt": 100000.0, "$lte": 500000.0}}]}`
* **Ordenação e paginação:** `sort([("valor_contratado", -1)]).skip(0).limit(10)`

### b) Operador `$ne` (exclusão de valor) e `$lt`
```http
GET /contratos?uf=CE&programa_ne=PRONAF&valor_lt=50000&limit=5
```
* **Filtro MongoDB gerado:** `{"$and": [{"uf": {"$in": ["CE"]}}, {"programa": {"$ne": "PRONAF"}}, {"valor_contratado": {"$lt": 50000.0}}]}`

### c) Operadores `$or` e `$regex` (busca textual case-insensitive)
```http
GET /contratos?busca=Verde&limit=5
```
* **Filtro MongoDB gerado:**
```json
{
  "$or": [
    {"codigo_contrato": {"$regex": "Verde", "$options": "i"}},
    {"programa": {"$regex": "Verde", "$options": "i"}},
    {"setor": {"$regex": "Verde", "$options": "i"}}
  ]
}
```

### d) Consulta por intervalo de datas (`$gte` e `$lte`)
```http
GET /contratos/por-periodo?data_inicio=2022-06-01&data_fim=2022-06-30&uf=CE&limit=10
```
* **Filtro MongoDB gerado:** `{"$and": [{"uf": {"$in": ["CE"]}}, {"data_contratacao": {"$gte": ISODate("2022-06-01T00:00:00Z"), "$lte": ISODate("2022-06-30T23:59:59.999999Z")}}]}`

### e) Busca por `$regex` em Municípios
```http
GET /municipios?uf=CE&nome=Quixada
```
* **Filtro MongoDB gerado:** `{"uf": "CE", "nome": {"$regex": "Quixada", "$options": "i"}}` (retorna Quixadá, código IBGE `2311306`).

## 12. Efeito do índice em `data_contratacao`

Execute no mongosh (ou na aba de shell do Compass) e compare:

```js
// com índice
db.contratos.find({data_contratacao: {$gte: ISODate("2022-03-01"), $lt: ISODate("2022-04-01")}}).explain("executionStats")

// forçando varredura completa da coleção
db.contratos.find({data_contratacao: {$gte: ISODate("2022-03-01"), $lt: ISODate("2022-04-01")}}).hint({$natural: 1}).explain("executionStats")
```

| Consulta | Estágio (`stage`) | `totalDocsExamined` | `executionTimeMillis` |
|---|---|---|---|
| Com índice | [PREENCHER: IXSCAN/FETCH] | [PREENCHER] | [PREENCHER] |
| Sem índice (`$natural`) | [PREENCHER: COLLSCAN] | [PREENCHER] | [PREENCHER] |