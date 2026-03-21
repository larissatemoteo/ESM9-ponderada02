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
