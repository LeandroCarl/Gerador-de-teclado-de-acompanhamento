
import numpy as np
import pandas as pd

from src.harmony.harmony import *
from src.harmony.viterbi import (
    _custo_emissao,
    _preparar_blocos,
)


def avaliar_compatibilidade(
    df_compassos,
    acordes,
    tom_raiz,
    tamanho_bloco=1,
    permitir_diminutos=False,
    limiar_notas_acorde=30.0,
    limiar_notas_cromaticas=20.0,
    tolerancia_custo=0.10,
    progressao_original=None,
):
    """
    Avalia a compatibilidade entre o chroma vocal e os acordes sugeridos.

    Aceita acordes_finais (um acorde por compasso) ou caminho
    (um acorde por bloco), conforme o retorno do Viterbi.

    Retorna:
        df_avaliacao, resumo
    """

    if df_compassos is None or df_compassos.empty:
        raise ValueError("df_compassos está vazio.")

    if not isinstance(tamanho_bloco, int) or tamanho_bloco < 1:
        raise ValueError("tamanho_bloco deve ser um inteiro positivo.")

    if "chroma" not in df_compassos.columns:
        raise ValueError("df_compassos precisa conter a coluna 'chroma'.")

    # Campo harmônico.
    campo = generate_harmonic_field(tom_raiz)
    _, indices_escala = get_scale_notes(tom_raiz)

    candidatos = list(campo.keys())

    if not permitir_diminutos:
        candidatos = [
            nome for nome in candidatos
            if "dim" not in nome and "°" not in nome
        ]

    if not candidatos:
        raise ValueError("Não há acordes candidatos.")

    # Usa exatamente o agrupamento do Viterbi.
    blocos_info = _preparar_blocos(
        df_compassos,
        tamanho_bloco
    )

    n_linhas = len(df_compassos)
    n_blocos = len(blocos_info)

    # Normaliza a sequência de acordes para um acorde por bloco.
    acordes = list(acordes)

    if len(acordes) == n_linhas:
        acordes_por_bloco = []
        inicio = 0

        for info in blocos_info:
            bloco = info["dados"]
            acordes_bloco = acordes[inicio:inicio + len(bloco)]

            if not acordes_bloco or any(
                acorde != acordes_bloco[0]
                for acorde in acordes_bloco
            ):
                raise ValueError(
                    "Há acordes diferentes dentro de um bloco. "
                    "Verifique tamanho_bloco."
                )

            acordes_por_bloco.append(acordes_bloco[0])
            inicio += len(bloco)

    elif len(acordes) == n_blocos:
        acordes_por_bloco = acordes

    else:
        raise ValueError(
            f"Esperados {n_linhas} acordes por compasso "
            f"ou {n_blocos} por bloco; recebidos {len(acordes)}."
        )

    if progressao_original is not None:
        progressao_original = list(progressao_original)

        if len(progressao_original) != n_blocos:
            raise ValueError(
                "progressao_original deve ter um acorde por bloco."
            )

    linhas = []

    for i, (info, acorde) in enumerate(
        zip(blocos_info, acordes_por_bloco),
        start=1
    ):
        bloco = info["dados"]
        chroma = info["chroma"]
        vocal_ativa = info["ativo"]

        acorde_original = (
            progressao_original[i - 1]
            if progressao_original is not None
            else None
        )

        corresponde_original = (
            acorde == acorde_original
            if progressao_original is not None
            else None
        )

        # Bloco sem voz: não há avaliação melódica.
        if not vocal_ativa:
            linhas.append({
                "bloco": i,
                "acorde": acorde,
                "melhor_acorde_local": None,
                "diferenca_custo": None,
                "notas_acorde_pct": None,
                "notas_cromaticas_pct": None,
                "vocal_ativa": False,
                "acorde_original": acorde_original,
                "corresponde_original": corresponde_original,
                "revisar": False,
                "motivo": "Sem atividade vocal",
            })
            continue

        if acorde not in campo:
            raise ValueError(
                f"Acorde inválido no bloco {i}: {acorde}"
            )

        # Custo local de cada candidato.
        custos = {
            nome: _custo_emissao(
                chroma,
                campo[nome],
                indices_escala
            )
            for nome in candidatos
        }

        melhor_acorde = min(custos, key=custos.get)
        custo_escolhido = _custo_emissao(
            chroma,
            campo[acorde],
            indices_escala
        )

        diferenca_custo = (
            custo_escolhido - custos[melhor_acorde]
        )

        # Distribuição de energia.
        energia_total = float(np.sum(chroma))

        if energia_total > 0:
            indices_acorde = [
                NOTE_NAMES.index(nota)
                for nota in campo[acorde]["notas"]
            ]

            energia_acorde = float(
                np.sum(chroma[indices_acorde])
            )

            energia_cromatica = float(
                sum(
                    energia
                    for idx, energia in enumerate(chroma)
                    if idx not in indices_escala
                )
            )

            notas_acorde_pct = (
                100 * energia_acorde / energia_total
            )

            notas_cromaticas_pct = (
                100 * energia_cromatica / energia_total
            )

        else:
            notas_acorde_pct = 0.0
            notas_cromaticas_pct = 0.0

        motivos = []

        if notas_acorde_pct < limiar_notas_acorde:
            motivos.append("Pouca energia nas notas do acorde")

        if notas_cromaticas_pct > limiar_notas_cromaticas:
            motivos.append("Energia cromática elevada")

        if diferenca_custo > tolerancia_custo:
            motivos.append("Outro acorde tem menor custo local")

        linhas.append({
            "bloco": i,
            "acorde": acorde,
            "melhor_acorde_local": melhor_acorde,
            "diferenca_custo": diferenca_custo,
            "notas_acorde_pct": notas_acorde_pct,
            "notas_cromaticas_pct": notas_cromaticas_pct,
            "vocal_ativa": True,
            "acorde_original": acorde_original,
            "corresponde_original": corresponde_original,
            "revisar": bool(motivos),
            "motivo": "; ".join(motivos) if motivos
                      else "Sem alerta",
        })

    df_avaliacao = pd.DataFrame(linhas)

    ativos = df_avaliacao[
        df_avaliacao["vocal_ativa"]
    ]

    resumo = {
        "blocos": n_blocos,
        "blocos_com_voz": len(ativos),
        "blocos_para_revisar": int(
            df_avaliacao["revisar"].sum()
        ),
        "custo_local_medio": (
            round(float(ativos["diferenca_custo"].mean()), 3)
            if not ativos.empty else None
        ),
        "energia_media_no_acorde_pct": (
            round(float(ativos["notas_acorde_pct"].mean()), 1)
            if not ativos.empty else None
        ),
        "energia_cromatica_media_pct": (
            round(float(ativos["notas_cromaticas_pct"].mean()), 1)
            if not ativos.empty else None
        ),
    }

    if progressao_original is not None:
        resumo["concordancia_original_pct"] = (
            round(
                100 * df_avaliacao.loc[
                    df_avaliacao["vocal_ativa"],
                    "corresponde_original"
                ].mean(),
                1
            )
            if not ativos.empty else None
        )

    return df_avaliacao, resumo


# Compatibilidade com o nome antigo.
avaliar_compativibilidade = avaliar_compatibilidade
