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
