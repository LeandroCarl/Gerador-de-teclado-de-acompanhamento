"""
Padrões básicos de bateria General MIDI.

Canal 9 (zero-based / canal 10 em DAWs):
36 = Bumbo; 38 = Caixa; 42 = Chimbal fechado.
"""
CANAL_BATERIA = 9
BUMBO = 36
CAIXA = 38
CHIMBAL_FECHADO = 42
CHIMBAL_ABERTO = 46
CRASH = 49


def gerar_batida_pop_compasso(bar_idx, bpm=120, meter=None):
    """Gera um padrão básico em 3/4, 4/4 ou 6/8.

    4/4: bumbo nos tempos 1 e 3; caixa nos tempos 2 e 4.
    3/4: bumbo no tempo 1; caixa no tempo 3.
    6/8: bumbo na primeira colcheia; caixa na quarta (segundo pulso composto).
    """
    from src.arranger.meter import Meter

    if bpm <= 0:
        raise ValueError("BPM deve ser positivo.")
    if meter is None:
        meter = Meter(4, 4)
    elif not isinstance(meter, Meter):
        raise TypeError("meter deve ser uma instância de Meter.")

    assinatura = (meter.numerator, meter.denominator)
    if assinatura not in ((3, 4), (4, 4), (6, 8)):
        raise ValueError("A bateria suporta 3/4, 4/4 e 6/8.")

    seconds_per_beat = meter.beat_duration(bpm)
    bar_start = bar_idx * meter.bar_duration(bpm)
    dt_8th = seconds_per_beat / 2.0
    eighths_per_bar = round(meter.bar_duration(bpm) / dt_8th)

    if assinatura == (6, 8):
        bass_eighths, snare_eighths = (0,), (3,)
    elif assinatura == (3, 4):
        bass_eighths, snare_eighths = (0,), (4,)
    else:
        bass_eighths, snare_eighths = (0, 4), (2, 6)

    eventos = []
    for eighth in bass_eighths:
        eventos.append({
            "note": BUMBO,
            "start": round(bar_start + eighth * dt_8th, 4),
            "duration": round(seconds_per_beat * 0.9, 4),
            "velocity": 100,
            "channel": CANAL_BATERIA,
        })

    for eighth in snare_eighths:
        eventos.append({
            "note": CAIXA,
            "start": round(bar_start + eighth * dt_8th, 4),
            "duration": round(seconds_per_beat * 0.7, 4),
            "velocity": 95,
            "channel": CANAL_BATERIA,
        })

    for eighth in range(eighths_per_bar):
        beat_on = (eighth % 3 == 0) if assinatura == (6, 8) else (eighth % 2 == 0)
        eventos.append({
            "note": CHIMBAL_FECHADO,
            "start": round(bar_start + eighth * dt_8th, 4),
            "duration": round(dt_8th * 0.9, 4),
            "velocity": 80 if beat_on else 60,
            "channel": CANAL_BATERIA,
        })
    return eventos


def gerar_faixa_bateria(num_compassos, bpm=120, meter=None):
    """Gera a faixa inteira usando a métrica informada."""
    eventos = []
    for bar_idx in range(num_compassos):
        eventos.extend(
            gerar_batida_pop_compasso(
                bar_idx, bpm=bpm, meter=meter
            )
        )
    return eventos
