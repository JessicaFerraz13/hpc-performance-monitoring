# HPL multinode e baseline de desempenho

Esta documentação descreve a configuração de referência do High Performance Linpack (HPL) no cluster tuco-tuco, os procedimentos de execução e análise e os resultados utilizados como baseline inicial do projeto `hpc-performance-monitoring`.

A coleta das medições foi realizada em dezembro de 2026, utilizando escalabilidade forte (*strong scaling*): o tamanho do problema permanece fixo enquanto a quantidade de nós aumenta.

## Ambiente experimental

| Componente                              | Configuração                                     |
| --------------------------------------- | -------------------------------------------------- |
| Nós de cálculo disponíveis na coleta | `n002`, `n003`, `n004`                       |
| Recursos por nó                        | 2 sockets × 8 núcleos físicos; 32 CPUs lógicas |
| Escalonador                             | Slurm                                              |
| Benchmark                               | HPL 2.3                                            |
| MPI                                     | Open MPI 4.1.8                                     |
| BLAS                                    | OpenBLAS 0.3.34                                    |
| Compilador                              | GCC 12.1.0                                         |
| Ambiente de software                    | [Spack](../benchmarks/spack-env/)                   |
| Comunicação entre nós                | TCP sobre IPoIB (`ib0`)                          |
| Afinidade                               | 1 rank MPI por núcleo físico; 16 ranks por nó   |
| Threads                                 | `OMP_NUM_THREADS=1` e `OPENBLAS_NUM_THREADS=1` |

O nó `n001` estava indisponível durante a coleta das medições. A instalação do Open MPI não disponibilizava os componentes `openib` e `ucx`; portanto, a comunicação entre nós foi realizada via TCP sobre IPoIB, e não via transporte nativo InfiniBand/RDMA. A seleção da interface OOB permaneceu automática.

## Configuração de referência

- `N = 32768` (matriz principal de 8 GiB, sem considerar estruturas auxiliares).
- `NB = 128`; `PMAP = 1` (column-major); `Threshold = 16.0`.
- `P = 4` e `Q = 4 × número de nós`.
- Demais parâmetros algorítmicos preservados nos arquivos `HPL.dat` de referência.

| Nós | Máquinas          | Ranks MPI | P × Q  | Arquivo de referência                                                |
| ---: | ------------------ | --------: | ------- | --------------------------------------------------------------------- |
|    1 | `n002`           |        16 | 4 × 4  | [`hpl-1-no.dat`](../benchmarks/hpl/configs/reference/hpl-1-no.dat)   |
|    2 | `n002,n003`      |        32 | 4 × 8  | [`hpl-2-nos.dat`](../benchmarks/hpl/configs/reference/hpl-2-nos.dat) |
|    3 | `n002,n003,n004` |        48 | 4 × 12 | [`hpl-3-nos.dat`](../benchmarks/hpl/configs/reference/hpl-3-nos.dat) |

### Seleção dos parâmetros

A seleção automática das interfaces de rede apresentou falhas em execuções multinode. A restrição do BTL TCP a uma única interface permitiu concluir os testes. Nas execuções de validação, IPoIB apresentou desempenho superior ao da Ethernet (`bond0`):

| Nós | Ethernet (GFLOPS) | IPoIB (GFLOPS) |
| ---: | ----------------: | -------------: |
|    2 |            299,95 |         853,27 |
|    3 |            212,37 |        1085,20 |

Foi realizada uma etapa de ajuste experimental (*tuning*), neste *tuning*, foram avaliados os mapeamentos row-major e column-major e, para três nós, as grades 6 × 8 e 4 × 12. A configuração 4 × 12 column-major alcançou 1239,10 GFLOPS, ganho de 14,18% em relação à configuração inicial 6 × 8 row-major com IPoIB. Adotou-se `P = 4` e column-major em todos os cenários para padronizar a execução.

Os testes de validação e tuning foram exploratórios, com uma execução por configuração; seus resultados não integram as estatísticas do baseline. A causa exata das falhas de comunicação não foi determinada.

## Execução do benchmark

Todos os comandos abaixo consideram o diretório raiz do projeto. Com a inicialização do Spack disponível no shell, ative o ambiente experimental:

```bash
spack env activate -p benchmarks/spack-env
```

O script [`run-hpl.sh`](../scripts/run-hpl.sh) identifica os recursos solicitados ao Slurm, seleciona o arquivo de referência, prepara um diretório de trabalho exclusivo e registra os metadados, checksums e resultados. Também aceita um arquivo de configuração como argumento para experimentos específicos.

Exemplo de submissão com três nós (nova execução, com logs separados para preservar a coleta original):

```bash
mkdir -p data/raw/hpl/reproduction

OMPI_MCA_btl_tcp_if_include=ib0 \
sbatch --export=ALL \
       --job-name=hpl-reproduction-3n-r1 \
       --nodes=3 \
       --ntasks=48 \
       --nodelist=n002,n003,n004 \
       --exclusive \
       --output=data/raw/hpl/reproduction/hpl-%j.out \
       --error=data/raw/hpl/reproduction/hpl-%j.err \
       --wait \
       scripts/run-hpl.sh
```

Para outros cenários, ajustar `--nodes`, `--ntasks` e `--nodelist` conforme a tabela de referência. Na coleta de medições original foram realizadas cinco repetições por cenário, sequencialmente, com alocação exclusiva e ordem alternada entre as rodadas (jobs 1150–1164).

## Processamento dos resultados

A análise utiliza Python 3.6.8; a visualização utiliza Matplotlib 3.3.4, NumPy 1.19.5 e backend `Agg`. As bibliotecas de visualização foram instaladas para o usuário, fora do ambiente experimental Spack. Não é necessário ativar o ambiente do HPL para processar os logs.

A partir da raiz do projeto, com os logs originais preservados e as dependências de análise disponíveis:

```bash
python3 scripts/extract-hpl.py
python3 scripts/analyze-hpl.py
python3 scripts/plot-hpl.py
```

| Script                                         | Entrada                              | Saída                                                                                                                                                |
| ---------------------------------------------- | ------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------- |
| [`extract-hpl.py`](../scripts/extract-hpl.py) | Logs `.out` e `.err` do baseline | [`baseline_measurements.csv`](../data/processed/hpl/baseline_measurements.csv): medições, metadados e validações                                 |
| [`analyze-hpl.py`](../scripts/analyze-hpl.py) | `baseline_measurements.csv`        | [`baseline_statistics.csv`](../data/processed/hpl/baseline_statistics.csv) e [`baseline_outliers.csv`](../data/processed/hpl/baseline_outliers.csv) |
| [`plot-hpl.py`](../scripts/plot-hpl.py)       | `baseline_statistics.csv`          | Quatro gráficos PNG em [`plots/hpl/`](../plots/hpl/)                                                                                                |

A extração verifica a validade numérica do HPL, a consistência das configurações, os recursos, a afinidade MPI, os checksums e a composição do baseline. A análise calcula média, mediana, desvio padrão amostral, mínimo, máximo, coeficiente de variação e possíveis outliers por IQR, além de speed-up e eficiência.

> Os scripts atuais foram preparados para a coleta de medições original (1, 2 e 3 nós, cinco repetições por cenário). O processamento regenera os CSVs e gráficos do baseline; não incorpora automaticamente os logs de `reproduction/`. Não misture novas medições com os logs originais.

## Resultados do baseline

Foram mantidas as 15 medições aprovadas nas validações. Os valores abaixo correspondem às médias e aos desvios padrão amostrais das cinco repetições de cada cenário.

| Nós | Ranks MPI |       Tempo (s) | Desempenho (GFLOPS) | Speed-up | Eficiência |
| ---: | --------: | --------------: | ------------------: | -------: | ----------: |
|    1 |        16 | 50,964 ± 0,053 |    460,304 ± 0,480 |    1,000 |     100,00% |
|    2 |        32 | 26,810 ± 0,077 |    875,002 ± 2,503 |    1,901 |      95,05% |
|    3 |        48 | 19,146 ± 0,083 |   1225,280 ± 5,357 |    2,662 |      88,73% |

O speed-up é calculado por `S(p) = T1 / Tp`, e a eficiência por `E(p) = 100 × S(p) / p`, em que `p` é a quantidade de nós e `Tp` é o tempo médio de resolução informado pelo HPL. A referência de um nó utiliza 16 ranks MPI; a eficiência não representa a fração do pico teórico do hardware.

Os coeficientes de variação foram inferiores a 0,5% nas duas métricas, indicando baixa dispersão na coleta de medições. O método IQR (quartis por interpolação linear inclusiva, limites `Q1 − 1,5 × IQR` e `Q3 + 1,5 × IQR`) sinalizou os jobs 1157 e 1159, ambos com um nó. As diferenças em relação às médias foram inferiores a 0,16%; nenhuma medição foi descartada.

Com três nós, o tempo médio diminuiu aproximadamente 62,43% em relação a um nó. A escalabilidade foi sublinear, com eficiência de 88,73%. Os custos de comunicação e sincronização são possíveis fatores associados à perda de eficiência, mas não foram isolados experimentalmente.

## Gráficos de escalabilidade

<p align="center">
  <img src="../plots/hpl/baseline_time.png" width="48%">
  <img src="../plots/hpl/baseline_gflops.png" width="48%">
</p>

<p align="center">
  <img src="../plots/hpl/baseline_speedup.png" width="48%">
  <img src="../plots/hpl/baseline_efficiency.png" width="48%">
</p>

Os gráficos de tempo e GFLOPS apresentam apenas as médias; os desvios padrão permanecem disponíveis no CSV de estatísticas.

## Organização dos artefatos

```text
benchmarks/
├── hpl/configs/
│   ├── preliminary/
│   ├── validation/
│   ├── tuning/
│   └── reference/
└── spack-env/
    ├── spack.yaml
    └── spack.lock
data/
├── raw/hpl/
│   ├── preliminary/
│   ├── validation/
│   ├── tuning/
│   └── baseline/
└── processed/hpl/
    ├── baseline_measurements.csv
    ├── baseline_statistics.csv
    └── baseline_outliers.csv
scripts/
├── run-hpl.sh
├── extract-hpl.py
├── analyze-hpl.py
└── plot-hpl.py
plots/hpl/
```

Estrutura resumida dos artefatos relevantes; arquivos auxiliares foram omitidos.

## Monitoramento histórico e limitações

- Comparar novas medições com a média da configuração correspondente, preservando parâmetros, nós, afinidade, alocação e ambiente de software. Conferir os checksums SHA-256 dos arquivos `HPL.dat` e `spack.lock` registrados nos logs.
- Calcular a variação percentual por `ΔX = 100 × (Xnovo − Xbaseline) / Xbaseline`. Aumento do tempo ou redução dos GFLOPS indica pior desempenho em relação à referência, mas não comprova falha.
- Preservar os logs e resultados originais. Mudanças que comprometam a comparabilidade podem exigir um novo baseline, sem substituir o anterior.
- As cinco repetições caracterizam a variabilidade da coleta, não a variabilidade de longo prazo. Os limites de alerta serão definidos após a coleta de dados históricos.
- O cenário com quatro nós permanece pendente de validação e medição. Não houve busca exaustiva do melhor `NB` ou da melhor grade MPI, nem medição direta do tráfego de rede.
