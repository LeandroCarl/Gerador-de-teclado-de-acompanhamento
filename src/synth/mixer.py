
"""
Mixagem do áudio vocal com o acompanhamento gerado pelo projeto.
"""

import numpy as np
import librosa


def mix_vocal_with_accompaniment(
    y_vocal,
    y_accompaniment,
    sr_vocal,
    sr_accompaniment,
    bpm,
    offset=0.0,
    vocal_gain=1.0,
    accompaniment_gain=1.0,
    normalize=True,
):
    """
    Mix vocal e acompanhamento, alinhando-os pelo OFFSET musical.

    Parameters
    ----------
    y_vocal : np.ndarray
        Áudio vocal mono.
    y_accompaniment : np.ndarray
        Áudio do acompanhamento mono, já renderizado pelo MIDI Renderer.
    sr_vocal : int
        Sample rate do áudio vocal.
    sr_accompaniment : int
        Sample rate do acompanhamento.
    bpm : float
        Andamento musical em batidas por minuto.
    offset : float, default=0.0
        Deslocamento do acompanhamento em batidas.
        Valores positivos atrasam o acompanhamento.
        Valores negativos antecipam o acompanhamento.
    vocal_gain : float, default=1.0
        Ganho aplicado ao vocal.
    accompaniment_gain : float, default=1.0
        Ganho aplicado ao acompanhamento.
    normalize : bool, default=True
        Se True, normaliza o pico do áudio final para 0.99.

    Returns
    -------
    np.ndarray
        Áudio final mixado, na frequência de amostragem
        do acompanhamento.
    """

    # Converter entradas para arrays float32
    y_vocal = np.asarray(y_vocal, dtype=np.float32)
    y_accompaniment = np.asarray(y_accompaniment, dtype=np.float32)

    # Validar os sinais
    if y_vocal.ndim != 1 or y_accompaniment.ndim != 1:
        raise ValueError("Os áudios vocal e acompanhamento devem ser mono.")

    if len(y_vocal) == 0 or len(y_accompaniment) == 0:
        raise ValueError("Os áudios não podem estar vazios.")

    if sr_vocal <= 0 or sr_accompaniment <= 0:
        raise ValueError("As frequências de amostragem devem ser positivas.")

    if not np.isfinite(bpm) or bpm <= 0:
        raise ValueError("O BPM deve ser um valor positivo e finito.")

    if not np.isfinite(offset):
        raise ValueError("O OFFSET deve ser um valor finito.")

    if not np.isfinite(vocal_gain) or not np.isfinite(accompaniment_gain):
        raise ValueError("Os ganhos devem ser valores finitos.")

    # A frequência de saída será a do acompanhamento
    sr = sr_accompaniment

    # Reamostrar o vocal, se necessário
    if sr_vocal != sr:
        y_vocal = librosa.resample(
            y_vocal,
            orig_sr=sr_vocal,
            target_sr=sr,
        )

    # Converter OFFSET de batidas para amostras
    offset_seconds = offset * (60.0 / bpm)
    offset_samples = round(offset_seconds * sr)

    # Definir o posicionamento dos sinais
    if offset_samples >= 0:
        vocal_start = 0
        accompaniment_start = offset_samples
    else:
        vocal_start = -offset_samples
        accompaniment_start = 0

    # Determinar o tamanho necessário para a mixagem
    vocal_end = vocal_start + len(y_vocal)
    accompaniment_end = accompaniment_start + len(y_accompaniment)

    tamanho_max = max(vocal_end, accompaniment_end)

    # Criar os sinais alinhados
    audio_vocal = np.zeros(tamanho_max, dtype=np.float32)
    audio_accompaniment = np.zeros(tamanho_max, dtype=np.float32)

    audio_vocal[vocal_start:vocal_end] = y_vocal * vocal_gain

    audio_accompaniment[
        accompaniment_start:accompaniment_end
    ] = y_accompaniment * accompaniment_gain

    # Mixar os sinais
    audio_mix = audio_vocal + audio_accompaniment

    # Normalizar o áudio final
    if normalize:
        pico = np.max(np.abs(audio_mix))

        if pico > 0:
            audio_mix *= 0.99 / pico

    return audio_mix
