from pathlib import Path

PASTA_PRINCIPAL = Path(__file__).resolve().parent / "cenas_amazonia1"

# Valor do atributo cloud_cover informado no catálogo
# para cada cena selecionada.
CENAS = {
    "cena_01": 20,
    "cena_02": 30,
    "cena_03": 40,
    "cena_04": 50,
    "cena_05": 60,
    "cena_06": 70,
    "cena_07": 80,
    "cena_08": 90,
}

# Parâmetros do CSD-SI
T1 = 1.0

VALORES_T2_COEF = [
    1 / 10,
    1 / 9,
    1 / 8,
    1 / 7,
    1 / 6,
    1 / 5,
    1 / 4,
    1 / 3,
    1 / 2,
]
