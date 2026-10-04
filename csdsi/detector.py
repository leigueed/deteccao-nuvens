import numpy as np
import rasterio

from csdsi.arquivos import localizar_bandas
from csdsi.indices import (
    calcular_ci1,
    calcular_ci2,
    calcular_pixels_validos,
)


def calcular_estatisticas_ci2(pasta):
    # Calcula a média e o maior valor de CI2 da cena. Essas estatísticas servem de base para definir o limiar T2
    bandas = localizar_bandas(pasta)

    soma_ci2 = 0.0
    quantidade_validos = 0
    max_ci2 = -np.inf

    with (
        rasterio.open(bandas["blue"]) as blue_src,
        rasterio.open(bandas["green"]) as green_src,
        rasterio.open(bandas["red"]) as red_src,
        rasterio.open(bandas["nir"]) as nir_src,
    ):
        # Processa um bloco por vez para reduzir o uso de memória
        for _, window in blue_src.block_windows(1):
            blue = blue_src.read(
                1,
                window=window,
            ).astype(np.float32)

            green = green_src.read(
                1,
                window=window,
            ).astype(np.float32)

            red = red_src.read(
                1,
                window=window,
            ).astype(np.float32)

            nir = nir_src.read(
                1,
                window=window,
            ).astype(np.float32)

            pixels_validos = calcular_pixels_validos(
                blue,
                green,
                red,
                nir,
            )

            if not np.any(pixels_validos):
                continue

            # Considera somente os valores de CI2 associados a pixels válidos
            ci2 = calcular_ci2(
                blue,
                green,
                red,
                nir,
            )

            valores_validos = ci2[pixels_validos]

            soma_ci2 += np.sum(
                valores_validos,
                dtype=np.float64,
            )

            quantidade_validos += valores_validos.size

            max_ci2 = max(
                max_ci2,
                np.max(valores_validos),
            )

    if quantidade_validos == 0:
        raise RuntimeError("Nenhum pixel válido encontrado.")

    # A média é calculada globalmente, usando todos os pixels válidos da cena
    media_ci2 = soma_ci2 / quantidade_validos

    return (
        media_ci2,
        max_ci2,
        quantidade_validos,
    )


def calcular_t2(media_ci2, max_ci2, t2_coef):
    # Interpola o limiar T2 entre a média e o máximo de CI2 conforme o coeficiente escolhido para o teste
    return media_ci2 + t2_coef * (max_ci2 - media_ci2)


def detectar_nuvens(ci1, ci2, pixels_validos, t1, t2):
    # Um pixel é classificado como nuvem quando atende as condições dos índices
    condicao_ci1 = np.abs(ci1 - 1.0) < t1
    condicao_ci2 = ci2 > t2

    return condicao_ci1 & condicao_ci2 & pixels_validos


def calcular_mascara_nuvem(blue, green, red, nir, t1, t2):
    # Calcula os índices espectrais do bloco e produz a máscara booleana dos pixels classificados como nuvem
    pixels_validos = calcular_pixels_validos(
        blue,
        green,
        red,
        nir,
    )

    ci1 = calcular_ci1(blue, green, red, nir)
    ci2 = calcular_ci2(blue, green, red, nir)

    mascara_nuvem = detectar_nuvens(
        ci1,
        ci2,
        pixels_validos,
        t1,
        t2,
    )

    return mascara_nuvem, pixels_validos


def calcular_cobertura_csdsi(pasta, t1, t2):
    # Calcula a porcentagem de pixels válidos classificados como nuvem em toda a cena
    bandas = localizar_bandas(pasta)

    total_pixels_validos = 0
    total_pixels_nuvem = 0

    with (
        rasterio.open(bandas["blue"]) as blue_src,
        rasterio.open(bandas["green"]) as green_src,
        rasterio.open(bandas["red"]) as red_src,
        rasterio.open(bandas["nir"]) as nir_src,
    ):
        # A contagem é acumulada por bloco, sem manter o raster completo na memória
        for _, window in blue_src.block_windows(1):
            blue = blue_src.read(
                1,
                window=window,
            ).astype(np.float32)

            green = green_src.read(
                1,
                window=window,
            ).astype(np.float32)

            red = red_src.read(
                1,
                window=window,
            ).astype(np.float32)

            nir = nir_src.read(
                1,
                window=window,
            ).astype(np.float32)

            mascara_nuvem, pixels_validos = calcular_mascara_nuvem(
                blue,
                green,
                red,
                nir,
                t1,
                t2,
            )

            if not np.any(pixels_validos):
                continue

            # Soma os pixels válidos e os pixels válidos classificados como nuvem para calcular a cobertura ao final
            total_pixels_validos += np.count_nonzero(pixels_validos)

            total_pixels_nuvem += np.count_nonzero(mascara_nuvem)

    return total_pixels_nuvem / total_pixels_validos * 100
