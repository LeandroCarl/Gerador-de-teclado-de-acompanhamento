"""Abstração de métrica para os geradores de acompanhamento.

O BPM é interpretado como pulsos de semínima. Nesta primeira etapa, o
arranger integra compassos de denominador 4 (3/4, 4/4 etc.).
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Meter:
    numerator: int = 4
    denominator: int = 4

    def __post_init__(self):
        if self.numerator <= 0:
            raise ValueError("O numerador do compasso deve ser positivo.")
        if self.denominator not in (2, 4, 8, 16):
            raise ValueError("Denominador deve ser 2, 4, 8 ou 16.")

    @property
    def quarter_notes_per_bar(self):
        return self.numerator * 4.0 / self.denominator

    def beat_duration(self, bpm):
        if bpm <= 0:
            raise ValueError("BPM deve ser positivo.")
        return 60.0 / bpm

    def bar_duration(self, bpm):
        return self.quarter_notes_per_bar * self.beat_duration(bpm)


def resolve_meter(beats_per_bar=4, time_signature=None):
    """Resolve a métrica, mantendo compatibilidade com beats_per_bar."""
    if time_signature is None:
        meter = Meter(int(beats_per_bar), 4)
    else:
        if not isinstance(time_signature, (tuple, list)) or len(time_signature) != 2:
            raise ValueError("time_signature deve ser uma tupla (numerador, denominador).")
        meter = Meter(int(time_signature[0]), int(time_signature[1]))

    if meter.denominator != 4:
        raise ValueError(
            "Nesta versão, os padrões integrados ao arranger suportam "
            "compassos com denominador 4 (por exemplo, 3/4 e 4/4)."
        )
    return meter
