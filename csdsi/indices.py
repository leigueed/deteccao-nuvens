import numpy as np


def calcular_pixels_validos(blue, green, red, nir):
    # Um pixel só é considerado válido quando todas as bandas possuem
    # valor diferente de zero. O resultado é uma máscara booleana
    return (blue != 0) & (green != 0) & (red != 0) & (nir != 0)


def calcular_ci1(blue, green, red, nir):
    # Soma as três bandas para usá-las como denominador do CI1
    soma_visivel = blue + green + red

    # Inicializa o resultado com zero, inclusive para pixels sem dados
    ci1 = np.zeros(
        blue.shape,
        dtype=np.float32,
    )

    # CI1 = (3 * NIR) / (Blue + Green + Red)
    # A divisão só ocorre onde o denominador não é zero, evitando erro
    # numérico e mantendo zero nos pixels sem informação
    np.divide(
        3.0 * nir,
        soma_visivel,
        out=ci1,
        where=soma_visivel != 0,
    )

    return ci1


def calcular_ci2(blue, green, red, nir):
    # CI2 representa a média das quatro bandas espectrais para cada pixe
    return (blue + green + red + nir) / 4.0
