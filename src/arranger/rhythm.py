import numpy as np


def _estado_por_razao_cantada(razao_cantada):
    """Mapeia proporção vocal para densidade: pouca voz = mais preenchimento."""
    if not np.isscalar(razao_cantada) or not np.isfinite(razao_cantada):
        raise ValueError("razao_cantada deve ser um número finito entre 0 e 1.")
    if not 0 <= razao_cantada <= 1:
        raise ValueError("razao_cantada deve estar entre 0 e 1.")

    if razao_cantada < 0.25:
        return 3
    if razao_cantada < 0.50:
        return 2
    if razao_cantada < 0.75:
        return 1
    return 0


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


def _evento(note, start, duration, velocity):
    return {
        "note": int(note),
        "start": round(start, 4),
        "duration": round(max(duration, 0.05), 4),
        "velocity": int(velocity),
        "channel": 0,
    }


def gerar_bossa_nova(t_start, duracao_seg, nota_baixo, voicing_md,
                     bpm=120, estado=0, compound=False, meter=None):
    """Levada de bossa nova com baixo alternado e acordes sincopados.

    Em 4/4, o motivo principal de acordes é ataque nos tempos 1 e 2,
    seguido de ataque no contratempo do tempo 3. O baixo alterna
    fundamental e quinta nos tempos 1 e 3.

    Em 3/4 e 6/8, o motivo é adaptado à duração da métrica, sem deixar
    eventos ultrapassarem o compasso recebido.
    """
    from src.arranger.meter import Meter

    if bpm <= 0:
        raise ValueError("BPM deve ser positivo.")
    if meter is None:
        meter = Meter(4, 4)
    elif not isinstance(meter, Meter):
        raise TypeError("meter deve ser uma instância de Meter.")

    assinatura = (meter.numerator, meter.denominator)
    padroes = {
        # Posições em unidades de semínima.
        (4, 4): ((0.0, 2.0), (0.0, 1.0, 2.5)),
        (3, 4): ((0.0, 1.5), (0.0, 1.0, 2.5)),
        (6, 8): ((0.0, 1.5), (0.0, 1.0, 2.5)),
    }
    if assinatura not in padroes:
        raise ValueError("Bossa nova suporta 3/4, 4/4 e 6/8.")

    posicoes_baixo, motivo_acordes = padroes[assinatura]
    # Estados mais densos acrescentam ataques ao motivo, sem transformar
    # a levada em um padrão contínuo de colcheias.
    complementos = {
        0: (),
        1: (3.5,) if assinatura == (4, 4) else (),
        2: (3.5,) if assinatura == (4, 4) else (1.5,),
        3: (0.5, 3.5) if assinatura == (4, 4) else (0.5, 1.5),
    }
    posicoes_acorde = tuple(sorted(set(
        motivo_acordes + complementos.get(int(estado), ())
    )))

    beat_sec = 60.0 / bpm
    fim = t_start + duracao_seg
    eventos = []

    for indice, pos in enumerate(posicoes_baixo):
        inicio = t_start + pos * beat_sec
        if inicio >= fim:
            continue
        nota = nota_baixo if indice % 2 == 0 else nota_baixo + 7
        dur = min(beat_sec * 0.85, fim - inicio)
        eventos.append(_evento(
            nota, inicio, dur, 66 if estado == 0 else 74
        ))

    velocidade_acorde = (52, 58, 62, 66)[max(0, min(int(estado), 3))]
    duracao_acorde = beat_sec * (0.32 if estado < 3 else 0.25)
    for pos in posicoes_acorde:
        inicio = t_start + pos * beat_sec
        if inicio >= fim:
            continue
        dur = min(duracao_acorde, fim - inicio)
        for note in voicing_md:
            eventos.append(_evento(
                note, inicio, dur, velocidade_acorde
            ))

    return eventos


def gerar_reggae(t_start, duracao_seg, nota_baixo, voicing_md,
                  bpm=120, estado=0, compound=False, meter=None):
    """Levada reggae com baixo espaçado e acordes curtos nos contratempos.

    4/4: baixo no início do compasso; acordes nas quatro colcheias fracas.
    3/4: baixo no início; acordes nas três colcheias fracas.
    6/8: baixo no início de cada grupo de três colcheias; acordes nas
    colcheias 3 e 6 (última subdivisão de cada grupo).
    """
    from src.arranger.meter import Meter

    if bpm <= 0:
        raise ValueError("BPM deve ser positivo.")
    if meter is None:
        meter = Meter(4, 4)
    elif not isinstance(meter, Meter):
        raise TypeError("meter deve ser uma instância de Meter.")

    assinatura = (meter.numerator, meter.denominator)
    padroes = {
        (4, 4): ((0,), (1, 3, 5, 7)),
        (3, 4): ((0,), (1, 3, 5)),
        (6, 8): ((0, 3), (2, 5)),
    }
    if assinatura not in padroes:
        raise ValueError("Reggae suporta 3/4, 4/4 e 6/8.")

    posicoes_baixo, posicoes_acorde = padroes[assinatura]
    beat_sec = 60.0 / bpm
    eighth = beat_sec / 2.0
    fim = t_start + duracao_seg
    eventos = []

    # A distribuição rítmica permanece estável em todos os estados.
    vel_baixo = 75 if estado in (0, 1) else 82
    vel_acorde = (56, 62, 68, 72)[max(0, min(int(estado), 3))]

    for indice, pos in enumerate(posicoes_baixo):
        inicio = t_start + pos * eighth
        if inicio >= fim:
            continue
        nota = nota_baixo if indice % 2 == 0 else nota_baixo + 7
        duracao_baixo = beat_sec * (1.25 if assinatura == (6, 8) else 0.8)
        eventos.append(_evento(
            nota, inicio, min(duracao_baixo, fim - inicio), vel_baixo
        ))

    duracao_acorde = eighth * 0.45
    for pos in posicoes_acorde:
        inicio = t_start + pos * eighth
        if inicio >= fim:
            continue
        for note in voicing_md:
            eventos.append(_evento(
                note, inicio, min(duracao_acorde, fim - inicio), vel_acorde
            ))

    return eventos


def gerar_padrao_por_estado(estado, t_start, duracao_seg, nota_baixo,
                            voicing_md, bpm=120, compound=False, estilo="pop",
                            meter=None, razao_cantada=None):
    """Seleciona o padrão pelo gênero e pela proporção cantada.

    razao_cantada, quando informada, substitui a seleção externa de estado.
    estado permanece disponível para compatibilidade com chamadas antigas.
    """
    if razao_cantada is not None:
        estado = _estado_por_razao_cantada(razao_cantada)
    elif estado is None:
        raise ValueError("Informe razao_cantada ou um estado válido.")

    if estilo == "bossa_nova":
        return gerar_bossa_nova(
            t_start, duracao_seg, nota_baixo, voicing_md,
            bpm=bpm, estado=estado, compound=compound, meter=meter
        )
    if estilo == "reggae":
        return gerar_reggae(
            t_start, duracao_seg, nota_baixo, voicing_md,
            bpm=bpm, estado=estado, compound=compound, meter=meter
        )
    if estilo != "pop":
        raise ValueError("estilo deve ser 'pop', 'bossa_nova' ou 'reggae'.")

    mapa_estados = {
        0: gerar_bloco_sustentado,
        1: gerar_pulso_colcheias,
        2: gerar_arpejo_ascendente,
        3: gerar_fill_in_agudo,
    }
    funcao_geradora = mapa_estados.get(estado, gerar_bloco_sustentado)
    return funcao_geradora(
        t_start, duracao_seg, nota_baixo, voicing_md, bpm,
        compound=compound
    )
