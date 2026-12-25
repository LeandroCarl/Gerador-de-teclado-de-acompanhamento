import pytest

from src.arranger.drums import (
    BUMBO, CAIXA, CHIMBAL_FECHADO,
    gerar_batida_pop_compasso, gerar_faixa_bateria,
)
from src.arranger.rhythm import gerar_fill_in_agudo


@pytest.mark.parametrize("beats", [3, 4])
def test_bateria_gera_chimbal_em_colcheias(beats):
    eventos = gerar_batida_pop_compasso(0, bpm=120, beats_per_bar=beats)
    chimbal = [e for e in eventos if e["note"] == CHIMBAL_FECHADO]
    assert len(chimbal) == beats * 2


def test_bateria_3_4_tem_bumbo_no_primeiro_e_caixa_no_terceiro_tempo():
    eventos = gerar_batida_pop_compasso(0, bpm=120, beats_per_bar=3)
    bumbo = [e["start"] for e in eventos if e["note"] == BUMBO]
    caixa = [e["start"] for e in eventos if e["note"] == CAIXA]
    assert bumbo == [0.0]
    assert caixa == [1.0]


def test_bateria_4_4_tem_bumbo_nos_tempos_1_e_3_e_caixa_2_e_4():
    eventos = gerar_batida_pop_compasso(0, bpm=120, beats_per_bar=4)
    bumbo = [e["start"] for e in eventos if e["note"] == BUMBO]
    caixa = [e["start"] for e in eventos if e["note"] == CAIXA]
    assert bumbo == [0.0, 1.0]
    assert caixa == [0.5, 1.5]


def test_segundo_compasso_comeca_apos_duracao_do_primeiro():
    eventos = gerar_faixa_bateria(2, bpm=120, beats_per_bar=3)
    inicios = sorted({e["start"] for e in eventos})
    assert 1.5 in inicios


def test_fill_3_4_tem_acompanhamento_antes_do_fill():
    eventos = gerar_fill_in_agudo(
        t_start=0, duracao_seg=1.5, nota_baixo=36,
        voicing_md=[60, 64, 67], bpm=120
    )
    notas_fill = [e for e in eventos if e["velocity"] == 80]
    assert notas_fill
    assert min(e["start"] for e in notas_fill) >= 0.75


@pytest.mark.parametrize("beats", [2, 5, 7])
def test_bateria_rejeita_metricas_nao_suportadas(beats):
    with pytest.raises(ValueError):
        gerar_batida_pop_compasso(0, bpm=120, beats_per_bar=beats)
