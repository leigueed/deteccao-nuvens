# ☁️ Detecção de nuvens em cenas AMAZÔNIA-1 🛰️

Este projeto implementa um método de detecção de nuvens para cenas do satélite
brasileiro AMAZÔNIA-1. O processamento utiliza as bandas espectrais do sensor
WFI e foi adaptado do trabalho de Zhai et al. (2018), baseado nos índices
espectrais CI1 e CI2.

O objetivo do projeto é estimar a cobertura de nuvens de cada cena, investigar
qual configuração do detector mais se aproxima do valor `cloud_cover` informado
no catálogo do INPE e validar o resultado pixel a pixel usando máscaras CMASK.

## Método

As bandas utilizadas são:

| Arquivo | Banda utilizada |
| --- | --- |
| `BAND1` | Azul (`blue`) |
| `BAND2` | Verde (`green`) |
| `BAND3` | Vermelho (`red`) |
| `BAND4` | Infravermelho próximo (`nir`) |

Para cada pixel válido, são calculados os índices:

```text
CI1 = (3 * NIR) / (Blue + Green + Red)
CI2 = (Blue + Green + Red + NIR) / 4
```

Pixels com valor zero em qualquer uma das quatro bandas são tratados como
inválidos e não participam dos cálculos de cobertura ou das estatísticas.

Um pixel é classificado como nuvem quando as duas condições abaixo são
verdadeiras:

```text
|CI1 - 1| < T1  E  CI2 > T2
```

`T1` controla a proximidade do CI1 em relação a 1. O valor padrão é `1.0`.
O `T2` é calculado para cada cena a partir da média e do maior valor de CI2:

```text
T2 = média_CI2 + t2_coef * (máximo_CI2 - média_CI2)
```

A função que implementa esse cálculo é `calcular_t2` em `csdsi/detector.py`.

O projeto testa os seguintes valores de `t2_coef`:

```text
1/10, 1/9, 1/8, 1/7, 1/6, 1/5, 1/4, 1/3, 1/2
```

Para cada valor, a cobertura CSD-SI é comparada com o `cloud_cover` do
catálogo. O coeficiente selecionado é o que produz, em média, a menor
diferença absoluta em relação à referência.

## Fluxo do projeto

### Análise e calibração

`main.py` percorre as cenas definidas em `config.py`. Para cada cena, o sistema:

1. Localiza as quatro bandas GeoTIFF.
2. Calcula as estatísticas globais do CI2.
3. Testa todos os coeficientes definidos em `VALORES_T2_COEF`.
4. Calcula a cobertura CSD-SI para cada configuração.
5. Compara o resultado com o `cloud_cover` do catálogo.
6. Exibe o melhor resultado individual da cena.

Ao final, os resultados de todas as cenas são agrupados por coeficiente e
ordenados pela diferença média. O primeiro item do ranking é a configuração
com melhor aproximação global ao catálogo. Os resultados também são salvos em
`resultados/resultados_t2_coef.json` (ranking e valores por cena/coeficiente).

### Validação com CMASK

`analise/validacao_cmask.py` realiza uma validação independente usando cenas que
possuem uma máscara `CMASK_GRID_SURFACE.tif`. O script gera uma máscara CSD-SI,
compara-a espacialmente com a CMASK e calcula:

- matriz de confusão: TP, TN, FP e FN;
- cobertura indicada pela CMASK;
- cobertura indicada pelo CSD-SI;
- acurácia;
- precisão;
- recall;
- F1-score;
- IoU;
- tempo de processamento, medido com `time.perf_counter()`.

Essa etapa permite avaliar não apenas a porcentagem total de nuvens, mas também
quais pixels foram classificados corretamente.

## Tempo de processamento

Os tempos de execução são medidos com `time.perf_counter()` (relógio monotônico
do Python) e exibidos no terminal com o prefixo `[tempo]`. São registrados:

- tempo de cada coeficiente `t2_coef` na análise exploratória;
- tempo total de cada cena e da análise exploratória completa;
- tempo de validação de cada cena CMASK e da validação completa.

Os valores também são salvos nos JSONs de resultados:

- `resultados/resultados_t2_coef.json` (análise exploratória, com `tempos_processamento_s`);
- `resultados/validacao_cmask.json` (validação CSD-SI × CMASK).

## Representação das máscaras

As máscaras geradas durante a validação usam a seguinte convenção:

| Valor | Significado |
| --- | --- |
| `0` | NoData ou pixel inválido |
| `1` | Pixel válido sem nuvem |
| `255` | Pixel válido classificado como nuvem |

O processamento dos GeoTIFFs é feito por blocos, usando `rasterio`, para evitar
que cenas grandes precisem ser carregadas integralmente na memória.

## Organização dos arquivos

```text
deteccao-nuvens/
├── main.py
├── config.py
├── requirements.txt
├── analise/
│   ├── cobertura.py
│   └── validacao_cmask.py
├── csdsi/
│   ├── arquivos.py
│   ├── detector.py
│   └── indices.py
└── cenas_amazonia1/
    ├── cena_01/
    ├── cena_02/
    └── ...
```

### Responsabilidade dos módulos

- `config.py`: define o diretório das cenas, o valor de `T1`, os valores de
 `cloud_cover` e os coeficientes testados para `T2`.
- `csdsi/arquivos.py`: localiza as bandas `.tif` ou `.tiff` de uma cena.
- `csdsi/indices.py`: calcula os índices CI1, CI2 e a máscara de pixels válidos.
- `csdsi/detector.py`: calcula estatísticas, limiares, máscaras e cobertura.
- `analise/cobertura.py`: executa os testes por cena e gera o ranking global.
- `analise/validacao_cmask.py`: gera máscaras e compara os resultados com a CMASK.
- `main.py`: coordena a análise exploratória de todas as cenas.

## TCC

Esse projeto foi meu objeto de estudo do Trabalho de Conclusão de Curso (TCC) no curso superior em Tecnologia em Análise e Desenvolvimento de Sistemas. Você pode visualizar o PDF neste [link](docs/TCC_EDUARDA_VITÓRIA_LEIGUE_DE_LIMA.pdf).

- Repositório institucional (IFRO): [Trabalho de Conclusão de Curso](http://repositorio.ifro.edu.br/handle/123456789/3017)

## Contribuição

Convido qualquer pessoa a participar contribuindo com código, relatando bugs, escrevendo documentação, criando tutoriais e discutindo o futuro deste projeto.

## Dependências principais

- Python 3.8 ou superior;
- `numpy`, para operações matriciais e cálculos dos índices;
- `rasterio`, para leitura, escrita e processamento dos GeoTIFF.

O projeto utiliza dados de cenas AMAZÔNIA-1 disponibilizados pelo INPE e segue
como referência teórica:

> Zhai, H., Zhang, H., Zhang, L., & Li, P. (2018). Cloud/shadow detection based
> on spectral indices for multi/hyperspectral optical remote sensing imagery.
> *ISPRS Journal of Photogrammetry and Remote Sensing*, 144, 235-253.
