
from src.harmony.harmony import *
import numpy as np


CUSTO_FUNCAO = {
    ("T", "SD"): 0.2,
    ("T", "D"): 0.5,
    ("SD", "T"): 0.3,
    ("SD", "D"): 0.1,
    ("D", "T"): 0.0,
    ("D", "SD"): 1.6,
}


# Matrizes de custos normalizadas entre 0 e 1.
CUSTO_GRAU_MAIOR = {
    ("I", "ii"): 0.2511, ("I", "iii"): 0.3873, ("I", "IV"): 0.0326,
    ("I", "V"): 0.1052, ("I", "vi"): 0.2056, ("I", "vii°"): 0.8435,

    ("ii", "I"): 0.1164, ("ii", "iii"): 0.2824, ("ii", "IV"): 0.1546,
    ("ii", "V"): 0.0408, ("ii", "vi"): 0.3620, ("ii", "vii°"): 0.7808,

    ("iii", "I"): 0.2701, ("iii", "ii"): 0.1322, ("iii", "IV"): 0.0908,
    ("iii", "V"): 0.2497, ("iii", "vi"): 0.0970, ("iii", "vii°"): 1.0000,

    ("IV", "I"): 0.0033, ("IV", "ii"): 0.3494, ("IV", "iii"): 0.3746,
    ("IV", "V"): 0.0852, ("IV", "vi"): 0.4131, ("IV", "vii°"): 0.9601,

    ("V", "I"): 0.0000, ("V", "ii"): 0.3587, ("V", "iii"): 0.4195,
    ("V", "IV"): 0.1240, ("V", "vi"): 0.2361, ("V", "vii°"): 0.9780,

    ("vi", "I"): 0.1694, ("vi", "ii"): 0.1675, ("vi", "iii"): 0.2533,
    ("vi", "IV"): 0.0675, ("vi", "V"): 0.1497, ("vi", "vii°"): 0.9602,

    ("vii°", "I"): 0.0407, ("vii°", "ii"): 0.3994,
    ("vii°", "iii"): 0.2458, ("vii°", "IV"): 0.2458,
    ("vii°", "V"): 0.3025, ("vii°", "vi"): 0.1086,
}


CUSTO_GRAU_MENOR = {
    ("i", "ii°"): 0.6577, ("i", "III"): 0.2762, ("i", "iv"): 0.1780,
    ("i", "V"): 0.3661, ("i", "VI"): 0.1308, ("i", "VII"): 0.1412,

    ("ii°", "i"): 0.3570, ("ii°", "III"): 0.5006, ("ii°", "iv"): 0.5006,
    ("ii°", "V"): 0.0000, ("ii°", "VI"): 0.5006, ("ii°", "VII"): 0.5006,

    ("III", "i"): 0.1787, ("III", "ii°"): 0.6473, ("III", "iv"): 0.2341,
    ("III", "V"): 0.3321, ("III", "VI"): 0.1403, ("III", "VII"): 0.1564,

    ("iv", "i"): 0.0954, ("iv", "ii°"): 0.5144, ("iv", "III"): 0.2530,
    ("iv", "V"): 0.2653, ("iv", "VI"): 0.2236, ("iv", "VII"): 0.2145,

    ("V", "i"): 0.0113, ("V", "ii°"): 0.8840, ("V", "III"): 0.4049,
    ("V", "iv"): 0.3984, ("V", "VI"): 0.2779, ("V", "VII"): 0.4989,

    ("VI", "i"): 0.1747, ("VI", "ii°"): 0.7027, ("VI", "III"): 0.2278,
    ("VI", "iv"): 0.3662, ("VI", "V"): 0.2424, ("VI", "VII"): 0.0927,

    ("VII", "i"): 0.0674, ("VII", "ii°"): 1.0000,
    ("VII", "III"): 0.2503, ("VII", "iv"): 0.3501,
    ("VII", "V"): 0.4145, ("VII", "VI"): 0.1590,
}


def _custo_emissao(chroma_medio, info, indices_escala):
    custo = 0.0

    notas_acorde_indices = [
        NOTE_NAMES.index(n) for n in info["notas"]
    ]

    acorde_fora_da_escala = not set(notas_acorde_indices).issubset(
        indices_escala
    )

    if acorde_fora_da_escala:
        custo += 1.5

    for idx_nota, energia in enumerate(chroma_medio):
        if energia <= 0.01:
            continue

        nota_nome = NOTE_NAMES[idx_nota]

        if nota_nome in info["notas"]:
            continue
        elif idx_nota in indices_escala:
            custo += 3.5 * energia
        else:
            custo += 12.0 * energia

    return custo


def custo_transicao(
    a,
    b,
    funcoes,
    graus,
    modo,
    custo_permanencia,
    peso_transicao,
    peso_grau,
):
    funcao_a = funcoes[a]
    funcao_b = funcoes[b]

    grau_a = graus[a]
    grau_b = graus[b]

    # Custo funcional: repetição literal recebe custo de permanência.
    if a == b:
        base = custo_permanencia
    else:
        base = CUSTO_FUNCAO.get(
            (funcao_a, funcao_b), 0.5
        )

    # Custo estatístico por grau.
    matriz_graus = (
        CUSTO_GRAU_MENOR
        if modo == "menor"
        else CUSTO_GRAU_MAIOR
    )

    if grau_a == grau_b:
        custo_grau = 0.0
    else:
        custo_grau = matriz_graus.get(
            (grau_a, grau_b), 0.5
        )

    base += peso_grau * custo_grau

    return base * peso_transicao


def _preparar_blocos(df_compassos, tamanho_bloco):
    """
    Agrupa compassos e calcula o chroma médio.

    Compassos com vocal_ativa=False não entram no cálculo
    do chroma médio.
    """

    blocos = []

    for i in range(0, len(df_compassos), tamanho_bloco):
        bloco = df_compassos.iloc[i:i + tamanho_bloco]

        if "vocal_ativa" in bloco.columns:
            mascara_ativa = (
                bloco["vocal_ativa"]
                .fillna(False)
                .astype(bool)
                .to_numpy()
            )
        else:
            # Compatibilidade com DataFrames antigos.
            mascara_ativa = np.ones(len(bloco), dtype=bool)

        chromas = np.asarray(
            bloco["chroma"].tolist(),
            dtype=float
        )

        if chromas.ndim != 2 or chromas.shape[1] != 12:
            raise ValueError(
                "Cada chroma deve conter exatamente 12 valores."
            )

        if not np.all(np.isfinite(chromas)):
            raise ValueError(
                "Os vetores chroma não podem conter NaN ou infinito."
            )

        chromas_ativos = chromas[mascara_ativa]

        bloco_ativo = len(chromas_ativos) > 0

        if bloco_ativo:
            chroma_medio = np.mean(chromas_ativos, axis=0)
        else:
            chroma_medio = np.zeros(12, dtype=float)

        blocos.append({
            "dados": bloco,
            "chroma": chroma_medio,
            "ativo": bloco_ativo,
        })

    return blocos


def suggest_chords_viterbi(
    df_compassos,
    tom_raiz,
    tamanho_bloco=1,
    peso_transicao=1.2,
    custo_permanencia=0.4,
    peso_grau=0.15,
):
    """Sugere um acorde por compasso e devolve o DataFrame enriquecido.

    Cada linha representa um compasso. Os compassos são agrupados em blocos
    para o cálculo do chroma médio, mas um único Viterbi global escolhe a
    sequência harmônica de todos os blocos ativos.

    Compassos sem atividade vocal válida não participam da decodificação:
    recebem o acorde do bloco ativo anterior; os blocos silenciosos iniciais
    recebem o primeiro acorde ativo. O DataFrame original não é modificado.
    """
    if df_compassos is None or not hasattr(df_compassos, "columns"):
        raise TypeError("df_compassos deve ser um pandas DataFrame.")

    if df_compassos.empty:
        raise ValueError("df_compassos não pode estar vazio.")

    colunas_obrigatorias = {"chroma", "tempo_inicio", "tempo_fim"}
    faltantes = colunas_obrigatorias - set(df_compassos.columns)
    if faltantes:
        raise ValueError(
            f"Colunas ausentes no DataFrame: {sorted(faltantes)}"
        )

    if (
        not isinstance(tamanho_bloco, (int, np.integer))
        or isinstance(tamanho_bloco, (bool, np.bool_))
        or tamanho_bloco < 1
    ):
        raise ValueError("tamanho_bloco deve ser um inteiro maior que zero.")

    for nome_parametro, valor in (
        ("peso_transicao", peso_transicao),
        ("peso_grau", peso_grau),
        ("custo_permanencia", custo_permanencia),
    ):
        if valor < 0:
            raise ValueError(f"{nome_parametro} não pode ser negativo.")

    df_resultado = df_compassos.copy()

    campo = generate_harmonic_field(tom_raiz)
    _, indices_escala = get_scale_notes(tom_raiz)
    _, modo = extract_tone_and_mode(tom_raiz)

    funcao_map = FUNCAO_MENOR if modo == "menor" else FUNCAO_MAIOR
    funcoes = {
        nome: funcao_map.get(info["grau"], "T")
        for nome, info in campo.items()
    }
    graus = {nome: info["grau"] for nome, info in campo.items()}
    nomes_acordes = list(campo.keys())

    # Agrupa compassos e calcula o chroma médio de cada bloco.
    # Esta etapa mantém a lógica original: somente compassos vocais ativos
    # entram na média; blocos silenciosos não entram no Viterbi.
    blocos_info = _preparar_blocos(df_resultado, tamanho_bloco)
    indices_ativos = [
        i for i, info in enumerate(blocos_info) if info["ativo"]
    ]

    # Sem evidência vocal, todas as sugestões ficam nulas.
    if not indices_ativos:
        df_resultado["acorde"] = [None] * len(df_resultado)
        df_resultado["funcao"] = [None] * len(df_resultado)
        return df_resultado

    # Viterbi global: todos os blocos ativos participam da mesma
    # programação dinâmica, sem reiniciar a otimização a cada bloco.
    n = len(indices_ativos)
    dp = [dict() for _ in range(n)]
    bt = [dict() for _ in range(n)]

    primeiro_bloco = blocos_info[indices_ativos[0]]
    for nome in nomes_acordes:
        dp[0][nome] = _custo_emissao(
            primeiro_bloco["chroma"], campo[nome], indices_escala
        )
        bt[0][nome] = None

    for t in range(1, n):
        info_bloco = blocos_info[indices_ativos[t]]
        chroma_medio = info_bloco["chroma"]

        for nome in nomes_acordes:
            emissao = _custo_emissao(
                chroma_medio, campo[nome], indices_escala
            )
            melhor_custo = float("inf")
            melhor_prev = None

            for prev in nomes_acordes:
                transicao = custo_transicao(
                    prev,
                    nome,
                    funcoes,
                    graus,
                    modo,
                    custo_permanencia,
                    peso_transicao,
                    peso_grau,
                )
                total = dp[t - 1][prev] + transicao + emissao

                if total < melhor_custo:
                    melhor_custo = total
                    melhor_prev = prev

            dp[t][nome] = melhor_custo
            bt[t][nome] = melhor_prev

    # Recupera o melhor caminho global dos blocos ativos.
    ultimo = min(dp[-1], key=dp[-1].get)
    caminho_ativo = [ultimo]
    for t in range(n - 1, 0, -1):
        caminho_ativo.append(bt[t][caminho_ativo[-1]])
    caminho_ativo.reverse()

    # Reconstitui a sequência incluindo os blocos silenciosos.
    caminho_blocos = [None] * len(blocos_info)
    primeiro_acorde = caminho_ativo[0]

    for i in range(indices_ativos[0]):
        caminho_blocos[i] = primeiro_acorde

    for indice, acorde in zip(indices_ativos, caminho_ativo):
        caminho_blocos[indice] = acorde

    ultimo_acorde = primeiro_acorde
    for i in range(len(caminho_blocos)):
        if caminho_blocos[i] is None:
            caminho_blocos[i] = ultimo_acorde
        else:
            ultimo_acorde = caminho_blocos[i]

    # Expande o acorde de cada bloco para todas as linhas/compassos dele.
    acordes_finais = []
    for info_bloco, nome in zip(blocos_info, caminho_blocos):
        acordes_finais.extend([nome] * len(info_bloco["dados"]))

    df_resultado["acorde"] = acordes_finais
    df_resultado["funcao"] = df_resultado["acorde"].map(funcoes)
    return df_resultado
