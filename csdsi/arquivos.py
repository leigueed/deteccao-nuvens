import glob
import os


def localizar_banda(pasta, banda):
    # Procura a banda informada dentro da pasta, aceitando as extensões
    # GeoTIFF mais comuns: .tif e .tiff
    arquivos = glob.glob(os.path.join(pasta, f"*{banda}.tif")) + glob.glob(
        os.path.join(pasta, f"*{banda}.tiff")
    )

    # Interrompe o processamento com uma mensagem clara quando a banda
    # necessária não foi encontrada
    if not arquivos:
        raise FileNotFoundError(f"{banda} não encontrada em {pasta}")

    # Retorna o primeiro arquivo que corresponde ao padrão de busca
    return arquivos[0]


def localizar_bandas(pasta):
    # Traduz os nomes das bandas nos arquivos para nomes usados pelo cálculo
    # dos índices espectrais
    return {
        "blue": localizar_banda(pasta, "BAND1"),
        "green": localizar_banda(pasta, "BAND2"),
        "red": localizar_banda(pasta, "BAND3"),
        "nir": localizar_banda(pasta, "BAND4"),
    }
