import os
import glob
import numpy as np
import rasterio

pasta = "/home/leigueed/imagens_amazonia_nuvem"

band1 = glob.glob(os.path.join(pasta, "*BAND1.tiff"))[0]
band2 = glob.glob(os.path.join(pasta, "*BAND2.tiff"))[0]
band3 = glob.glob(os.path.join(pasta, "*BAND3.tiff"))[0]
band4 = glob.glob(os.path.join(pasta, "*BAND4.tiff"))[0]

with rasterio.open(band1) as src:
    blue = src.read(1).astype(np.float32)
with rasterio.open(band2) as src:
    green = src.read(1).astype(np.float32)
with rasterio.open(band3) as src:
    red = src.read(1).astype(np.float32)
with rasterio.open(band4) as src:
    nir = src.read(1).astype(np.float32)

soma_visivel = blue + green + red
soma_visivel = np.where(soma_visivel == 0, 1e-6, soma_visivel)

CI1 = (3.0 * nir) / soma_visivel
CI2 = (blue + green + red + nir) / 4.0

T2 = 999999  # Desliga o CI2

print("Testando T1 entre 1.00 e 1.20 (passo 0.01):")
print("=" * 60)

for T1 in [1.00, 1.01, 1.02, 1.03, 1.04, 1.05, 1.06, 1.07, 1.08, 1.09, 
           1.10, 1.11, 1.12, 1.13, 1.14, 1.15, 1.16, 1.17, 1.18, 1.19, 1.20]:
    condicao_ci1 = np.abs(CI1 - 1.0) < T1
    condicao_ci2 = CI2 > T2
    mask = np.logical_or(condicao_ci1, condicao_ci2)
    pct = (np.sum(mask) / mask.size) * 100
    diferenca = abs(pct - 70.0)
    
    # Marca o melhor com um asterisco
    if diferenca < 0.5:
        print(f"T1 = {T1:.2f}  →  {pct:.2f}%  (diferença: {diferenca:.2f}%)  ✅ MELHOR!")
    elif diferenca < 1.0:
        print(f"T1 = {T1:.2f}  →  {pct:.2f}%  (diferença: {diferenca:.2f}%)  👍 BOM")
    else:
        print(f"T1 = {T1:.2f}  →  {pct:.2f}%  (diferença: {diferenca:.2f}%)")
