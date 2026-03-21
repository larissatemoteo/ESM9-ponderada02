"""
test_rf1_bdd.py - Steps BDD para RF1 (Upload e Processamento de SPED)
======================================================================
Usa MagicMock com side_effect para simular respostas realistas
da API ASIS TaxTech sem dependencia de rede.

Cenarios:
  @sucesso - Fluxo completo (upload + polling + 5 CAs aprovados)
  @borda   - Polling com HTTP 200 + body "concluido" (boundary test)
  @falha   - Upload bloqueado por falta de autenticacao (HTTP 401)

Executar:
    cd ponderada_3
    python -m pytest test_rf1_bdd.py -v
"""

import os
import sys
from pathlib import Path

import pytest
from pytest_bdd import given, when, then, scenario, parsers

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

from src.rf1.rf1_executor import execute as rf1_execute  # noqa: E402
from src.rf1.rf1_report import generate_report as rf1_generate_report  # noqa: E402

FEATURE = str(Path(__file__).parent / "features" / "rf1_upload_sped.feature")


# =====================================================================
# Cenarios (vinculam feature → funcao de teste)
# =====================================================================

@scenario(FEATURE, "Upload e processamento de SPED completo com sucesso")
def test_rf1_upload_sucesso():
    """@sucesso: fluxo completo, todos os 5 criterios de aceite passam."""


@scenario(FEATURE, "Polling com HTTP 200 e body concluido ainda aprova processamento")
def test_rf1_polling_borda():
    """@borda: HTTP 200 com body 'concluido' deve ser aceito como conclusao."""


@scenario(FEATURE, "Upload sem credenciais e bloqueado com HTTP 401")
def test_rf1_auth_falha():
    """@falha: upload bloqueado, nenhum dado sensivel vaza."""


# =====================================================================
# Given — configuracao dos mocks com side_effect
# =====================================================================

@given(
    parsers.parse('um mock de API que aceita upload e retorna process_id "{pid}"'),
    target_fixture="mock_upload",
)
def mock_upload_aceita(ctx, pid):
    """
    MagicMock.upload_file retorna dict realista com processos[].id,
    simulando resposta de staging da ASIS TaxTech.
    """
    ctx["client"].upload_file.side_effect = lambda filepath: {
        "processos": [{"id": pid, "arquivoId": "99"}],
    }


@given("o mock de polling retorna HTTP 201 com status concluido")
def mock_polling_201(ctx):
    """Mock retorna contrato padrao: HTTP 201 = processamento concluido."""
    ctx["client"].get_process_status.side_effect = lambda pid: {
        "status_code": 201,
        "body": {"status": "concluido"},
    }


@given(
    parsers.parse(
        'o mock de polling retorna HTTP 200 com body status "{status_text}"'
    ),
)
def mock_polling_200_body(ctx, status_text):
    """
    Mock retorna HTTP 200 com body textual — testa o boundary do
    detector _is_completed_status que aceita tokens como 'concluido'.
    """
    ctx["client"].get_process_status.side_effect = lambda pid: {
        "status_code": 200,
        "body": {"status": status_text},
    }


@given("um mock de API que rejeita upload com excecao HTTP 401")
def mock_upload_401(ctx):
    """MagicMock.upload_file levanta excecao simulando bloqueio de auth."""
    ctx["client"].upload_file.side_effect = Exception(
        "HTTP 401 Unauthorized"
    )


# =====================================================================
# When — execucao do executor RF1 com o mock configurado
# =====================================================================

@when(parsers.parse('o executor RF1 processa o arquivo "{filename}"'))
def executor_rf1_roda(ctx, filename):
    """
    Chama o executor real (src/rf1/rf1_executor.execute) passando
    o MagicMock como client e um filepath ficticio.
    O executor usa o mock transparentemente — sem I/O de rede.
    """
    result = rf1_execute(ctx["client"], files=[f"/mock/{filename}"])
    ctx["report"] = rf1_generate_report(result)


# =====================================================================
# Then — asserts sobre os criterios de aceite do relatorio
# =====================================================================

def _ca(report, ca_id):
    """Busca criterio de aceite por ID no relatorio."""
    for c in report.get("criteria", []):
        if c["id"] == ca_id:
            return c
    return None


@then("o relatorio RF1 deve aprovar o criterio CA1 de upload aceito")
def ca1_aprovado(ctx):
    ca = _ca(ctx["report"], "CA1")
    assert ca is not None, "CA1 ausente no relatorio"
    assert ca["passed"] is True, f"CA1 deveria PASSAR: {ca['detail']}"


@then("o relatorio RF1 deve aprovar o criterio CA2 com process_id")
def ca2_aprovado(ctx):
    ca = _ca(ctx["report"], "CA2")
    assert ca is not None, "CA2 ausente no relatorio"
    assert ca["passed"] is True, f"CA2 deveria PASSAR: {ca['detail']}"


@then("o relatorio RF1 deve aprovar o criterio CA3 de processamento concluido")
def ca3_aprovado(ctx):
    ca = _ca(ctx["report"], "CA3")
    assert ca is not None, "CA3 ausente no relatorio"
    assert ca["passed"] is True, f"CA3 deveria PASSAR: {ca['detail']}"


@then("o relatorio RF1 deve aprovar o criterio CA4 sem erros 5xx")
def ca4_aprovado(ctx):
    ca = _ca(ctx["report"], "CA4")
    assert ca is not None, "CA4 ausente no relatorio"
    assert ca["passed"] is True, f"CA4 deveria PASSAR: {ca['detail']}"


@then("o relatorio RF1 deve aprovar o criterio CA5 de fluxo completo")
def ca5_aprovado(ctx):
    ca = _ca(ctx["report"], "CA5")
    assert ca is not None, "CA5 ausente no relatorio"
    assert ca["passed"] is True, f"CA5 deveria PASSAR: {ca['detail']}"


@then("o resultado geral do RF1 deve ser aprovado")
def rf1_aprovado(ctx):
    assert ctx["report"]["passed"] is True, (
        f"RF1 deveria ser APROVADO. Criterios: {ctx['report'].get('criteria')}"
    )


@then("o relatorio RF1 deve reprovar o criterio CA1 de upload")
def ca1_reprovado(ctx):
    ca = _ca(ctx["report"], "CA1")
    assert ca is not None, "CA1 ausente no relatorio"
    assert ca["passed"] is False, f"CA1 deveria FALHAR: {ca['detail']}"


@then("o resultado geral do RF1 deve ser reprovado")
def rf1_reprovado(ctx):
    assert ctx["report"]["passed"] is False, (
        f"RF1 deveria ser REPROVADO. Criterios: {ctx['report'].get('criteria')}"
    )


@then("nenhum dado sensivel deve aparecer no relatorio de erro")
def sem_dados_sensiveis(ctx):
    """Verifica que nenhum segredo ou credencial vazou no relatorio."""
    report_str = str(ctx["report"]).lower()
    sensitive = ["password", "secret", "bearer", "jwt_token", "private_key"]
    for pattern in sensitive:
        assert pattern not in report_str, (
            f"Dado sensivel '{pattern}' encontrado no relatorio"
        )
