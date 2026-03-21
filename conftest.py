"""
conftest.py - Fixtures compartilhadas para testes BDD (Ponderada 3)
====================================================================
Fornece o contexto mutavel (ctx) usado por todos os steps para
compartilhar estado entre Given → When → Then de cada cenario.
"""

import pytest
from unittest.mock import MagicMock


@pytest.fixture
def ctx():
    """
    Dicionario mutavel com MagicMock pre-inicializado.
    Cada cenario recebe uma instancia nova (isolamento entre testes).
    """
    return {"client": MagicMock()}
