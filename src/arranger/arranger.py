import numpy as np

from src.arranger.drums import gerar_batida_pop_compasso
from src.arranger.meter import Meter
from src.arranger.rhythm import gerar_padrao_por_estado
from src.arranger.voicing import (
    generate_midi_inversions,
    select_best_voicing,
)
from src.harmony.harmony import NOTE_NAMES, generate_harmonic_field


def arrange_chord_sequence(
    dataframe,
    tom_raiz,
    bpm=120,
    limite_fill_sec=2.0,
    incluir_bateria=True,
    meter=Meter(4, 4),
):
    """Gera o arranjo MIDI usando um acorde por linha do DataFrame.

    O DataFrame deve conter as colunas "tempo_inicio", "tempo_fim",
    "vocal_ativa" e "acorde". Cada linha representa um compasso.
    A bateria oferece padrões básicos em 3/4, 4/4 e 6/8.
    """
    if dataframe is None or not hasattr(dataframe, "columns"):
        raise TypeError("dataframe deve ser um pandas DataFrame.")

    colunas_necessarias = {
        "tempo_inicio", "tempo_fim", "vocal_ativa", "acorde"
    }
    colunas_ausentes = colunas_necessarias.difference(dataframe.columns)
    if colunas_ausentes:
        raise ValueError(
            "Colunas ausentes no DataFrame: "
            + ", ".join(sorted(colunas_ausentes))
        )

    if bpm <= 0:
        raise ValueError("bpm deve ser maior que zero.")
    if not isinstance(meter, Meter):
        raise TypeError("meter deve ser uma instância de Meter.")

    assinatura = (meter.numerator, meter.denominator)
    if assinatura not in ((3, 4), (4, 4), (6, 8)):
        raise ValueError("Métricas suportadas: 3/4, 4/4 e 6/8.")
    compound = assinatura == (6, 8)

    dados = dataframe.copy()
    if "unidade" in dados.columns:
        dados = dados.sort_values("unidade", kind="stable")

    if dados["acorde"].isna().any():
        raise ValueError(
            "A coluna 'acorde' contém compassos sem acorde sugerido. "
            "Verifique se há atividade vocal suficiente para a análise harmônica."
        )

    campo_harmonico = generate_harmonic_field(tom_raiz)
    todos_eventos = []
    voicing_anterior = None
    tempo_silencio_acumulado = 0.0

    for _, linha in dados.iterrows():
        nome_acorde = linha["acorde"]
        t_ini = float(linha["tempo_inicio"])
        t_fim = float(linha["tempo_fim"])
        duracao_compasso = t_fim - t_ini

        if duracao_compasso <= 0:
            raise ValueError(
                f"Intervalo inválido no compasso: {t_ini} a {t_fim}."
            )

        info_acorde = campo_harmonico[nome_acorde]
        notas_indices = [NOTE_NAMES.index(n) for n in info_acorde["notas"]]
        nota_baixo = notas_indices[0] + 36

        candidatos = generate_midi_inversions(notas_indices)
        melhor_voicing = select_best_voicing(voicing_anterior, candidatos)
        voicing_anterior = melhor_voicing

        voz_ativa = bool(linha["vocal_ativa"])
        if voz_ativa:
            tempo_silencio_acumulado = 0.0
            estado_atual = 0
        else:
            tempo_silencio_acumulado += duracao_compasso
            estado_atual = 3 if tempo_silencio_acumulado <= limite_fill_sec else 2

        eventos_compasso = gerar_padrao_por_estado(
            estado=estado_atual,
            t_start=t_ini,
            duracao_seg=duracao_compasso,
            nota_baixo=nota_baixo,
            voicing_md=melhor_voicing,
            bpm=bpm,
            compound=compound,
        )
        todos_eventos.extend(eventos_compasso)

        if incluir_bateria:
            eventos_bateria = gerar_batida_pop_compasso(
                bar_idx=0,
                bpm=bpm,
                meter=meter,
            )
            for evento in eventos_bateria:
                evento["start"] = round(evento["start"] + t_ini, 4)
            todos_eventos.extend(eventos_bateria)

    return sorted(todos_eventos, key=lambda evento: evento["start"])
