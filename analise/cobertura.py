import time

import numpy as np

from csdsi.detector import (
    calcular_cobertura_csdsi,
    calcular_estatisticas_ci2,
    calcular_t2,
)


def analisar_cena(
    nome_cena,
    pasta,
    cloud_cover_catalogo,
    t1,
    valores_t2_coef,
):
    # Calcula estatísticas do CI2 que serão usadas para obter o limite T2
    # específico desta cena
    media_ci2, max_ci2, total_validos = calcular_estatisticas_ci2(pasta)

    print(f"Pixels válidos: {total_validos:,}")
    print(f"Média CI2: {media_ci2:.4f}")
    print(f"Máximo CI2: {max_ci2:.4f}")

    resultados = []

    # Testa cada coeficiente de T2 para descobrir qual aproxima melhor
    # a cobertura CSD-SI do valor informado pelo catálogo
    for t2_coef in valores_t2_coef:
        # Mede o tempo de processamento de cada coeficiente com perf_counter,
        # relógio monotônico indicado para medir intervalos curtos
        inicio = time.perf_counter()

        # O valor final de T2 depende das estatísticas da cena e do
        # coeficiente atualmente testado
        t2 = calcular_t2(
            media_ci2,
            max_ci2,
            t2_coef,
        )

        # Aplica os limites T1 e T2 nas bandas da cena para calcular a
        # porcentagem de pixels classificados como cobertura de nuvens
        cobertura_csdsi = calcular_cobertura_csdsi(
            pasta,
            t1,
            t2,
        )

        # Mede o erro absoluto entre o resultado calculado e a referência
        # do catálogo, em pontos percentuais
        diferenca = abs(cobertura_csdsi - cloud_cover_catalogo)

        tempo_processamento = time.perf_counter() - inicio

        # Guarda todos os valores usados no teste para análise depois
        resultado = {
            "cena": nome_cena,
            "cloud_cover_catalogo": cloud_cover_catalogo,
            "t1": t1,
            "t2_coef": t2_coef,
            "t2": t2,
            "cobertura_csdsi": cobertura_csdsi,
            "diferenca_cloud_cover": diferenca,
            "tempo_processamento_s": tempo_processamento,
        }

        resultados.append(resultado)

        print(
            f"T1={t1:<4} | "
            f"t2_coef={t2_coef:.6f} | "
            f"T2={t2:8.2f} | "
            f"CSD-SI={cobertura_csdsi:6.2f}% | "
            f"cloud_cover={cloud_cover_catalogo:6.2f}% | "
            f"Diferença={diferenca:6.2f} p.p. | "
            f"[tempo] {tempo_processamento:.2f}s"
        )

    return resultados


def gerar_ranking(resultados, valores_t2_coef):
    ranking = []

    # Agrupa os resultados de todas as cenas por coeficiente de T2
    for t2_coef in valores_t2_coef:
        resultados_coeficiente = [
            resultado
            for resultado in resultados
            if np.isclose(
                resultado["t2_coef"],
                t2_coef,
            )
        ]

        # Calcula o erro médio do coeficiente nas cenas analisadas
        diferencas = [
            resultado["diferenca_cloud_cover"] for resultado in resultados_coeficiente
        ]

        ranking.append(
            {
                "t2_coef": t2_coef,
                "diferenca_media": np.mean(diferencas),
            }
        )

    # Ordena do menor para o maior erro, o primeiro será o melhor coeficiente
    # em relação ao cloud_cover do catálogo
    return sorted(
        ranking,
        key=lambda x: x["diferenca_media"],
    )
