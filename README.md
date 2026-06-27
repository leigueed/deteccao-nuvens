# ☁️ Detecção de Nuvens em Imagens AMAZÔNIA-1 com Python

Este projeto desenvolve um algoritmo para detecção automática de nuvens em imagens do satélite brasileiro **AMAZÔNIA-1**, utilizando dados abertos fornecidos pelo **INPE**. O método é baseado em índices espectrais e foi adaptado a partir do artigo científico *"Cloud/shadow detection based on spectral indices"* (Zhai et al., 2018).

## Referência Teórica 📖️

O algoritmo utiliza os índices espectrais **CI1** e **CI2**, propostos no artigo:

> Zhai, H., Zhang, H., Zhang, L., & Li, P. (2018). Cloud/shadow detection based on spectral indices for multi/hyperspectral optical remote sensing imagery. *ISPRS Journal of Photogrammetry and Remote Sensing*, 144, 235-253.

Os índices foram adaptados para o sensor **WFI** do satélite **AMAZÔNIA-1**, que possui as bandas: Azul, Verde, Vermelho e Infravermelho Próximo (NIR).

## Método 📝

#### Índices utilizados:
```bash
CI1 = (3 * NIR) / (Blue + Green + Red)
CI2 = (Blue + Green + Red + NIR) / 4
```
#### Classificação:

Um pixel é classificado como **nuvem** se atender a pelo menos uma das condições:
```bash
|CI1 - 1| < T1 OU CI2 > T2
```
Onde:
- `T1` é um limiar de similaridade espectral (padrão: 1.0)
- `T2` é um limiar de brilho (calculado automaticamente a partir da imagem)

O resultado é uma **máscara binária** onde:
- **Branco (255)** = Nuvem
- **Preto (0)** = Solo, vegetação, água ou fumaça

## Estrutura do Projeto 📂️

| Ferramenta | Descrição |
|------------|-----------|
| **Python 3.8+** | Linguagem de programação |
| **rasterio** | Leitura e escrita de arquivos GeoTIFF |
| **numpy** | Operações matemáticas e matriciais |
| **scipy** | Filtro mediana para pós-processamento |
| **matplotlib** | Visualização dos resultados |

```bash
deteccao-nuvens/
│
├── detecta_amazonia.py # Script principal
├── testa_limiares.py # Teste de sensibilidade do T2
├── testa_t1.py # Teste de sensibilidade do T1
├── testa_t1_ultrafino.py # Teste refinado do T1
├── requirements.txt # Bibliotecas necessárias
├── .gitignore # Arquivos ignorados pelo Git
└── README.md # Este arquivo
```

## Como usar? ⚙️

#### 1. Clone o repositório

```bash
git clone https://github.com/leigueed/deteccao-nuvens.git
cd deteccao-nuvens
```

#### 2. Crie e ative um ambiente virtual

```bash
python -m venv venv_cloud
source venv_cloud/bin/activate  # Linux/Mac
# ou
venv_cloud\Scripts\activate     # Windows
```

#### 3. Instale as dependências

```bash
pip install -r requirements.txt
```

#### 4. Baixe as imagens do satélite AMAZÔNIA-1

- Acesse o catálogo do INPE: http://www.dgi.inpe.br/catalogo/ 🔗;
- Selecione o satélite AMAZÔNIA-1;
- Escolha uma cena com cobertura de nuvens (ex.: cloud_cover > 50%);
- Baixe as bandas 1 (Azul), 2 (Verde), 3 (Vermelho) e 4 (Infravermelho);
- Coloque os arquivos .tiff na mesma pasta do script.

#### 5. Execute o script principal

```bash
python detecta_amazonia.py
```

#### 6. Resultados

O script irá:

- Calcular os índices CI1 e CI2;
- Gerar a máscara binária de nuvens;
- Salvar o arquivo mascara_amazonia_nuvens.tif;
- Exibir um gráfico com os resultados;
- Mostrar a porcentagem de nuvens detectada.

#### 7. Testes de sensibilidade (OPCIONAL)

Para ajustar os limiares e verificar a influência dos parâmetros:

```bash
python testa_limiares.py   # Testa diferentes valores de T2
python testa_t1.py         # Testa diferentes valores de T1
python testa_t1_ultrafino.py # Teste refinado do T1
```

## Contato 📨️

GitHub: https://github.com/leigueed

LinkedIn: www.linkedin.com/in/eduarda-leigue
