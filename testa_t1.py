import os
import glob
import numpy as np
import rasterio
from scipy.ndimage import median_filter

pasta = "/home/leigueed/imagens_amazonia_nuvem"

# Carrega as bandas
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

# Desabilita o CI2 (coloca T2 muito alto)
T2 = 999999
mean_CI2 = np.mean(CI2)

print("Testando diferentes valores de T1:")
print("=" * 50)

for T1 in [0.1, 0.2, 0.3, 0.5, 0.7, 1.0, 1.5, 2.0]:
    condicao_ci1 = np.abs(CI1 - 1.0) < T1
    condicao_ci2 = CI2 > T2
    mask = np.logical_or(condicao_ci1, condicao_ci2)
    pct = (np.sum(mask) / mask.size) * 100
    diferenca = abs(pct - 70.0)
    print(f"T1 = {T1:.1f}  →  {pct:.2f}%  (diferença: {diferenca:.2f}%)")
