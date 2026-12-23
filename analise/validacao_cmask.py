import glob
import json
import os
import time

import numpy as np
import rasterio
from rasterio.windows import from_bounds

from config import PASTA_PRINCIPAL
from csdsi.arquivos import localizar_bandas
from csdsi.detector import (
    calcular_estatisticas_ci2,
    calcular_mascara_nuvem,
    calcular_t2,
)

T1 = 1.0
T2_COEF = 1 / 3


def localizar_cmask(pasta):
    # Localiza a máscara de referência CMASK da cena pelo padrão do nome do arquivo
    arquivos = glob.glob(
        os.path.join(
            pasta,
            "*CMASK_GRID_SURFACE.tif",
        )
    )

    if not arquivos:
        raise FileNotFoundError(
            f"Arquivo *CMASK_GRID_SURFACE.tif não encontrado em: {pasta}"
        )

    return arquivos[0]


def gerar_mascara_csdsi(pasta, caminho_saida, t1, t2):
    # Abre as quatro bandas e gera uma nova máscara CSD-SI usando os
    # mesmos limites T1 e T2 em cada bloco da imagem
    bandas = localizar_bandas(pasta)

    with (
        rasterio.open(bandas["blue"]) as blue_src,
        rasterio.open(bandas["green"]) as green_src,
        rasterio.open(bandas["red"]) as red_src,
        rasterio.open(bandas["nir"]) as nir_src,
    ):
        # Reaproveita a referência espacial da banda azul, mas salva a saída
        # como uma imagem de uma única banda com valores inteiros
        perfil = blue_src.profile.copy()
        perfil.update(
            dtype=rasterio.uint8,
            count=1,
            nodata=0,
            compress="lzw",
        )

        with rasterio.open(caminho_saida, "w", **perfil) as dst:
            # O processamento por janelas reduz o uso de memória para rasters
            # grandes, pois apenas um bloco é carregado por vez
            for _, window in blue_src.block_windows(1):
                blue = blue_src.read(1, window=window).astype(np.float32)
                green = green_src.read(1, window=window).astype(np.float32)
                red = red_src.read(1, window=window).astype(np.float32)
                nir = nir_src.read(1, window=window).astype(np.float32)

                mascara_nuvem, pixels_validos = calcular_mascara_nuvem(
                    blue,
                    green,
                    red,
                    nir,
                    t1,
                    t2,
                )

                # Convenção da máscara: 0 = NoData, 1 = pixel válido sem nuvem e 255 = pixel válido classificado como nuvem
                mascara_saida = np.zeros(blue.shape, dtype=np.uint8)
                mascara_saida[pixels_validos] = 1
                mascara_saida[mascara_nuvem] = 255

                dst.write(mascara_saida, 1, window=window)


def calcular_metricas(tp, tn, fp, fn):
    # Calcula métricas de classificação a partir dos quatro casos da
    # matriz de confusão. Os testes evitam divisão por zero
    total = tp + tn + fp + fn

    acuracia = (tp + tn) / total if total else 0

    precisao = (
        tp / (tp + fp)
        if (tp + fp) > 0
        else 0
    )

    recall = (
        tp / (tp + fn)
        if (tp + fn) > 0
        else 0
    )

    f1 = (
        2 * precisao * recall / (precisao + recall)
        if (precisao + recall) > 0
        else 0
    )

    iou = (
        tp / (tp + fp + fn)
        if (tp + fp + fn) > 0
        else 0
    )

    return {
        "acuracia": acuracia,
        "precisao": precisao,
        "recall": recall,
        "f1": f1,
        "iou": iou,
    }


def comparar_com_cmask(caminho_csdsi, caminho_cmask):
    # Compara a máscara produzida pelo CSD-SI com a máscara CMASK, acumulando os resultados bloco a bloco
    tp = 0
    tn = 0
    fp = 0
    fn = 0

    with (
        rasterio.open(caminho_csdsi) as csdsi_src,
        rasterio.open(caminho_cmask) as cmask_src,
    ):
        # As imagens precisam estar no mesmo sistema de referência para que a comparação espacial seja válida
        if csdsi_src.crs != cmask_src.crs:
            raise ValueError(
                "CSD-SI e CMASK possuem CRS diferentes."
            )

        for _, cmask_window in cmask_src.block_windows(1):
            # Converte os limites geográficos do bloco CMASK para a janela correspondente na imagem CSD-SI
            bounds = cmask_src.window_bounds(cmask_window)

            csdsi_window = from_bounds(
                *bounds,
                transform=csdsi_src.transform,
            )

            csdsi_window = (
                csdsi_window
                .round_offsets()
                .round_lengths()
            )

            # Considera somente a região espacial comum
            if (
                csdsi_window.col_off < 0
                or csdsi_window.row_off < 0
                or csdsi_window.col_off + csdsi_window.width
                > csdsi_src.width
                or csdsi_window.row_off + csdsi_window.height
                > csdsi_src.height
            ):
                continue

            cmask = cmask_src.read(
                1,
                window=cmask_window,
            )

            csdsi = csdsi_src.read(
                1,
                window=csdsi_window,
            )

            altura = min(
                cmask.shape[0],
                csdsi.shape[0],
            )

            largura = min(
                cmask.shape[1],
                csdsi.shape[1],
            )

            cmask = cmask[:altura, :largura]
            csdsi = csdsi[:altura, :largura]

            # 0 = NoData nas duas máscaras
            validos = (cmask != 0) & (csdsi != 0)

            # CMASK: 255 = nuvem
            cmask_nuvem = cmask == 255

            # CSD-SI: 255 = nuvem
            csdsi_nuvem = csdsi == 255

            # Conta cada pixel válido segundo a previsão CSD-SI e a referência
            # CMASK: verdadeiro/falso positivo e verdadeiro/falso negativo
            tp += np.count_nonzero(
                validos & csdsi_nuvem & cmask_nuvem
            )

            tn += np.count_nonzero(
                validos & ~csdsi_nuvem & ~cmask_nuvem
            )

            fp += np.count_nonzero(
                validos & csdsi_nuvem & ~cmask_nuvem
            )

            fn += np.count_nonzero(
                validos & ~csdsi_nuvem & cmask_nuvem
            )

    metricas = calcular_metricas(
        tp,
        tn,
        fp,
        fn,
    )

    total = tp + tn + fp + fn

    # Calcula a cobertura de nuvens indicada por cada máscara considerando somente os pixels válidos comparados
    cobertura_cmask = (
        (tp + fn) / total * 100
        if total
        else 0
    )

    cobertura_csdsi = (
        (tp + fp) / total * 100
        if total
        else 0
    )

    return {
        "pixels_validos": total,
        "tp": tp,
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "cobertura_cmask": cobertura_cmask,
        "cobertura_csdsi": cobertura_csdsi,
        **metricas,
    }


def validar_cena(nome, pasta):
    # Executa o ciclo completo de validação de uma cena e imprime os resultados da comparação CSD-SI x CMASK
    inicio = time.perf_counter()

    print("=" * 70)
    print(f"VALIDAÇÃO - CENA {nome}")
    print("=" * 70)

    caminho_cmask = localizar_cmask(pasta)

    caminho_saida = os.path.join(
        pasta,
        "mascara_csdsi.tif",
    )

    # Calcula T2 a partir das estatísticas espectrais da cena
    media_ci2, max_ci2, _ = calcular_estatisticas_ci2(
        pasta
    )

    t2 = calcular_t2(
        media_ci2,
        max_ci2,
        T2_COEF,
    )

    print(f"T1: {T1}")
    print(f"t2_coef: {T2_COEF:.6f}")
    print(f"T2: {t2:.4f}")

    # Gera e salva a máscara CSD-SI que será comparada com a CMASK
    gerar_mascara_csdsi(
        pasta,
        caminho_saida,
        T1,
        t2,
    )

    print(f"Máscara salva: {caminho_saida}")

    # Compara as duas máscaras e obtém a matriz de confusão e as métricas
    resultado = comparar_com_cmask(
        caminho_saida,
        caminho_cmask,
    )

    print(f"\nPixels avaliados: {resultado['pixels_validos']:,}")

    print("\nMatriz de confusão:")
    print(f"TP: {resultado['tp']:,}")
    print(f"TN: {resultado['tn']:,}")
    print(f"FP: {resultado['fp']:,}")
    print(f"FN: {resultado['fn']:,}")

    print("\nCobertura:")
    print(f"CMASK:  {resultado['cobertura_cmask']:.2f}%")
    print(f"CSD-SI: {resultado['cobertura_csdsi']:.2f}%")

    print("\nMétricas:")
    print(f"Acurácia: {resultado['acuracia'] * 100:.2f}%")
    print(f"Precisão: {resultado['precisao'] * 100:.2f}%")
    print(f"Recall:   {resultado['recall'] * 100:.2f}%")
    print(f"F1-score: {resultado['f1'] * 100:.2f}%")
    print(f"IoU:      {resultado['iou'] * 100:.2f}%")

    tempo_processamento = time.perf_counter() - inicio
    print(f"[tempo] Validação da cena {nome}: {tempo_processamento:.2f}s")
    print()

    resultado["tempo_processamento_s"] = tempo_processamento

    return resultado


if __name__ == "__main__":
    # As três cenas abaixo possuem arquivos CMASK e serão usadas como referência para validar o comportamento do detector
    CENAS = {
        "20%": os.path.join(PASTA_PRINCIPAL, "cena_20"),
        "40%": os.path.join(PASTA_PRINCIPAL, "cena_40"),
        "70%": os.path.join(PASTA_PRINCIPAL, "cena_70"),
    }

    resultados = {}

    # Mede o tempo total da validação com perf_counter
    inicio_total = time.perf_counter()

    # Valida cada cena e guarda seus resultados para o resumo final
    for nome, pasta in CENAS.items():
        resultados[nome] = validar_cena(
            nome,
            pasta,
        )

    tempo_total = time.perf_counter() - inicio_total

    print("=" * 85)
    print("RESUMO DA VALIDAÇÃO CSD-SI × CMASK")
    print("=" * 85)

    # Exibe as principais métricas lado a lado para facilitar a comparação entre as cenas
    print(
        f"{'Cena':<8}"
        f"{'CMASK':>10}"
        f"{'CSD-SI':>10}"
        f"{'Acurácia':>12}"
        f"{'Precisão':>12}"
        f"{'Recall':>10}"
        f"{'F1':>10}"
        f"{'IoU':>10}"
    )

    for nome, r in resultados.items():
        print(
            f"{nome:<8}"
            f"{r['cobertura_cmask']:>9.2f}%"
            f"{r['cobertura_csdsi']:>9.2f}%"
            f"{r['acuracia'] * 100:>11.2f}%"
            f"{r['precisao'] * 100:>11.2f}%"
            f"{r['recall'] * 100:>9.2f}%"
            f"{r['f1'] * 100:>9.2f}%"
            f"{r['iou'] * 100:>9.2f}%"
        )

    print("\nTempos de processamento:")
    for nome, r in resultados.items():
        print(f"{nome:<8} {r['tempo_processamento_s']:>10.2f}s")
    print(f"{'Total':<8} {tempo_total:>10.2f}s")

    saida = {
        "t1": T1,
        "t2_coef": T2_COEF,
        "tempo_total_s": tempo_total,
        "cenas": {
            nome: {
                "pixels_validos": int(r["pixels_validos"]),
                "tp": int(r["tp"]),
                "tn": int(r["tn"]),
                "fp": int(r["fp"]),
                "fn": int(r["fn"]),
                "cobertura_cmask_pct": float(r["cobertura_cmask"]),
                "cobertura_csdsi_pct": float(r["cobertura_csdsi"]),
                "acuracia": float(r["acuracia"]),
                "precisao": float(r["precisao"]),
                "recall": float(r["recall"]),
                "f1": float(r["f1"]),
                "iou": float(r["iou"]),
                "tempo_processamento_s": float(r["tempo_processamento_s"]),
            }
            for nome, r in resultados.items()
        },
    }

    os.makedirs("resultados", exist_ok=True)
    caminho_saida = os.path.join("resultados", "validacao_cmask.json")
    with open(caminho_saida, "w", encoding="utf-8") as arquivo:
        json.dump(saida, arquivo, ensure_ascii=False, indent=2)

    print(f"\nResultados salvos em: {caminho_saida}")