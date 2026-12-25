"""Testes dos padrões de teclado em 3/4 e 6/8.

Execute a partir da raiz do projeto:
    pytest -q tests/test_rhythm_6_8.py

Antes de executar, copie este arquivo para tests/test_rhythm_6_8.py
no repositório e confirme que src/arranger/rhythm.py contém a versão
atualizada com o parâmetro compound.
"""

import sys
from pathlib import Path

import pytest

# Suporta as duas organizações mais comuns:
#   projeto/src/arranger/rhythm.py  -> import arranger.rhythm
#   projeto/src/arranger/rhythm.py com src como pacote -> src.arranger.rhythm
TEST_DIR = Path(__file__).resolve().parent
REPO_ROOT = TEST_DIR.parent
for candidate in (REPO_ROOT, REPO_ROOT / "src", TEST_DIR):
    candidate_str = str(candidate)
    if candidate_str not in sys.path:
        sys.path.insert(0, candidate_str)

try:
    from src.arranger.rhythm import (
        gerar_bloco_sustentado,
        gerar_pulso_colcheias,
    )
except ModuleNotFoundError as erro_src:
    try:
        from arranger.rhythm import (
            gerar_bloco_sustentado,
            gerar_pulso_colcheias,
        )
    except ModuleNotFoundError as erro_arranger:
        try:
            # Execução isolada: rhythm_atualizado.py ao lado deste teste.
            from rhythm_atualizado import (
                gerar_bloco_sustentado,
                gerar_pulso_colcheias,
            )
        except ModuleNotFoundError as erro_atualizado:
            raise ModuleNotFoundError(
                "Não foi possível importar o módulo de ritmo. Confira se "
                "existe src/arranger/rhythm.py ou src/arranger/ como pacote, "
                "ou coloque rhythm_atualizado.py junto deste teste. "
                f"Detalhes: {erro_src}; {erro_arranger}; {erro_atualizado}"
            ) from erro_atualizado


BPM = 120
DURACAO_COMPASSO = 1.5  # 3/4 e 6/8 têm a mesma duração nesta convenção de BPM.
NOTA_BAIXO = 36
VOICING = [60, 64, 67]


def eventos_da_mao_direita(eventos):
    """Seleciona eventos do voicing, excluindo a nota de baixo."""
    return [evento for evento in eventos if evento["note"] in VOICING]


def tempos_de_ataque(eventos):
    return [evento["start"] for evento in eventos]


def test_acompanhamento_sustentado_tem_ataques_diferentes_em_6_8():
    eventos_3_4 = gerar_bloco_sustentado(
        0.0, DURACAO_COMPASSO, NOTA_BAIXO, VOICING,
        bpm=BPM, compound=False,
    )
    eventos_6_8 = gerar_bloco_sustentado(
        0.0, DURACAO_COMPASSO, NOTA_BAIXO, VOICING,
        bpm=BPM, compound=True,
    )

    ataques_3_4 = sorted(set(tempos_de_ataque(eventos_da_mao_direita(eventos_3_4))))
    ataques_6_8 = sorted(set(tempos_de_ataque(eventos_da_mao_direita(eventos_6_8))))

    assert ataques_3_4 == pytest.approx([0.0, 1.0])
    assert ataques_6_8 == pytest.approx([0.0, 0.75])
    assert ataques_3_4 != ataques_6_8


def test_pulso_de_colcheias_agrupa_acentos_de_tres_em_tres_no_6_8():
    eventos_3_4 = gerar_pulso_colcheias(
        0.0, DURACAO_COMPASSO, NOTA_BAIXO, VOICING,
        bpm=BPM, compound=False,
    )
    eventos_6_8 = gerar_pulso_colcheias(
        0.0, DURACAO_COMPASSO, NOTA_BAIXO, VOICING,
        bpm=BPM, compound=True,
    )

    # Usa uma nota do acorde para observar um único ataque por colcheia.
    nota_referencia = VOICING[0]
    mao_3_4 = [e for e in eventos_3_4 if e["note"] == nota_referencia]
    mao_6_8 = [e for e in eventos_6_8 if e["note"] == nota_referencia]

    assert tempos_de_ataque(mao_3_4) == pytest.approx(
        [0.0, 0.25, 0.5, 0.75, 1.0, 1.25]
    )
    assert tempos_de_ataque(mao_6_8) == pytest.approx(
        [0.0, 0.25, 0.5, 0.75, 1.0, 1.25]
    )

    acentos_3_4 = [e["velocity"] for e in mao_3_4]
    acentos_6_8 = [e["velocity"] for e in mao_6_8]

    assert acentos_3_4 == [75, 60, 75, 60, 75, 60]
    assert acentos_6_8 == [75, 60, 60, 75, 60, 60]
    assert acentos_3_4 != acentos_6_8


def test_duracao_dos_eventos_de_colcheia_permanece_igual():
    """A mudança de métrica altera o agrupamento, não o tamanho da colcheia."""
    eventos = gerar_pulso_colcheias(
        0.0, DURACAO_COMPASSO, NOTA_BAIXO, VOICING,
        bpm=BPM, compound=True,
    )
    mao_direita = [e for e in eventos if e["note"] == VOICING[0]]

    assert all(e["duration"] == pytest.approx(0.2125) for e in mao_direita)
