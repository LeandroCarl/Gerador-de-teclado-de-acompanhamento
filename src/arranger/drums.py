"""
Padrões básicos de bateria General MIDI.

Canal 9 (zero-based / canal 10 em DAWs):
36 = Bumbo; 38 = Caixa; 42 = Chimbal fechado.
"""
CANAL_BATERIA = 9
BUMBO = 36
CAIXA = 38
CAIXA_LATERAL = 37
CHIMBAL_FECHADO = 42
CHIMBAL_ABERTO = 46
CRASH = 49


def gerar_batida_pop_compasso(bar_idx, bpm=120, meter=None, estilo="pop"):
    """Gera bateria pop, bossa nova ou reggae para um compasso.

    A posição dos eventos é calculada a partir de Meter. Para bossa nova,
    usa bumbo discreto, caixa leve e chimbal regular. Para reggae, usa
    o one-drop em 4/4 e acentos equivalentes em 3/4 e 6/8.
    """
    from src.arranger.meter import Meter

    if bpm <= 0:
        raise ValueError("BPM deve ser positivo.")
    if meter is None:
        meter = Meter(4, 4)
    elif not isinstance(meter, Meter):
        raise TypeError("meter deve ser uma instância de Meter.")
    if estilo not in ("pop", "bossa_nova", "reggae"):
        raise ValueError("estilo deve ser 'pop', 'bossa_nova' ou 'reggae'.")

    assinatura = (meter.numerator, meter.denominator)
    if assinatura not in ((3, 4), (4, 4), (6, 8)):
        raise ValueError("A bateria suporta 3/4, 4/4 e 6/8.")

    seconds_per_beat = meter.beat_duration(bpm)
    bar_start = bar_idx * meter.bar_duration(bpm)
    dt_8th = seconds_per_beat / 2.0
    eighths_per_bar = round(meter.bar_duration(bpm) / dt_8th)

    if estilo == "pop":
        if assinatura == (6, 8):
            bass_eighths, snare_eighths = (0,), (3,)
        elif assinatura == (3, 4):
            bass_eighths, snare_eighths = (0,), (4,)
        else:
            bass_eighths, snare_eighths = (0, 4), (2, 6)
        hat_positions = tuple(range(eighths_per_bar))
        hat_accent = lambda eighth: (
            eighth % 3 == 0 if assinatura == (6, 8)
            else eighth % 2 == 0
        )
        bass_velocity, snare_velocity, hat_velocity = 100, 95, (80, 60)

    elif estilo == "bossa_nova":
        # Bumbo discreto nos pulsos principais e caixa lateral nos
        # contratempos/acompanhamento, com chimbal leve em colcheias.
        if assinatura == (6, 8):
            bass_eighths, snare_eighths = (0, 3), (2, 5)
        elif assinatura == (3, 4):
            bass_eighths, snare_eighths = (0, 2, 4), (1, 3, 5)
        else:
            bass_eighths, snare_eighths = (0, 4), (2, 6)
        hat_positions = tuple(range(eighths_per_bar))
        hat_accent = lambda eighth: eighth % 2 == 0
        bass_velocity, snare_velocity, hat_velocity = 72, 45, (54, 38)

    else:  # reggae
        if assinatura == (6, 8):
            # Acento conjunto no início do segundo grupo composto.
            bass_eighths, snare_eighths = (3,), (3,)
        elif assinatura == (3, 4):
            # Acento conjunto no terceiro tempo.
            bass_eighths, snare_eighths = (4,), (4,)
        else:
            # One-drop: bumbo e caixa juntos no terceiro tempo.
            bass_eighths, snare_eighths = (4,), (4,)
        hat_positions = tuple(range(1, eighths_per_bar, 2))
        hat_accent = lambda eighth: True
        bass_velocity, snare_velocity, hat_velocity = 78, 74, (58, 58)

    eventos = []
    for eighth in bass_eighths:
        eventos.append({
            "note": BUMBO,
            "start": round(bar_start + eighth * dt_8th, 4),
            "duration": round(seconds_per_beat * 0.45, 4),
            "velocity": bass_velocity,
            "channel": CANAL_BATERIA,
        })

    for eighth in snare_eighths:
        eventos.append({
            "note": CAIXA_LATERAL if estilo == "bossa_nova" else CAIXA,
            "start": round(bar_start + eighth * dt_8th, 4),
            "duration": round(seconds_per_beat * 0.4, 4),
            "velocity": snare_velocity,
            "channel": CANAL_BATERIA,
        })

    for eighth in hat_positions:
        acentuado = hat_accent(eighth)
        eventos.append({
            "note": CHIMBAL_FECHADO,
            "start": round(bar_start + eighth * dt_8th, 4),
            "duration": round(dt_8th * 0.75, 4),
            "velocity": hat_velocity[0] if acentuado else hat_velocity[1],
            "channel": CANAL_BATERIA,
        })
    return eventos


def gerar_faixa_bateria(num_compassos, bpm=120, meter=None, estilo="pop"):
    """Gera a faixa inteira usando a métrica e o estilo informados."""
    eventos = []
    for bar_idx in range(num_compassos):
        eventos.extend(
            gerar_batida_pop_compasso(
                bar_idx, bpm=bpm, meter=meter, estilo=estilo
            )
        )
    return eventos
