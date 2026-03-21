"""
test_rnf1_bdd.py - Steps BDD para RNF1 (Eficiencia de Desempenho)
===================================================================
Constroi CycleResult e RNF1Result com valores controlados e valida
a avaliacao dos criterios de aceite pelo gerador de relatorio real.

Cenarios:
  @sucesso - P95 confortavel (80-90ms), 0 erros, variacao 6.25%
  @borda   - P95 exatamente 200ms (limiar, <= 200 deve passar)
  @falha   - Degradacao de 50% entre ciclos (CA3 reprova)

Executar:
    cd ponderada_3
    python -m pytest test_rnf1_bdd.py -v
"""

import os
import sys
from pathlib import Path

import pytest
from pytest_bdd import given, when, then, scenario, parsers

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

from src.rnf1.rnf1_executor import CycleResult, RNF1Result  # noqa: E402
from src.rnf1.rnf1_report import generate_report as rnf1_generate_report  # noqa: E402

FEATURE = str(Path(__file__).parent / "features" / "rnf1_performance.feature")


# =====================================================================
# Cenarios
# =====================================================================

@scenario(FEATURE, "Performance dentro do SLA com margem confortavel")
def test_rnf1_performance_sucesso():
    """@sucesso: P95 < 200ms, 0 erros 5xx, variacao < 10%."""


@scenario(FEATURE, "P95 no limite exato de 200ms ainda e aprovado")
def test_rnf1_limiar_borda():
    """@borda: P95 == 200ms e aceito (<=), variacao 0%."""


@scenario(FEATURE, "Degradacao de 50% entre ciclos reprova o requisito")
def test_rnf1_degradacao_falha():
    """@falha: variacao de 50% excede o limiar de 10% → CA3 falha."""


# =====================================================================
# Given — construcao de massa de dados controlada
# =====================================================================

@given(parsers.parse('ciclos de carga com latencias P95 "{p95_csv}" ms'))
def set_ciclos(ctx, p95_csv):
    """
    Constroi CycleResult reais (dataclass do executor) com P95 controlado.
    Massa de dados: cada ciclo tem 100 requisicoes, 0 erros, duracao 1s.
    """
    p95_list = [float(v.strip()) for v in p95_csv.split(",")]
    ctx["p95_list"] = p95_list
    ctx["cycles"] = [
        CycleResult(
            cycle=i + 1,
            total_requests=100,
            success=100,
            errors_5xx=0,
            p95_ms=p95,
            duration_s=1.0,
        )
        for i, p95 in enumerate(p95_list)
    ]


@given(parsers.parse("{n_errors:d} erros HTTP 5xx em {total:d} requisicoes totais"))
def set_erros(ctx, n_errors, total):
    """Define totais de erros e requisicoes para o resultado consolidado."""
    ctx["total_5xx"] = n_errors
    ctx["total_requests"] = total


# =====================================================================
# When — montagem do RNF1Result e geracao do relatorio
# =====================================================================

@when("o relatorio RNF1 e gerado a partir dos ciclos")
def gera_relatorio_rnf1(ctx):
    """
    Monta RNF1Result a partir dos ciclos controlados e chama o
    gerador de relatorio real (src/rnf1/rnf1_report.generate_report).
    """
    p95s = ctx["p95_list"]
    first, last = p95s[0], p95s[-1]
    variation = (
        round(abs(last - first) / first * 100, 2) if first > 0 else 0.0
    )

    result = RNF1Result(
        cycles=ctx["cycles"],
        total_requests=ctx["total_requests"],
        total_5xx=ctx["total_5xx"],
        p95_first_cycle=first,
        p95_last_cycle=last,
        variation_percent=variation,
        total_duration_s=len(ctx["cycles"]) * 1.0,
    )
    ctx["report"] = rnf1_generate_report(result)


# =====================================================================
# Then — asserts sobre criterios de aceite
# =====================================================================

def _ca(report, ca_id):
    """Busca criterio de aceite por ID."""
    for c in report.get("criteria", []):
        if c["id"] == ca_id:
            return c
    return None


@then("o criterio CA1 deve passar com todos P95 abaixo de 200ms")
def ca1_abaixo_200(ctx):
    ca = _ca(ctx["report"], "CA1")
    assert ca is not None, "CA1 ausente"
    assert ca["passed"] is True, f"CA1 deveria PASSAR: {ca['detail']}"


@then("o criterio CA1 deve passar com P95 igual ao limiar de 200ms")
def ca1_igual_limiar(ctx):
    """Boundary: P95 == 200ms deve passar (implementacao usa <=)."""
    ca = _ca(ctx["report"], "CA1")
    assert ca is not None, "CA1 ausente"
    assert ca["passed"] is True, (
        f"CA1 deveria PASSAR (200ms <= 200ms): {ca['detail']}"
    )


@then("o criterio CA2 deve passar com zero erros 5xx")
def ca2_zero_erros(ctx):
    ca = _ca(ctx["report"], "CA2")
    assert ca is not None, "CA2 ausente"
    assert ca["passed"] is True, f"CA2 deveria PASSAR: {ca['detail']}"
    assert ctx["report"]["total_5xx"] == 0, "Deveria ter 0 erros 5xx"


@then(parsers.parse("o criterio CA3 deve passar com variacao de {var}%"))
def ca3_passa(ctx, var):
    ca = _ca(ctx["report"], "CA3")
    assert ca is not None, "CA3 ausente"
    assert ca["passed"] is True, f"CA3 deveria PASSAR: {ca['detail']}"
    assert ctx["report"]["variation_percent"] == float(var), (
        f"Variacao esperada: {var}%, "
        f"obtida: {ctx['report']['variation_percent']}%"
    )


@then(parsers.parse("o criterio CA3 deve falhar com variacao de {var}%"))
def ca3_falha(ctx, var):
    ca = _ca(ctx["report"], "CA3")
    assert ca is not None, "CA3 ausente"
    assert ca["passed"] is False, f"CA3 deveria FALHAR: {ca['detail']}"
    assert ctx["report"]["variation_percent"] == float(var), (
        f"Variacao esperada: {var}%, "
        f"obtida: {ctx['report']['variation_percent']}%"
    )


@then("o resultado geral do RNF1 deve ser aprovado")
def rnf1_aprovado(ctx):
    assert ctx["report"]["passed"] is True, (
        f"RNF1 deveria ser APROVADO. "
        f"Criterios: {ctx['report'].get('criteria')}"
    )


@then("o resultado geral do RNF1 deve ser reprovado")
def rnf1_reprovado(ctx):
    assert ctx["report"]["passed"] is False, (
        f"RNF1 deveria ser REPROVADO. "
        f"Criterios: {ctx['report'].get('criteria')}"
    )
