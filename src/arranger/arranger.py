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
    estilo="pop",
):
    """Gera o arranjo MIDI usando acorde e proporção vocal por compasso.

    O DataFrame deve conter "tempo_inicio", "tempo_fim", "acorde" e
    "razao_cantada". "vocal_ativa" pode permanecer no DataFrame para a
    análise harmônica, mas não determina os estados rítmicos.
    O parâmetro estilo seleciona 'pop', 'bossa_nova' ou 'reggae'.
    O estilo seleciona a levada do teclado e o padrão correspondente de bateria.
    """
    if dataframe is None or not hasattr(dataframe, "columns"):
        raise TypeError("dataframe deve ser um pandas DataFrame.")

    colunas_necessarias = {
        "tempo_inicio", "tempo_fim", "acorde", "razao_cantada"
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
    if estilo not in ("pop", "bossa_nova", "reggae"):
        raise ValueError(
            "estilo deve ser 'pop', 'bossa_nova' ou 'reggae'."
        )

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

        razao_cantada = float(linha["razao_cantada"])
        if not np.isfinite(razao_cantada) or not 0.0 <= razao_cantada <= 1.0:
            raise ValueError(
                "razao_cantada deve estar entre 0 e 1 em todos os compassos."
            )

        eventos_compasso = gerar_padrao_por_estado(
            estado=None,
            t_start=t_ini,
            duracao_seg=duracao_compasso,
            nota_baixo=nota_baixo,
            voicing_md=melhor_voicing,
            bpm=bpm,
            compound=compound,
            estilo=estilo,
            meter=meter,
            razao_cantada=razao_cantada,
        )
        todos_eventos.extend(eventos_compasso)

        if incluir_bateria:
            eventos_bateria = gerar_batida_pop_compasso(
                bar_idx=0,
                bpm=bpm,
                meter=meter,
                estilo=estilo,
            )
            for evento in eventos_bateria:
                evento["start"] = round(evento["start"] + t_ini, 4)
            todos_eventos.extend(eventos_bateria)

    return sorted(todos_eventos, key=lambda evento: evento["start"])
