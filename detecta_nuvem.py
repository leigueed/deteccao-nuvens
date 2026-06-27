import numpy as np
import rasterio
from scipy.ndimage import median_filter
import matplotlib.pyplot as plt

# ------------------------------------------------------------
# 1. PARÂMETROS FIXOS (baseados no artigo, seção 2.3.2)
# ------------------------------------------------------------
T1 = 1.0          # Limiar para CI1 (nuvem tem CI1 ~ 1)
T2_COEF = 1/3     # Coeficiente t2 para ajuste automático do T2
KERNEL_SIZE = 7   # Tamanho do filtro mediana (remove ruído)

# ------------------------------------------------------------
# 2. FUNÇÃO PRINCIPAL
# ------------------------------------------------------------
def detect_clouds(img_path, output_mask_path):
    """
    Detecta nuvens usando CI1 e CI2 (APENAS nuvens, sem sombra).
    Funciona para Landsat 8/9 (Bandas: 2=Azul, 3=Verde, 4=Verm, 5=NIR, 6=SWIR1)
    """
    with rasterio.open(img_path) as src:
        # Lê as bandas necessárias (índices 0-based no rasterio)
        blue = src.read(2).astype(np.float32)   # Banda 2
        green = src.read(3).astype(np.float32)  # Banda 3
        red = src.read(4).astype(np.float32)    # Banda 4
        nir = src.read(5).astype(np.float32)    # Banda 5
        swir1 = src.read(6).astype(np.float32)  # Banda 6
        
        # Perfil da imagem (para salvar depois)
        profile = src.profile
        
    # --------------------------------------------------------
    # PASSO 1: Cálculo do CI1 (Equação 1-a do artigo)
    # CI1 = (NIR + SWIR1) / (Blue + Green + Red)
    # --------------------------------------------------------
    soma_visivel = blue + green + red
    # Evita divisão por zero (pixels muito escuros)
    soma_visivel = np.where(soma_visivel == 0, 1e-6, soma_visivel)
    CI1 = (nir + swir1) / soma_visivel
    
    # --------------------------------------------------------
    # PASSO 2: Cálculo do CI2 (Equação 1-b do artigo)
    # CI2 = média de todas as bandas (brilho absoluto)
    # --------------------------------------------------------
    CI2 = (blue + green + red + nir + swir1) / 5.0
    
    # --------------------------------------------------------
    # PASSO 3: Limiar Adaptativo para T2 (Equação 5 do artigo)
    # T2 = mean(CI2) + t2 * (max(CI2) - mean(CI2))
    # --------------------------------------------------------
    T2 = np.mean(CI2) + T2_COEF * (np.max(CI2) - np.mean(CI2))
    
    # --------------------------------------------------------
    # PASSO 4: Regra de decisão (Equação 2 do artigo)
    # Nuvem se: (|CI1 - 1| < T1) OU (CI2 > T2)
    # --------------------------------------------------------
    condicao_ci1 = np.abs(CI1 - 1.0) < T1
    condicao_ci2 = CI2 > T2
    cloud_mask = np.logical_or(condicao_ci1, condicao_ci2).astype(np.uint8) * 255
    
    # --------------------------------------------------------
    # PASSO 5: Pós-processamento (Filtro Mediana)
    # Remove pixels isolados (ruído sal-e-pimenta)
    # --------------------------------------------------------
    cloud_mask = median_filter(cloud_mask, size=KERNEL_SIZE)
    
    # --------------------------------------------------------
    # PASSO 6: Salva a máscara como GeoTIFF
    # --------------------------------------------------------
    profile.update(dtype=rasterio.uint8, count=1, nodata=0)
    with rasterio.open(output_mask_path, 'w', **profile) as dst:
        dst.write(cloud_mask, 1)
    
    # Retorna também para visualização
    return cloud_mask, CI1, CI2, T2

# ------------------------------------------------------------
# 3. EXECUÇÃO (Mude o caminho da sua imagem)
# ------------------------------------------------------------
if __name__ == "__main__":
    # ATENÇÃO: Coloque o caminho da sua imagem Landsat 8/9 aqui
    imagem_entrada = "imagem_entrada.tif"
    imagem_saida = "mascara_nuvens_resultado.tif"
    
    mask, ci1, ci2, t2 = detect_clouds(imagem_entrada, imagem_saida)
    
    # Plotagem rápida para conferir visualmente
    plt.figure(figsize=(12, 4))
    plt.subplot(1, 3, 1)
    plt.title("CI1 (Quanto mais perto de 1, mais nuvem)")
    plt.imshow(ci1, cmap='viridis', vmin=0.5, vmax=1.5)
    plt.colorbar()
    
    plt.subplot(1, 3, 2)
    plt.title(f"CI2 (Limiar T2 = {t2:.2f})")
    plt.imshow(ci2, cmap='plasma')
    plt.colorbar()
    
    plt.subplot(1, 3, 3)
    plt.title("Máscara Final (Branco = Nuvem)")
    plt.imshow(mask, cmap='gray')
    plt.show()
    
    print(f"Máscara salva em: {imagem_saida}")
    print(f"Total de pixels detectados como nuvem: {np.sum(mask > 0)}")
