# Ponderada 2 — Requisitos Funcionais e Não Funcionais como Código BDD

**Aluna:** Larissa dos Santos Temoteo  
**Empresa digital:** ASIS TaxTech (Tax Tech — API-first para processamento fiscal SPED)  
**Data:** 23/03/2026

---

## 1. Empresa Selecionada

A **ASIS TaxTech** é uma empresa de tecnologia fiscal pioneira na América Latina, cuja arquitetura é baseada em **API-first**. Suas APIs processam documentos fiscais SPED (Sistema Público de Escrituração Digital), realizam auditorias automatizadas e cruzamentos entre obrigações acessórias.

O aspecto não funcional sustentado pela arquitetura é a **Eficiência de Desempenho (Performance)**: a API deve responder a 95% das requisições em até 200ms (P95) sob carga simultânea, sem erros de servidor e sem degradação entre ciclos. Este RNF é crítico porque clientes corporativos dependem de processamentos fiscais em lote com SLA rigoroso.

---

## 2. Tabela de Mapeamento RF / RNF

| Coluna | RF1 — Upload e Processamento de SPED | RNF1 — Eficiência de Desempenho |
|--------|--------------------------------------|----------------------------------|
| **ID** | RF1 | RNF1 |
| **Tipo** | Funcional | Não Funcional (Performance) |
| **Descrição** | A API deve aceitar upload de arquivo SPED fiscal, retornar um identificador de processo, e concluir o processamento com status 201 dentro do timeout | A API deve responder a 95% das requisições em até 200ms (P95) sob carga de 100 req/ciclo × 20 workers, sem erros 5xx e sem degradação entre ciclos |
| **Critérios de Aceite** | **CA1:** Upload aceito (HTTP 200/201) · **CA2:** process_id presente na resposta · **CA3:** Processamento conclui com status 201 em ≤120s · **CA4:** Zero erros HTTP 5xx · **CA5:** Fluxo completo aprovado | **CA1:** P95 ≤ 200ms em cada ciclo · **CA2:** Zero erros 5xx · **CA3:** Variação de P95 entre 1º e último ciclo ≤ 10% |
| **Tática de Teste** | MagicMock com `side_effect` simulando respostas da API ASIS (upload_file, get_process_status). Executor real (`src/rf1/rf1_executor.py`) roda com mock transparente | Construção manual de `CycleResult` e `RNF1Result` (dataclasses reais) com P95 controlado. Relatório gerado pelo `src/rnf1/rnf1_report.py` real |
| **Massa de Dados** | **@sucesso:** Resposta `{"processos": [{"id": "42"}]}` + polling HTTP 201. **@borda:** Polling HTTP 200 com body `{"status": "concluido"}`. **@falha:** `Exception("HTTP 401")` no upload | **@sucesso:** P95 = [80, 90, 85]ms, 0 erros, 300 req. **@borda:** P95 = [200, 200, 200]ms (limiar exato). **@falha:** P95 = [100, 150]ms → variação 50% |
| **Cenários BDD** | `@sucesso` · `@borda` · `@falha` (3 cenários) | `@sucesso` · `@borda` · `@falha` (3 cenários) |
| **Feature File** | `features/rf1_upload_sped.feature` | `features/rnf1_performance.feature` |
| **Steps File** | `test_rf1_bdd.py` | `test_rnf1_bdd.py` |
| **Módulos do projeto usados** | `src/rf1/rf1_executor.py`, `src/rf1/rf1_report.py`, `src/rf1/rf1_spec.py` | `src/rnf1/rnf1_executor.py` (CycleResult, RNF1Result), `src/rnf1/rnf1_report.py`, `src/rnf1/rnf1_spec.py` |
| **Resultado Esperado** | @sucesso: 5/5 CAs PASSED · @borda: CA3 PASSED via detecção de status textual · @falha: CA1 FAILED, CA4 PASSED, RF1 REPROVADO | @sucesso: 3/3 CAs PASSED · @borda: CA1 PASSED (200 ≤ 200) · @falha: CA3 FAILED (50% > 10%), RNF1 REPROVADO |

---

## 3. Features BDD (Gherkin)

### 3.1 RF1 — Upload e Processamento de Arquivo SPED

```gherkin
@rf1
Feature: RF1 - Upload e Processamento de Arquivo SPED
  Como usuario da plataforma ASIS TaxTech
  Quero enviar um arquivo SPED fiscal para processamento via API
  Para obter um identificador de processo e confirmar que o processamento conclui

  @sucesso
  Scenario: Upload e processamento de SPED completo com sucesso
    Given um mock de API que aceita upload e retorna process_id "42"
    And o mock de polling retorna HTTP 201 com status concluido
    When o executor RF1 processa o arquivo "sped-fiscal.txt"
    Then o relatorio RF1 deve aprovar o criterio CA1 de upload aceito
    And o relatorio RF1 deve aprovar o criterio CA2 com process_id
    And o relatorio RF1 deve aprovar o criterio CA3 de processamento concluido
    And o relatorio RF1 deve aprovar o criterio CA4 sem erros 5xx
    And o relatorio RF1 deve aprovar o criterio CA5 de fluxo completo
    And o resultado geral do RF1 deve ser aprovado

  @borda
  Scenario: Polling com HTTP 200 e body concluido ainda aprova processamento
    Given um mock de API que aceita upload e retorna process_id "42"
    And o mock de polling retorna HTTP 200 com body status "concluido"
    When o executor RF1 processa o arquivo "sped-fiscal.txt"
    Then o relatorio RF1 deve aprovar o criterio CA3 de processamento concluido
    And o resultado geral do RF1 deve ser aprovado

  @falha
  Scenario: Upload sem credenciais e bloqueado com HTTP 401
    Given um mock de API que rejeita upload com excecao HTTP 401
    When o executor RF1 processa o arquivo "sped-fiscal.txt"
    Then o relatorio RF1 deve reprovar o criterio CA1 de upload
    And o relatorio RF1 deve aprovar o criterio CA4 sem erros 5xx
    And o resultado geral do RF1 deve ser reprovado
    And nenhum dado sensivel deve aparecer no relatorio de erro
```

**O que cada cenário testa:**

| Tag | Cenário | O que valida |
|-----|---------|-------------|
| `@sucesso` | Upload completo com sucesso | Happy path: todos os 5 critérios de aceite (CA1–CA5) devem passar |
| `@borda` | Polling com HTTP 200 + body "concluido" | Boundary: o detector `_is_completed_status` aceita HTTP 200 com token textual, não apenas HTTP 201 |
| `@falha` | Upload sem credenciais bloqueado | Failure path: CA1 falha (upload rejeitado), CA4 passa (sem 5xx), nenhum dado sensível vaza |

---

### 3.2 RNF1 — Eficiência de Desempenho (Performance)

```gherkin
@rnf1
Feature: RNF1 - Eficiencia de Desempenho (Performance)
  Como arquiteto de qualidade do projeto ASIS TaxTech
  Quero validar que a API responda em ate 200ms (P95) sob carga
  Para que o SLA de performance seja cumprido em producao

  @sucesso
  Scenario: Performance dentro do SLA com margem confortavel
    Given ciclos de carga com latencias P95 "80, 90, 85" ms
    And 0 erros HTTP 5xx em 300 requisicoes totais
    When o relatorio RNF1 e gerado a partir dos ciclos
    Then o criterio CA1 deve passar com todos P95 abaixo de 200ms
    And o criterio CA2 deve passar com zero erros 5xx
    And o criterio CA3 deve passar com variacao de 6.25%
    And o resultado geral do RNF1 deve ser aprovado

  @borda
  Scenario: P95 no limite exato de 200ms ainda e aprovado
    Given ciclos de carga com latencias P95 "200, 200, 200" ms
    And 0 erros HTTP 5xx em 300 requisicoes totais
    When o relatorio RNF1 e gerado a partir dos ciclos
    Then o criterio CA1 deve passar com P95 igual ao limiar de 200ms
    And o criterio CA3 deve passar com variacao de 0.0%
    And o resultado geral do RNF1 deve ser aprovado

  @falha
  Scenario: Degradacao de 50% entre ciclos reprova o requisito
    Given ciclos de carga com latencias P95 "100, 150" ms
    And 0 erros HTTP 5xx em 200 requisicoes totais
    When o relatorio RNF1 e gerado a partir dos ciclos
    Then o criterio CA1 deve passar com todos P95 abaixo de 200ms
    And o criterio CA3 deve falhar com variacao de 50.0%
    And o resultado geral do RNF1 deve ser reprovado
```

**O que cada cenário testa:**

| Tag | Cenário | O que valida |
|-----|---------|-------------|
| `@sucesso` | P95 confortável (80–90ms) | Happy path: P95 << 200ms, zero erros, variação 6.25% < 10% → todos CAs passam |
| `@borda` | P95 exatamente 200ms | Boundary: 200ms ≤ 200ms (limiar) → CA1 passa. Implementação usa `<=`, não `<` |
| `@falha` | Degradação de 50% entre ciclos | Failure path: variação 50% > 10% → CA3 falha → RNF1 reprovado |

---

## 4. Steps com MagicMock + side_effect

### 4.1 RF1 — Mocks realistas

Os steps de RF1 (`test_rf1_bdd.py`) usam `MagicMock` com `side_effect` para simular respostas da API:

```python
# Mock que simula resposta realista de upload (staging ASIS)
ctx["client"].upload_file.side_effect = lambda filepath: {
    "processos": [{"id": "42", "arquivoId": "99"}],
}

# Mock que simula polling HTTP 201 (processamento concluído)
ctx["client"].get_process_status.side_effect = lambda pid: {
    "status_code": 201,
    "body": {"status": "concluido"},
}

# Mock que simula bloqueio de autenticação
ctx["client"].upload_file.side_effect = Exception("HTTP 401 Unauthorized")
```

O executor **real** (`src/rf1/rf1_executor.execute`) é chamado com o mock — sem I/O de rede. O relatório é gerado pelo `src/rf1/rf1_report.generate_report` real.

### 4.2 RNF1 — Dataclasses com massa controlada

Os steps de RNF1 (`test_rnf1_bdd.py`) constroem **dataclasses reais** do projeto com valores controlados:

```python
# Massa de dados: ciclos com P95 parametrizável
ctx["cycles"] = [
    CycleResult(cycle=1, total_requests=100, success=100,
                errors_5xx=0, p95_ms=80.0, duration_s=1.0),
    CycleResult(cycle=2, total_requests=100, success=100,
                errors_5xx=0, p95_ms=90.0, duration_s=1.0),
    CycleResult(cycle=3, total_requests=100, success=100,
                errors_5xx=0, p95_ms=85.0, duration_s=1.0),
]

# RNF1Result montado e passado ao gerador de relatório real
result = RNF1Result(
    cycles=ctx["cycles"],
    total_requests=300, total_5xx=0,
    p95_first_cycle=80.0, p95_last_cycle=85.0,
    variation_percent=6.25,
)
ctx["report"] = rnf1_generate_report(result)
```

---

## 5. Evidência de Testes Passando

### Comando executado

```bash
cd ponderada_3
python3 -m pytest test_rf1_bdd.py test_rnf1_bdd.py -v --tb=short
```

### Output real do pytest (6 passed em 0.04s)

```
============================= test session starts ==============================
platform darwin -- Python 3.9.6, pytest-7.4.3, pluggy-1.6.0
rootdir: /Users/larissatemoteo/Documents/Projetos/g01/ponderada_3
configfile: pytest.ini
plugins: asyncio-0.21.1, anyio-3.7.1, bdd-8.1.0

test_rf1_bdd.py::test_rf1_upload_sucesso    PASSED  [ 16%]
test_rf1_bdd.py::test_rf1_polling_borda     PASSED  [ 33%]
test_rf1_bdd.py::test_rf1_auth_falha        PASSED  [ 50%]
test_rnf1_bdd.py::test_rnf1_performance_sucesso  PASSED  [ 66%]
test_rnf1_bdd.py::test_rnf1_limiar_borda    PASSED  [ 83%]
test_rnf1_bdd.py::test_rnf1_degradacao_falha  PASSED  [100%]

============================== 6 passed in 0.04s ===============================
```

**Resultado:** 6/6 testes PASSED — 3 cenários RF1 + 3 cenários RNF1.

---

## 6. Estrutura de Arquivos da Entrega

```
ponderada_3/
├── README.md                              # Este documento
├── conftest.py                            # Fixture ctx (MagicMock) compartilhada
├── pytest.ini                             # Markers: @rf1, @rnf1, @sucesso, @borda, @falha
├── features/
│   ├── rf1_upload_sped.feature            # 3 cenários BDD do RF1 (Gherkin)
│   └── rnf1_performance.feature           # 3 cenários BDD do RNF1 (Gherkin)
├── test_rf1_bdd.py                        # Steps RF1: MagicMock + side_effect + asserts
└── test_rnf1_bdd.py                       # Steps RNF1: CycleResult + RNF1Result + asserts
```

---

## 7. Checklist da Aula 08

| Item | Status |
|------|--------|
| Tabela de Mapeamento RF/RNF (todas colunas + táticas + massa) | Feito (Seção 2) |
| Feature BDD RF1 com 3 cenários (@sucesso, @borda, @falha) | Feito (`features/rf1_upload_sped.feature`) |
| Feature BDD RNF1 com 3 cenários (@sucesso, @borda, @falha) | Feito (`features/rnf1_performance.feature`) |
| Steps com MagicMock + side_effect + asserts específicos | Feito (`test_rf1_bdd.py`, `test_rnf1_bdd.py`) |
| Testes executáveis passando (evidência real do pytest) | Feito — 6/6 PASSED (Seção 5) |
| Usa módulos reais do projeto (executor, report, spec) | Feito — imports de `src/rf1/` e `src/rnf1/` |

---

## 8. Como Reproduzir

```bash
# 1. Clonar o repo e instalar dependências
git clone https://git.inteli.edu.br/graduacao/2026-1a/t13/g01/
cd g01
pip install -r requirements.txt

# 2. Rodar os testes BDD da ponderada
cd ponderada_3
python3 -m pytest test_rf1_bdd.py test_rnf1_bdd.py -v

# 3. Rodar só um requisito
python3 -m pytest test_rf1_bdd.py -v       # só RF1
python3 -m pytest test_rnf1_bdd.py -v      # só RNF1

# 4. Rodar por tag
python3 -m pytest -m sucesso -v            # só cenários @sucesso
python3 -m pytest -m borda -v              # só cenários @borda
python3 -m pytest -m falha -v              # só cenários @falha
```
