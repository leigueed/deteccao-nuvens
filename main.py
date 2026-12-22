import gc
import json
import os
import time

import numpy as np

from analise.cobertura import (
    analisar_cena,
    gerar_ranking,
)
from config import (
    CENAS,
    PASTA_PRINCIPAL,
    T1,
    VALORES_T2_COEF,
)


def main():
    # Reúne os resultados de todas as cenas para calcular o ranking global
    # dos coeficientes testados
    resultados_globais = []

    # Mede o tempo total da análise exploratória com relógio monotônico
    inicio_total = time.perf_counter()

    # Cada item de CENAS associa o nome da cena ao cloud_cover informado
    # pelo catálogo, que será usado como referência na comparação
    tempos_por_cena = {}

    for indice, (
        nome_cena,
        cloud_cover_catalogo,
    ) in enumerate(
        CENAS.items(),
        start=1,
    ):
        inicio_cena = time.perf_counter()
        print("\n")
        print("=" * 80)
        print(f"CENA {indice:02d}/08 - {nome_cena}")
        print(f"cloud_cover do catálogo: {cloud_cover_catalogo:.2f}%")
        print("=" * 80)

        pasta = os.path.join(
            PASTA_PRINCIPAL,
            f"cena_{indice:02d}",
        )

        # analisar_cena calcula a cobertura CSD-SI para cada valor de t2_coef
        # e registra o quanto cada resultado se distancia do catálogo
        resultados = analisar_cena(
            nome_cena=nome_cena,
            pasta=pasta,
            cloud_cover_catalogo=cloud_cover_catalogo,
            t1=T1,
            valores_t2_coef=VALORES_T2_COEF,
        )

        resultados_globais.extend(resultados)

        # Seleciona, entre os testes desta cena, o resultado mais próximo
        # do cloud_cover de referência
        menor_diferenca = min(
            resultados,
            key=lambda x: x["diferenca_cloud_cover"],
        )

        print("\nMenor diferença em relação ", "ao cloud_cover do catálogo:")

        print(f"T1: {menor_diferenca['t1']}")

        print(f"t2_coef: {menor_diferenca['t2_coef']:.6f}")
        print(f"T2: {menor_diferenca['t2']:.4f}")
        print(f"Cobertura CSD-SI: {menor_diferenca['cobertura_csdsi']:.2f}%")
        
        print(
            f"cloud_cover do catálogo: "
            f"{menor_diferenca['cloud_cover_catalogo']:.2f}%"
        )
        
        print(f"Diferença: {menor_diferenca['diferenca_cloud_cover']:.2f} p.p.")

        tempo_cena = time.perf_counter() - inicio_cena
        tempos_por_cena[nome_cena] = tempo_cena
        print(f"[tempo] Cena {nome_cena}: {tempo_cena:.2f}s")

        gc.collect()

    # Com os resultados de todas as cenas, calcula a diferença média de cada
    # coeficiente e ordena os coeficientes do menor para o maior erro
    ranking = gerar_ranking(
        resultados_globais,
        VALORES_T2_COEF,
    )

    print("\n")
    print("=" * 90)
    print("ANÁLISE EXPLORATÓRIA GLOBAL")
    print("CSD-SI × cloud_cover do catálogo")
    print("=" * 90)
    print(f"{'Posição':<10} {'T1':<10} {'t2_coef':<15} {'Dif. média (p.p.)':<20}")

    print("-" * 55)

    for posicao, item in enumerate(
        ranking,
        start=1,
    ):
        print(
            f"{posicao:<10}"
            f"{T1:<10.2f}"
            f"{item['t2_coef']:<15.6f}"
            f"{item['diferenca_media']:<20.2f}"
        )

    tempo_total = time.perf_counter() - inicio_total

    # O primeiro item do ranking é o coeficiente que melhor representa,
    # em média, o cloud_cover informado no catálogo
    melhor_aproximacao = ranking[0]
    melhor_coef = melhor_aproximacao["t2_coef"]

    saida = {
        "t1": T1,
        "valores_t2_coef": [float(valor) for valor in VALORES_T2_COEF],
        "ranking": [
            {
                "t2_coef": float(item["t2_coef"]),
                "diferenca_media_pp": float(item["diferenca_media"]),
            }
            for item in ranking
        ],
        "melhor_t2_coef": float(melhor_coef),
        "melhor_diferenca_media_pp": float(melhor_aproximacao["diferenca_media"]),
        "tempos_processamento_s": {
            "total": tempo_total,
            "por_cena": tempos_por_cena,
            "por_coeficiente": {
                str(t2_coef): float(
                    np.mean(
                        [
                            resultado["tempo_processamento_s"]
                            for resultado in resultados_globais
                            if abs(resultado["t2_coef"] - t2_coef) < 1e-9
                        ]
                    )
                )
                for t2_coef in [float(valor) for valor in VALORES_T2_COEF]
            },
        },
        "resultados_por_cena": [
            {
                "cena": resultado["cena"],
                "cloud_cover_catalogo": float(resultado["cloud_cover_catalogo"]),
                "t1": float(resultado["t1"]),
                "t2_coef": float(resultado["t2_coef"]),
                "t2": float(resultado["t2"]),
                "cobertura_csdsi": float(resultado["cobertura_csdsi"]),
                "diferenca_cloud_cover_pp": float(resultado["diferenca_cloud_cover"]),
                "tempo_processamento_s": float(resultado["tempo_processamento_s"]),
            }
            for resultado in resultados_globais
        ],
    }

    os.makedirs("resultados", exist_ok=True)
    caminho_saida = os.path.join("resultados", "resultados_t2_coef.json")
    with open(caminho_saida, "w", encoding="utf-8") as arquivo:
        json.dump(saida, arquivo, ensure_ascii=False, indent=2)

    print("\n")
    print("=" * 90)
    print("COEFICIENTE COM MENOR DIFERENÇA ", "MÉDIA PARA O cloud_cover")
    print("=" * 90)
    print(f"T1: {T1}")
    print(f"t2_coef: {melhor_coef:.6f}")
    print(f"Diferença média: {melhor_aproximacao['diferenca_media']:.2f} p.p.")
    print("\nResultados por cena:")

    # Exibe como o melhor coeficiente se comportou individualmente em cada cena
    # permitindo verificar se o resultado global é consistente
    for resultado in resultados_globais:
        if abs(resultado["t2_coef"] - melhor_coef) < 1e-9:
            print(
                f"{resultado['cena']}: "
                f"cloud_cover="
                f"{resultado['cloud_cover_catalogo']:.2f}% | "
                f"CSD-SI="
                f"{resultado['cobertura_csdsi']:.2f}% | "
                f"Diferença="
                f"{resultado['diferenca_cloud_cover']:.2f} p.p."
            )

    print(f"[tempo] Análise exploratória completa: {tempo_total:.2f}s")
    print(f"\nResultados salvos em: {caminho_saida}")


if __name__ == "__main__":
    main()
