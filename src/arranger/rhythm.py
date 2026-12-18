import numpy as np


def gerar_bloco_sustentado(t_start, duracao_seg, nota_baixo, voicing_md, bpm=120, compound=False):
    """Estado 0: Baixa densidade.

    Notas longas dão espaço à voz. O baixo sustenta o segmento inteiro; a
    mão direita ataca a cada 2 tempos dentro do segmento.
    """
    seconds_per_beat = 60.0 / bpm
    n_beats = max(1, round(duracao_seg / seconds_per_beat))

    eventos = []
    eventos.append({
        "note": int(nota_baixo),
        "start": round(t_start, 4),
        "duration": round(duracao_seg * 0.95, 4),
        "velocity": 70,
        "channel": 0,
    })

    intervalo_ataque = 1.5 if compound else 2.0
    beat = 0.0
    while beat < n_beats:
        t_inicio = t_start + beat * seconds_per_beat
        tempo_restante = (t_start + duracao_seg) - t_inicio
        duracao_evento = min(seconds_per_beat * 1.8, tempo_restante)
        for note in voicing_md:
            eventos.append({
                "note": int(note),
                "start": round(t_inicio, 4),
                "duration": round(max(duracao_evento, 0.05), 4),
                "velocity": 65,
                "channel": 0,
            })
        beat += intervalo_ataque
    return eventos


def gerar_pulso_colcheias(t_start, duracao_seg, nota_baixo, voicing_md, bpm=120, compound=False):
    """Estado 1: Densidade média. Acordes em colcheias."""
    seconds_per_beat = 60.0 / bpm
    dt_8th = seconds_per_beat / 2
    n_beats = max(1, round(duracao_seg / seconds_per_beat))

    eventos = []
    intervalo_baixo = 1.5 if compound else 2.0
    beat = 0.0
    while beat < n_beats:
        t_inicio = t_start + beat * seconds_per_beat
        tempo_restante = (t_start + duracao_seg) - t_inicio
        eventos.append({
            "note": int(nota_baixo),
            "start": round(t_inicio, 4),
            "duration": round(max(min(seconds_per_beat * 1.8, tempo_restante), 0.05), 4),
            "velocity": 80,
            "channel": 0,
        })
        beat += intervalo_baixo

    num_colcheias = max(1, round(duracao_seg / dt_8th))
    for colcheia in range(num_colcheias):
        t_inicio = t_start + colcheia * dt_8th
        vel = (75 if colcheia % 3 == 0 else 60) if compound else (75 if colcheia % 2 == 0 else 60)
        for note in voicing_md:
            eventos.append({
                "note": int(note),
                "start": round(t_inicio, 4),
                "duration": round(dt_8th * 0.85, 4),
                "velocity": vel,
                "channel": 0,
            })
    return eventos


def gerar_arpejo_ascendente(t_start, duracao_seg, nota_baixo, voicing_md, bpm=120, compound=False):
    """Estado 2: Densidade média/alta. Arpejo contínuo pelo segmento."""
    seconds_per_beat = 60.0 / bpm
    dt_8th = seconds_per_beat / 2

    eventos = [{
        "note": int(nota_baixo),
        "start": round(t_start, 4),
        "duration": round(duracao_seg * 0.9, 4),
        "velocity": 75,
        "channel": 0,
    }]

    num_notas = len(voicing_md)
    num_colcheias = max(1, round(duracao_seg / dt_8th))
    for colcheia in range(num_colcheias):
        t_inicio = t_start + colcheia * dt_8th
        idx_nota = colcheia % num_notas
        eventos.append({
            "note": int(voicing_md[idx_nota]),
            "start": round(t_inicio, 4),
            "duration": round(dt_8th * 0.9, 4),
            "velocity": 70,
            "channel": 0,
        })
    return eventos


def gerar_fill_in_agudo(t_start, duracao_seg, nota_baixo, voicing_md, bpm=120, compound=False):
    """Estado 3: Alta densidade (preenchimento).

    A partir de três tempos, divide o segmento em acompanhamento e fill.
    Isso permite que um compasso 3/4 tenha preparação antes do preenchimento.
    """
    seconds_per_beat = 60.0 / bpm
    dt_16th = seconds_per_beat / 4
    n_beats = duracao_seg / seconds_per_beat

    eventos = []
    voicing_agudo = [n + 12 for n in voicing_md]

    if n_beats >= 3:
        metade_seg = duracao_seg / 2
        eventos.append({
            "note": int(nota_baixo),
            "start": round(t_start, 4),
            "duration": round(metade_seg, 4),
            "velocity": 85,
            "channel": 0,
        })

        pontos_acorde = [0.0] if metade_seg < seconds_per_beat * 1.5 else [0.0, seconds_per_beat]
        for offset in pontos_acorde:
            t_inicio = t_start + offset
            for note in voicing_md:
                eventos.append({
                    "note": int(note),
                    "start": round(t_inicio, 4),
                    "duration": round(seconds_per_beat * 0.8, 4),
                    "velocity": 70,
                    "channel": 0,
                })

        t_fill_start = t_start + metade_seg
        duracao_fill = duracao_seg - metade_seg
    else:
        t_fill_start = t_start
        duracao_fill = duracao_seg

    num_steps = max(1, round(duracao_fill / dt_16th))
    for step in range(num_steps):
        t_inicio = t_fill_start + step * dt_16th
        idx_nota = step % len(voicing_agudo)
        eventos.append({
            "note": int(voicing_agudo[idx_nota]),
            "start": round(t_inicio, 4),
            "duration": round(dt_16th * 0.85, 4),
            "velocity": 80,
            "channel": 0,
        })
    return eventos


def gerar_padrao_por_estado(estado, t_start, duracao_seg, nota_baixo, voicing_md, bpm=120, compound=False):
    """Mapeia o estado atual para a função rítmica do segmento."""
    mapa_estados = {
        0: gerar_bloco_sustentado,
        1: gerar_pulso_colcheias,
        2: gerar_arpejo_ascendente,
        3: gerar_fill_in_agudo,
    }
    funcao_geradora = mapa_estados.get(estado, gerar_bloco_sustentado)
    return funcao_geradora(t_start, duracao_seg, nota_baixo, voicing_md, bpm, compound=compound)
