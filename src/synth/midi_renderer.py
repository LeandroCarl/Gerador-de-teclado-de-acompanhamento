import pretty_midi
import soundfile as sf
import numpy as np

CANAL_BATERIA = 9  # precisa bater com o valor usado em drums.py


def export_events_to_midi(
    eventos_midi, caminho_arquivo="output.mid", program_instrument=0
):
    """Converte eventos do projeto em um objeto PrettyMIDI e arquivo MIDI."""
    pm = pretty_midi.PrettyMIDI()
    eventos_por_canal = {}

    for ev in eventos_midi:
        canal = ev.get("channel", 0)
        eventos_por_canal.setdefault(canal, []).append(ev)

    for canal, eventos_canal in eventos_por_canal.items():
        eh_bateria = canal == CANAL_BATERIA
        instrumento = pretty_midi.Instrument(
            program=0 if eh_bateria else program_instrument,
            is_drum=eh_bateria,
            name="Bateria" if eh_bateria else "Teclado",
        )

        for ev in eventos_canal:
            instrumento.notes.append(
                pretty_midi.Note(
                    velocity=int(ev["velocity"]),
                    pitch=int(ev["note"]),
                    start=float(ev["start"]),
                    end=float(ev["start"] + ev["duration"]),
                )
            )

        pm.instruments.append(instrumento)

    pm.write(caminho_arquivo)
    return pm


def _envelope_exponencial(n_samples, fs, decaimento=30.0):
    t = np.arange(n_samples) / fs
    return np.exp(-decaimento * t)


def _sintetizar_bumbo(duracao, fs):
    """Tom grave com glide descendente e decaimento rápido."""
    n = int(duracao * fs)
    t = np.arange(n) / fs
    freq_inicial, freq_final = 150.0, 50.0
    freq = freq_final + (freq_inicial - freq_final) * np.exp(-t * 40)
    fase = 2 * np.pi * np.cumsum(freq) / fs
    onda = np.sin(fase)
    onda *= _envelope_exponencial(n, fs, decaimento=18.0)
    return onda


def _sintetizar_ruido(duracao, fs, decaimento=35.0, passa_alta=False):
    """Ruído com decaimento, usado na caixa e nos chimbais."""
    n = int(duracao * fs)
    ruido = np.random.uniform(-1, 1, n)

    if passa_alta:
        ruido = np.diff(ruido, prepend=0.0)

    ruido *= _envelope_exponencial(n, fs, decaimento=decaimento)
    return ruido


# Nota General MIDI -> gerador de áudio (duração do hit, sample rate).
MAPA_PERCUSSAO = {
    36: lambda dur, fs: _sintetizar_bumbo(dur, fs),  # Bumbo
    38: lambda dur, fs: _sintetizar_ruido(
        dur, fs, decaimento=25.0, passa_alta=False
    ),  # Caixa
    42: lambda dur, fs: _sintetizar_ruido(
        dur, fs, decaimento=60.0, passa_alta=True
    ),  # Chimbal fechado
    46: lambda dur, fs: _sintetizar_ruido(
        dur, fs, decaimento=20.0, passa_alta=True
    ),  # Chimbal aberto
    49: lambda dur, fs: _sintetizar_ruido(
        dur, fs, decaimento=8.0, passa_alta=True
    ),  # Crash
}
_GERADOR_PADRAO = lambda dur, fs: _sintetizar_ruido(dur, fs)


def synthesize_drum_instrument(instrumento_bateria, fs=22050, duracao_hit=0.15):
    """Sintetiza uma faixa de bateria usando os geradores de percussão do projeto."""
    if not instrumento_bateria.notes:
        return np.array([], dtype=np.float32)

    duracao_total = instrumento_bateria.get_end_time() + duracao_hit
    n_amostras = int(duracao_total * fs) + 1
    audio = np.zeros(n_amostras, dtype=np.float32)

    for nota in instrumento_bateria.notes:
        gerador = MAPA_PERCUSSAO.get(nota.pitch, _GERADOR_PADRAO)
        hit = gerador(duracao_hit, fs) * (nota.velocity / 127.0)

        inicio_amostra = int(nota.start * fs)
        fim_amostra = inicio_amostra + len(hit)

        if fim_amostra > len(audio):
            audio = np.pad(audio, (0, fim_amostra - len(audio)))

        audio[inicio_amostra:fim_amostra] += hit.astype(np.float32)

    return audio


def render_audio_wav(
    pm,
    sr=44100,
    soundfont_path=None,
    drum_gain=2.5,
    keyboard_gain=4.0,
):
    """Renderiza teclado com SoundFont, bateria procedural e salva em WAV.

    Os instrumentos melódicos são renderizados pelo FluidSynth usando
    soundfont_path. Instrumentos marcados como bateria (is_drum=True)
    são sintetizados por synthesize_drum_instrument(), sem depender de
    um kit de bateria no SoundFont.

    Args:
        pm (pretty_midi.PrettyMIDI): Arranjo MIDI completo.
        sr (int): Taxa de amostragem do áudio.
        soundfont_path (str, optional): SoundFont usado nos instrumentos
            melódicos.
        drum_gain (float): Ganho aplicado somente à bateria.
        keyboard_gain (float): Ganho aplicado somente ao teclado renderizado
            pelo SoundFont. Valores maiores aumentam seu volume sem alterar
            o timbre ou as velocidades das notas MIDI.

    Returns:
        np.ndarray: Áudio mono combinado.
    """
    if sr <= 0:
        raise ValueError("A frequência de amostragem deve ser positiva.")

    if not np.isfinite(drum_gain) or drum_gain < 0:
        raise ValueError("drum_gain deve ser um valor finito e não negativo.")

    if not np.isfinite(keyboard_gain) or keyboard_gain < 0:
        raise ValueError("keyboard_gain deve ser um valor finito e não negativo.")

    instrumentos_teclado = [
        instrumento for instrumento in pm.instruments
        if not instrumento.is_drum and instrumento.notes
    ]
    instrumentos_bateria = [
        instrumento for instrumento in pm.instruments
        if instrumento.is_drum and instrumento.notes
    ]

    # Renderiza somente os instrumentos melódicos pelo SoundFont.
    if instrumentos_teclado:
        pm_teclado = pretty_midi.PrettyMIDI()
        pm_teclado.instruments = instrumentos_teclado
        audio_teclado = pm_teclado.fluidsynth(
            fs=sr,
            sf2_path=soundfont_path,
            normalize=False,
        )
        audio_teclado = (
            np.asarray(audio_teclado, dtype=np.float32) * keyboard_gain
        )
    else:
        audio_teclado = np.array([], dtype=np.float32)

    # Renderiza a bateria separadamente e aplica seu ganho independente.
    audios_bateria = [
        synthesize_drum_instrument(instrumento, fs=sr) * drum_gain
        for instrumento in instrumentos_bateria
    ]

    if audios_bateria:
        tamanho_bateria = max(len(audio) for audio in audios_bateria)
        audio_bateria = np.zeros(tamanho_bateria, dtype=np.float32)

        for audio in audios_bateria:
            audio_bateria[:len(audio)] += audio
    else:
        audio_bateria = np.array([], dtype=np.float32)

    # Alinha teclado e bateria pelo início e soma os sinais.
    tamanho_total = max(len(audio_teclado), len(audio_bateria))
    audio_final = np.zeros(tamanho_total, dtype=np.float32)
    audio_final[:len(audio_teclado)] += audio_teclado
    audio_final[:len(audio_bateria)] += audio_bateria

    return audio_final


def synthesize_with_drums(pm, fs=22050, drum_gain=2.5):
    """Compatibilidade com a função anterior.

    Esta função sintetiza teclado por ondas senoidais e bateria pelos
    geradores internos. Para usar o SoundFont no teclado, prefira
    render_audio_with_drums().
    """
    total_duration = pm.get_end_time() + 0.5
    n_samples_total = int(total_duration * fs) + 1
    audio_total = np.zeros(n_samples_total, dtype=np.float32)

    for instrument in pm.instruments:
        if instrument.is_drum:
            chunk = synthesize_drum_instrument(instrument, fs=fs) * drum_gain
        else:
            chunk = instrument.synthesize(fs=fs, wave=np.sin)

        if len(chunk) > len(audio_total):
            audio_total = np.pad(
                audio_total, (0, len(chunk) - len(audio_total))
            )

        audio_total[:len(chunk)] += chunk

    return audio_total