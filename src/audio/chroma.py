import numpy as np
import pandas as pd

from src.arranger.meter import Meter
from src.harmony.harmony import NOTE_NAMES, get_scale_notes


def extract_chroma(
    time,
    frequency,
    confidence,
    bpm,
    tom,
    conf_thresh=0,
    offset=0.0,
    quantizar_para_tom=False,
    min_voiced_ratio=0.15,
    meter=Meter(4, 4),
):
    """Extrai o Chroma e identifica a atividade vocal por compasso.

    Cada linha do DataFrame corresponde a um compasso e inclui:
        - "unidade": índice global da unidade (1-based)
        - "compasso": número do compasso (1-based)
        - "tempo_inicio": início do compasso em segundos
        - "tempo_fim": fim do compasso em segundos
        - "chroma": vetor de 12 posições com as proporções das notas
        - "nota_dominante": nota predominante ou None se não houver voz ativa
        - "vocal_ativa": indica se há atividade vocal suficiente no compasso

    Parâmetros temporais:
        bpm: pulsos de semínima por minuto.
        meter: instância de Meter que determina a duração do compasso.
        offset: deslocamento inicial expresso em pulsos de semínima.

    A duração do compasso é calculada por Meter.bar_duration(bpm).
    """
    if not np.isscalar(bpm) or not np.isfinite(bpm) or bpm <= 0:
        raise ValueError("bpm deve ser um número finito maior que zero.")

    if not isinstance(meter, Meter):
        raise TypeError("meter deve ser uma instância de Meter.")

    if not np.isscalar(offset) or not np.isfinite(offset):
        raise ValueError("offset deve ser um número finito.")

    if (
        not np.isscalar(conf_thresh)
        or not np.isfinite(conf_thresh)
        or conf_thresh < 0
    ):
        raise ValueError("conf_thresh deve ser finito e não negativo.")

    if (
        not np.isscalar(min_voiced_ratio)
        or not np.isfinite(min_voiced_ratio)
        or not 0 <= min_voiced_ratio <= 1
    ):
        raise ValueError("min_voiced_ratio deve estar entre 0 e 1.")

    if not isinstance(quantizar_para_tom, (bool, np.bool_)):
        raise ValueError("quantizar_para_tom deve ser booleano.")

    time = np.asarray(time, dtype=float)
    frequency = np.asarray(frequency, dtype=float)
    confidence = np.asarray(confidence, dtype=float)

    if time.ndim != 1 or frequency.ndim != 1 or confidence.ndim != 1:
        raise ValueError("time, frequency e confidence devem ser vetores 1D.")

    if not (len(time) == len(frequency) == len(confidence)):
        raise ValueError("time, frequency e confidence devem ter o mesmo tamanho.")

    if len(time) == 0:
        raise ValueError("Os vetores de entrada não podem estar vazios.")

    if not np.all(np.isfinite(time)):
        raise ValueError("time contém valores não finitos.")

    if not np.all(np.diff(time) > 0):
        raise ValueError("time deve ser estritamente crescente.")

    if np.any(frequency < 0):
        raise ValueError("frequency não pode conter valores negativos.")

    if np.any(confidence[np.isfinite(confidence)] < 0):
        raise ValueError("confidence não pode conter valores negativos.")

    seconds_per_beat = meter.beat_duration(bpm)
    seconds_per_bar = meter.bar_duration(bpm)
    t_anacruse = offset * seconds_per_beat

    tonica_idx, indices_escala = get_scale_notes(tom)
    if not 0 <= tonica_idx < 12:
        raise ValueError("A tônica retornada por get_scale_notes é inválida.")

    total_duration = time[-1] - time[0]
    time_relativo = time - time[0]
    total_unidades = int(
        np.ceil((total_duration - t_anacruse) / seconds_per_bar)
    )

    if total_unidades <= 0:
        raise ValueError(
            "O trecho de áudio não contém compassos após a aplicação do offset."
        )

    unidades = []
    for uidx in range(total_unidades):
        t_start = t_anacruse + uidx * seconds_per_bar
        t_end = t_start + seconds_per_bar
        mask_unidade = (time_relativo >= t_start) & (time_relativo < t_end)

        freqs_u = frequency[mask_unidade]
        confs_u = confidence[mask_unidade]
        frames_com_voz = (
            np.isfinite(freqs_u)
            & np.isfinite(confs_u)
            & (freqs_u > 0)
            & (confs_u >= conf_thresh)
        )

        total_frames = len(freqs_u)
        razao_cantada = (
            np.sum(frames_com_voz) / total_frames if total_frames else 0.0
        )
        vocal_ativa = razao_cantada >= min_voiced_ratio

        chroma_vector = np.zeros(12, dtype=float)
        nota_dominante = None

        if vocal_ativa:
            valid_freqs = freqs_u[frames_com_voz]
            raw_midis = 69 + 12 * np.log2(valid_freqs / 440.0)

            for midi in raw_midis:
                pitch_class = int(np.round(midi)) % 12
                if not quantizar_para_tom or pitch_class in indices_escala:
                    chroma_vector[pitch_class] += 1

            soma = chroma_vector.sum()
            if soma > 0:
                chroma_vector /= soma
                nota_dominante = NOTE_NAMES[np.argmax(chroma_vector)]
            else:
                vocal_ativa = False

        unidades.append({
            "unidade": uidx + 1,
            "compasso": uidx + 1,
            "tempo_inicio": round(t_start, 2),
            "tempo_fim": round(t_end, 2),
            "chroma": chroma_vector,
            "nota_dominante": nota_dominante,
            "vocal_ativa": vocal_ativa,
        })

    return pd.DataFrame(unidades)
