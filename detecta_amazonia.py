import glob
import os

import matplotlib.pyplot as plt
import numpy as np
import rasterio
from scipy.ndimage import median_filter


def detect_clouds_amazonia(pasta_imagem, porcentagem_inpe=None):
    """
    Detecta nuvens em imagens AMAZONIA-1 WFI (4 bandas: BAND1,2,3,4)
    Usa as fórmulas simplificadas do artigo, the CSD-SI paper by Zhai et al. (sem SWIR):
    CI1 = (3 * NIR) / (Blue + Green + Red)
    CI2 = (Blue + Green + Red + NIR) / 4
    """
    band1 = glob.glob(os.path.join(pasta_imagem, "*BAND1.tiff")) or glob.glob(
        os.path.join(pasta_imagem, "*BAND1.tif")
    )
    band2 = glob.glob(os.path.join(pasta_imagem, "*BAND2.tiff")) or glob.glob(
        os.path.join(pasta_imagem, "*BAND2.tif")
    )
    band3 = glob.glob(os.path.join(pasta_imagem, "*BAND3.tiff")) or glob.glob(
        os.path.join(pasta_imagem, "*BAND3.tif")
    )
    band4 = glob.glob(os.path.join(pasta_imagem, "*BAND4.tiff")) or glob.glob(
        os.path.join(pasta_imagem, "*BAND4.tif")
    )

    if not (band1 and band2 and band3 and band4):
        print("ERRO: Faltam bandas! Você precisa ter BAND1, BAND2, BAND3 e BAND4.")
        print(f"BAND1: {band1}")
        print(f"BAND2: {band2}")
        print(f"BAND3: {band3}")
        print(f"BAND4: {band4}")
        return None

    print("Todas as 4 bandas encontradas!")

    with rasterio.open(band1[0]) as src:
        blue = src.read(1).astype(np.float32)
        perfil = src.profile
    with rasterio.open(band2[0]) as src:
        green = src.read(1).astype(np.float32)
    with rasterio.open(band3[0]) as src:
        red = src.read(1).astype(np.float32)
    with rasterio.open(band4[0]) as src:
        nir = src.read(1).astype(np.float32)

    print("Bandas carregadas!")

    # Cálculo dos índices
    soma_visivel = blue + green + red
    soma_visivel = np.where(soma_visivel == 0, 1e-6, soma_visivel)

    CI1 = (3.0 * nir) / soma_visivel
    CI2 = (blue + green + red + nir) / 4.0

    # Limiares
    T1 = 1.0
    T2_coef = 1 / 3  # Ajuste aqui se quiser detectar mais (diminua) ou menos (aumente)
    T2 = np.mean(CI2) + T2_coef * (np.max(CI2) - np.mean(CI2))

    # Regra de decisão: (|CI1 - 1| < T1) OU (CI2 > T2)
    condicao_ci1 = np.abs(CI1 - 1.0) < T1
    condicao_ci2 = CI2 > T2
    cloud_mask = np.logical_or(condicao_ci1, condicao_ci2).astype(np.uint8) * 255

    # Filtro mediana para limpar ruído
    cloud_mask = median_filter(cloud_mask, size=7)

    print("Máscara gerada!")

    # ------------------------------------------------------------
    # CÁLCULO DA PORCENTAGEM DE NUVENS
    # ------------------------------------------------------------
    total_pixels = cloud_mask.size
    pixels_nuvem = np.sum(cloud_mask > 0)
    porcentagem_nuvens = (pixels_nuvem / total_pixels) * 100

    print("=" * 60)
    print("RESULTADO DA DETECÇÃO DE NUVENS")
    print("=" * 60)
    print(f"Total de pixels na imagem: {total_pixels:,}")
    print(f"Pixels detectados como nuvem: {pixels_nuvem:,}")
    print(f"Porcentagem de nuvens: {porcentagem_nuvens:.2f}%")
    print("-" * 60)

    # Compara com o % do INPE (se fornecido)
    if porcentagem_inpe is not None:
        diferenca = abs(porcentagem_nuvens - porcentagem_inpe)
        print(f"Porcentagem informada pelo INPE: {porcentagem_inpe:.2f}%")
        print(f"Diferença entre os valores: {diferenca:.2f}%")

        if diferenca <= 5:
            print("A diferença é pequena (≤ 5%). Algoritmo consistente com o INPE.")
        elif diferenca <= 10:
            print("Diferença moderada (≤ 10%). Pode ser devido a diferentes limiares.")
        else:
            print("Diferença grande (> 10%). Verifique os limiares ou a imagem.")
        print("=" * 60)

    # Salva a máscara
    perfil.update(dtype=rasterio.uint8, count=1, nodata=0)  # pyright: ignore[reportAttributeAccessIssue]
    with rasterio.open("mascara_amazonia_nuvens.tif", "w", **perfil) as dst:
        dst.write(cloud_mask, 1)

    print("Máscara salva como 'mascara_amazonia_nuvens.tif'")

    return cloud_mask, CI1, CI2, T2, porcentagem_nuvens


if __name__ == "__main__":
    pasta = "/home/leigueed/imagens_amazonia_nuvem"

    # -------------------------------------------------------------
    # PORCENTAGEM DO INPE: cloud_cover = 80
    # -------------------------------------------------------------
    porcentagem_inpe = 80.0

    print(f"Procurando imagens em: {pasta}")
    resultado = detect_clouds_amazonia(pasta, porcentagem_inpe)

    if resultado is not None:
        mask, ci1, ci2, t2, pct = resultado

        print("\nArquivo salvo: mascara_amazonia_nuvens.tif")
        print(f"Porcentagem calculada: {pct:.2f}%")
        if porcentagem_inpe is not None:
            print(f"Porcentagem do INPE: {porcentagem_inpe:.2f}%")

        # Mostra o gráfico
        plt.figure(figsize=(14, 4))
        plt.subplot(1, 3, 1)
        plt.imshow(ci1, cmap="viridis", vmin=0.5, vmax=1.5)
        plt.title("CI1 (quanto mais perto de 1, mais nuvem)")
        plt.colorbar()

        plt.subplot(1, 3, 2)
        plt.imshow(ci2, cmap="plasma")
        plt.title(f"CI2 (Limiar T2 = {t2:.2f})")
        plt.colorbar()

        plt.subplot(1, 3, 3)
        plt.imshow(mask, cmap="gray")
        plt.title(f"Máscara Final - {pct:.1f}% nuvem")
        plt.show()

        print("\nProcessamento concluído com sucesso!")
