# HPL — Estabelecimento da referência de desempenho

Este documento descreve os procedimentos de validação da execução distribuída, ajuste experimental dos parâmetros e estabelecimento de uma referência de desempenho (*baseline*) utilizando o High Performance Linpack (HPL) no *cluster* Tuco-Tuco.

Os experimentos foram realizados após a configuração do ambiente de software e a validação funcional do HPL, descritas nos seguintes documentos:

- [Ambiente computacional — *cluster* Tuco-Tuco](cluster.md);
- [Ambiente de software](software-environment.md);
- [Metodologia experimental](benchmark-methodology.md);
- [HPL — Configuração e execução preliminar](hpl-preliminary.md).

## Objetivos

- Validar a execução do HPL nos nós computacionais disponíveis.
- Avaliar a influência da interface de comunicação entre os nós.
- Avaliar diferentes grades lógicas e mapeamentos dos processos MPI.
- Estabelecer uma configuração experimental de referência.
- Avaliar a escalabilidade forte do HPL.
- Estabelecer uma referência de desempenho para comparação com medições posteriores.

## Ambiente experimental

Os experimentos foram realizados utilizando o ambiente de software Spack configurado para o HPL, preservando as versões e dependências utilizadas na execução preliminar.

| Componente | Configuração |
| --- | --- |
| Nós computacionais disponíveis | `n002`, `n003` e `n004` |
| Núcleos físicos por nó | 16 |
| CPUs lógicas por nó | 32 |
| Escalonador | Slurm |
| HPL | 2.3 |
| Open MPI | 4.1.8 |
| OpenBLAS | 0.3.34 |
| GCC | 12.1.0 |
| Ambiente Spack | `benchmarks/spack-env/` |
| Processos MPI por nó | 16 |
| *Threads* por processo | 1 |

O nó `n001` encontrava-se indisponível durante a realização dos experimentos, restringindo a coleta de medições às configurações de um, dois e três nós.

As características da infraestrutura e os procedimentos de configuração do ambiente estão descritos em [Ambiente computacional — *cluster* Tuco-Tuco](cluster.md) e [Ambiente de software](software-environment.md).

## Validação da execução distribuída

### Configuração inicial

Para os experimentos de validação, o tamanho do problema foi ampliado de `N = 8192`, utilizado na execução preliminar, para `N = 32768`.

A matriz de coeficientes passou a ocupar aproximadamente 8 GiB de memória, sem considerar as estruturas auxiliares utilizadas pelo HPL.

O tamanho dos blocos (`NB = 128`) e os demais parâmetros algorítmicos foram preservados. As grades lógicas de processos foram ajustadas conforme a quantidade de nós.

| Nós | Processos MPI | P × Q | Mapeamento |
| ---: | ---: | --- | --- |
| 1 | 16 | 4 × 4 | *row-major* |
| 2 | 32 | 4 × 8 | *row-major* |
| 3 | 48 | 6 × 8 | *row-major* |
| 4 | 64 | 8 × 8 | *row-major* |

Os arquivos utilizados nessa etapa estão disponíveis em [`benchmarks/hpl/configs/validation/`](../benchmarks/hpl/configs/validation/).

A configuração de quatro nós foi preparada, mas não executada devido à indisponibilidade do nó `n001`.

### Validação individual dos nós

Inicialmente, o HPL foi executado individualmente em cada nó computacional disponível, utilizando a mesma configuração do problema e 16 processos MPI.

| JobID | Nó | Tempo (s) | GFLOPS | Validação |
| ---: | --- | ---: | ---: | --- |
| `1138` | `n002` | 50,93 | 460,56 | `PASSED` |
| `1139` | `n003` | 49,82 | 470,90 | `PASSED` |
| `1140` | `n004` | 49,44 | 474,52 | `PASSED` |

Os três nós concluíram os experimentos com aprovação da validação numérica e apresentaram valores próximos de desempenho computacional.

Como foi realizada apenas uma execução por nó, os resultados não permitem estabelecer diferenças sistemáticas de desempenho entre eles.

### Comunicação MPI entre os nós

A seleção automática das interfaces de rede apresentou falhas durante as primeiras tentativas de execução distribuída. A restrição do componente BTL `tcp` a uma única interface permitiu concluir os experimentos. A causa exata das falhas não foi determinada.

A instalação do Open MPI utilizada nesta etapa não disponibilizava os componentes necessários para comunicação nativa InfiniBand/RDMA. A utilização desse mecanismo de comunicação foi investigada posteriormente, conforme descrito na seção [Avaliação complementar com InfiniBand nativo](#avaliação-complementar-com-infiniband-nativo).

Foram avaliadas duas alternativas de comunicação entre os nós:

| Interface | Mecanismo de comunicação |
| --- | --- |
| `bond0` | TCP sobre Ethernet |
| `ib0` | TCP sobre IPoIB |

A seleção da interface foi realizada por meio da variável de ambiente `OMPI_MCA_btl_tcp_if_include`.

**Selecionar a interface Ethernet:**

```bash
export OMPI_MCA_btl_tcp_if_include=bond0
```

**Selecionar a interface IPoIB:**

```bash
export OMPI_MCA_btl_tcp_if_include=ib0
```

A seleção das interfaces utilizadas para a comunicação OOB permaneceu automática.

### Comparação entre Ethernet e IPoIB

Foram realizadas execuções com dois e três nós, preservando os conjuntos de nós, as grades lógicas e os demais parâmetros experimentais em cada comparação.

| JobID | Nós | P × Q | Interface | Tempo (s) | GFLOPS |
| ---: | ---: | --- | --- | ---: | ---: |
| `1141` | 2 | 4 × 8 | Ethernet | 78,21 | 299,95 |
| `1142` | 2 | 4 × 8 | IPoIB | 27,49 | 853,27 |
| `1143` | 3 | 6 × 8 | Ethernet | 110,46 | 212,37 |
| `1144` | 3 | 6 × 8 | IPoIB | 21,62 | 1085,20 |

Todos os experimentos apresentaram aprovação da validação numérica.

A utilização do IPoIB resultou em menor tempo de execução e maior desempenho computacional em comparação com a Ethernet.

Com o aumento de dois para três nós, o desempenho computacional diminuiu utilizando Ethernet e aumentou utilizando IPoIB.

Os temporizadores internos do HPL também apresentaram diferenças expressivas entre as interfaces.

| Temporizador | 2 nós Ethernet | 2 nós IPoIB | 3 nós Ethernet | 3 nós IPoIB |
| --- | ---: | ---: | ---: | ---: |
| `rfact` | 2,63 | 0,53 | 5,53 | 0,67 |
| `pfact` | 2,52 | 0,43 | 5,46 | 0,61 |
| `mxswp` | 2,48 | 0,40 | 5,43 | 0,59 |
| `update` | 71,87 | 25,30 | 87,41 | 19,09 |
| `laswp` | 52,51 | 2,41 | 74,14 | 4,05 |
| `up tr sv` | 0,04 | 0,03 | 0,03 | 0,02 |

Os valores são expressos em segundos e correspondem aos tempos agregados máximos registrados pelo HPL.

Destaca-se a redução do tempo registrado em `laswp`, associado às operações de troca de linhas da matriz. Esse comportamento é compatível com a influência dos custos de comunicação sobre o desempenho do algoritmo distribuído.

Entretanto, os temporizadores não representam medições isoladas do tempo de comunicação e incluem etapas sobrepostas ou hierarquicamente relacionadas, não devendo ser somados diretamente.

Diante dos resultados obtidos, a interface `ib0` foi selecionada para os experimentos de referência e para as medições posteriores de monitoramento.

Os registros dessa etapa estão disponíveis em [`data/raw/hpl/validation/`](../data/raw/hpl/validation/).

## Ajuste experimental dos parâmetros

Após a seleção da interface de comunicação, foi realizada uma etapa de ajuste experimental (*tuning*) dos parâmetros relacionados à organização lógica dos processos MPI.

Foram avaliados:

- O formato da grade lógica de processos (`P × Q`);
- O mapeamento dos processos na grade (`PMAP`).

O tamanho do problema, o tamanho dos blocos, o ambiente de software, a quantidade de processos MPI por nó e os demais parâmetros algorítmicos foram preservados.

### Grade lógica e mapeamento dos processos

O parâmetro `PMAP` determina a ordem de associação dos *ranks* MPI às posições da grade lógica do HPL.

| Valor | Mapeamento | Descrição |
| ---: | --- | --- |
| 0 | *row-major* | Distribuição dos *ranks* por linhas |
| 1 | *column-major* | Distribuição dos *ranks* por colunas |

A organização dos processos na grade lógica influencia a distribuição dos blocos da matriz e os padrões de comunicação do algoritmo.

Para três nós, foram avaliadas as grades 6 × 8 e 4 × 12, ambas contendo 48 processos MPI.

Os arquivos de configuração utilizados estão disponíveis em [`benchmarks/hpl/configs/tuning/`](../benchmarks/hpl/configs/tuning/).

### Resultados do ajuste experimental

A tabela apresenta os resultados das etapas de validação e ajuste experimental, considerando as execuções com a interface `ib0` e os mesmos conjuntos de nós em cada comparação.

| JobID | Nós | P × Q | Mapeamento | Tempo (s) | GFLOPS |
| ---: | ---: | --- | --- | ---: | ---: |
| `1138` | 1 | 4 × 4 | *row-major* | 50,93 | 460,56 |
| `1149` | 1 | 4 × 4 | *column-major* | 50,95 | 460,38 |
| `1142` | 2 | 4 × 8 | *row-major* | 27,49 | 853,27 |
| `1145` | 2 | 4 × 8 | *column-major* | 26,79 | 875,64 |
| `1144` | 3 | 6 × 8 | *row-major* | 21,62 | 1085,20 |
| `1146` | 3 | 6 × 8 | *column-major* | 20,21 | 1160,80 |
| `1147` | 3 | 4 × 12 | *row-major* | 19,43 | 1207,60 |
| `1148` | 3 | 4 × 12 | *column-major* | 18,93 | 1239,10 |

Para um nó, a alteração do mapeamento não apresentou diferença expressiva de desempenho. Para dois nós, o mapeamento por colunas apresentou desempenho superior ao mapeamento por linhas.

Para três nós, a configuração 4 × 12 com mapeamento por colunas apresentou o melhor desempenho entre as configurações avaliadas.

Com base nesses resultados, adotou-se `P = 4` e `PMAP = 1` para todas as configurações de referência, padronizando a organização lógica dos processos MPI.

Os experimentos de validação e ajuste experimental tiveram caráter exploratório, com uma execução por configuração. Portanto, os resultados fundamentam a seleção dos parâmetros adotados, mas não estabelecem uma configuração ótima do HPL.

Os registros dos experimentos estão disponíveis em [`data/raw/hpl/tuning/`](../data/raw/hpl/tuning/).

## Configuração de referência

### Tamanho do problema

Os experimentos de referência foram realizados segundo a metodologia de escalabilidade forte (*strong scaling*), mantendo o tamanho do problema constante e aumentando a quantidade de recursos computacionais.

| Parâmetro | Valor |
| --- | ---: |
| Dimensão da matriz (`N`) | 32768 |
| Tamanho dos blocos (`NB`) | 128 |
| Mapeamento (`PMAP`) | 1 |
| Linhas da grade lógica (`P`) | 4 |
| Colunas da grade lógica (`Q`) | 4 × quantidade de nós |

### Parâmetros do algoritmo

Os demais parâmetros algorítmicos utilizados na execução preliminar foram preservados.

| Parâmetro | Valor | Configuração |
| --- | ---: | --- |
| `PFACT` | 1 | Fatoração de painel pelo método Crout |
| `NBMIN` | 4 | Tamanho mínimo para interrupção da recursão |
| `NDIV` | 2 | Quantidade de subdivisões do painel na recursão |
| `RFACT` | 2 | Fatoração recursiva pelo método *right-looking* |
| `BCAST` | 1 | Difusão pelo método *modified one-ring* |
| `DEPTH` | 0 | Profundidade de antecipação (*lookahead*) |
| `SWAP` | 2 | Método misto de troca de linhas |
| *Swapping threshold* | 128 | Limiar utilizado pelo método misto de troca de linhas |
| `L1` | 0 | Armazenamento na forma transposta |
| `U` | 0 | Armazenamento na forma transposta |
| `EQUIL` | 1 | Equilíbrio da distribuição dos dados durante a troca e difusão de linhas |
| `ALIGN` | 8 | Alinhamento em elementos de precisão dupla |
| *Threshold* | 16,0 | Limiar de validação numérica |

### Configurações por quantidade de nós

| Nós | Máquinas | *Ranks* MPI | P × Q | Arquivo de configuração |
| ---: | --- | ---: | --- | --- |
| 1 | `n002` | 16 | 4 × 4 | [`hpl-1-no.dat`](../benchmarks/hpl/configs/reference/hpl-1-no.dat) |
| 2 | `n002`, `n003` | 32 | 4 × 8 | [`hpl-2-nos.dat`](../benchmarks/hpl/configs/reference/hpl-2-nos.dat) |
| 3 | `n002`, `n003`, `n004` | 48 | 4 × 12 | [`hpl-3-nos.dat`](../benchmarks/hpl/configs/reference/hpl-3-nos.dat) |
| 4 | `n001`, `n002`, `n003`, `n004` | 64 | 4 × 16 | [`hpl-4-nos.dat`](../benchmarks/hpl/configs/reference/hpl-4-nos.dat) |

A configuração de quatro nós foi preparada, mas não integra a referência de desempenho estabelecida.

Os arquivos de referência de um, dois e três nós são idênticos aos respectivos arquivos selecionados durante o ajuste experimental, conforme verificado pelos *checksums* SHA-256.

## Configuração da execução

Os experimentos distribuídos foram realizados utilizando o script [`run-hpl.sh`](../scripts/run-hpl.sh), responsável pela preparação do ambiente de execução, seleção da configuração, inicialização dos processos MPI e registro dos resultados.

### Alocação de recursos com Slurm

| Parâmetro | Configuração |
| --- | --- |
| Partição | `all` |
| Quantidade de nós | Definida na submissão |
| Nós computacionais | Definidos na submissão |
| Processos MPI | 16 por nó |
| Alocação exclusiva | Habilitada |
| `--overcommit` | Habilitado |
| Limite de execução | 10 minutos |

A alocação exclusiva foi utilizada para reduzir a interferência de outros *jobs* sobre os recursos computacionais.

A opção `--overcommit` foi necessária devido às divergências entre os recursos físicos dos nós e os recursos registrados no Slurm, conforme descrito em [Ambiente computacional — *cluster* Tuco-Tuco](cluster.md).

### Distribuição e afinidade dos processos MPI

A inicialização dos processos MPI é realizada por meio do `mpirun`, utilizando os seguintes parâmetros:

```bash
mpirun -np "$TASKS" \
       --nooversubscribe \
       --map-by "ppr:${TASKS_PER_NODE}:node" \
       --bind-to core \
       --display-allocation \
       --report-bindings \
       "$VIEW/bin/xhpl"
```

| Parâmetro | Finalidade |
| --- | --- |
| `-np` | Definir a quantidade total de processos MPI |
| `--nooversubscribe` | Impedir a sobrealocação de processos MPI em relação aos *slots* disponíveis |
| `--map-by ppr:16:node` | Distribuir 16 processos MPI por nó |
| `--bind-to core` | Vincular cada processo a um núcleo físico |
| `--display-allocation` | Registrar os nós alocados |
| `--report-bindings` | Registrar a afinidade dos processos |

Essa configuração estabelece a utilização de um processo MPI por núcleo físico, sem utilizar as CPUs lógicas adicionais para aumentar a quantidade de processos.

### Ambiente de execução

As seguintes variáveis foram utilizadas para padronizar as condições experimentais:

```bash
export LC_ALL=C
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export OMPI_MCA_btl_tcp_if_include=ib0
```

Os executáveis do HPL e do Open MPI são disponibilizados por meio da *view* do ambiente Spack.

Para cada execução, é criado um diretório de trabalho temporário, no qual o arquivo de configuração selecionado é copiado com o nome `HPL.dat`.

O script registra:

- Identificação do *job* e horários em UTC;
- Nós alocados e quantidade de processos MPI;
- Configuração das interfaces de comunicação;
- Quantidade de *threads*;
- Executável do HPL e versão do Open MPI;
- *Checksums* SHA-256 do arquivo `spack.lock` e do arquivo `HPL.dat`;
- Conteúdo do arquivo de configuração utilizado;
- Resultados do HPL e registros de afinidade MPI.

## Procedimentos de execução

### Coleta das medições de referência

Foram realizadas cinco repetições independentes para cada configuração, totalizando 15 execuções.

Os experimentos foram submetidos individualmente ao Slurm e executados sequencialmente, alternando a ordem das configurações entre os ciclos de repetição.

| Ciclo de repetição | Primeira execução | Segunda execução | Terceira execução |
| ---: | --- | --- | --- |
| 1 | 1 nó (`1150`) | 2 nós (`1151`) | 3 nós (`1152`) |
| 2 | 2 nós (`1153`) | 3 nós (`1154`) | 1 nó (`1155`) |
| 3 | 3 nós (`1156`) | 1 nó (`1157`) | 2 nós (`1158`) |
| 4 | 1 nó (`1159`) | 3 nós (`1160`) | 2 nós (`1161`) |
| 5 | 2 nós (`1162`) | 1 nó (`1163`) | 3 nós (`1164`) |

Os *jobs* foram identificados segundo o padrão `hpl-baseline-<n>n-r<r>`, em que `n` representa a quantidade de nós e `r` identifica a repetição.

Os registros originais estão disponíveis em [`data/raw/hpl/baseline/`](../data/raw/hpl/baseline/).

### Reprodução dos experimentos

A versão atual do script `run-hpl.sh` estabelece as condições de execução adotadas como referência e direciona os novos resultados para um diretório independente.

**Acessar o diretório do projeto:**

```bash
cd ~/hpc-performance-monitoring
```

**Preparar o diretório de resultados:**

```bash
mkdir -p data/raw/hpl/reproduction
```

**Submeter uma execução com três nós:**

```bash
sbatch \
    --job-name=hpl-reproduction-3n-r1 \
    --nodes=3 \
    --ntasks=48 \
    --nodelist=n002,n003,n004 \
    --wait \
    scripts/run-hpl.sh
```

Para outras configurações, ajustar os parâmetros `--nodes`, `--ntasks` e `--nodelist` conforme a tabela de referência. O parâmetro `--job-name` deve identificar a quantidade de nós e a repetição correspondente.

O script seleciona automaticamente o arquivo de configuração correspondente à quantidade de nós solicitada.

A ativação prévia do ambiente Spack não é necessária, desde que os executáveis estejam disponíveis na *view* do ambiente configurado para o HPL.

Os novos arquivos `.out` e `.err` são armazenados em `data/raw/hpl/reproduction/`, preservando os registros da coleta de referência.

## Processamento dos resultados

Os resultados foram processados por meio de scripts desenvolvidos em Python, responsáveis pela extração e validação das medições, análise estatística e geração dos gráficos.

| Script | Entrada | Saída |
| --- | --- | --- |
| [`extract-hpl.py`](../scripts/extract-hpl.py) | Arquivos `.out` e `.err` | `measurements.csv` |
| [`analyze-hpl.py`](../scripts/analyze-hpl.py) | `measurements.csv` | `statistics.csv` e `outliers.csv` |
| [`plot-hpl.py`](../scripts/plot-hpl.py) | `statistics.csv` | Gráficos PNG |

O processamento utiliza Python 3.6.8, NumPy 1.19.5 e Matplotlib 3.3.4, com o *backend* gráfico `Agg`, conforme descrito em [Ambiente de software](software-environment.md).

### Reprodução do processamento

As versões atuais dos scripts permitem reproduzir o processamento dos registros originais utilizando diretórios de saída independentes.

**Preparar os diretórios de reprodução:**

```bash
cd ~/hpc-performance-monitoring

REVIEW_DIR=$(mktemp -d /tmp/hpl-baseline-review.XXXXXX)

mkdir -p "$REVIEW_DIR/processed"
mkdir -p "$REVIEW_DIR/plots"
```

**Extrair e validar as medições:**

```bash
python3 scripts/extract-hpl.py \
    --entrada data/raw/hpl/baseline \
    --saida "$REVIEW_DIR/processed/measurements.csv" \
    --nos 1 2 3 \
    --repeticoes 5
```

**Realizar a análise estatística:**

```bash
python3 scripts/analyze-hpl.py \
    --entrada "$REVIEW_DIR/processed/measurements.csv" \
    --saida "$REVIEW_DIR/processed" \
    --nos 1 2 3 \
    --repeticoes 5
```

**Gerar os gráficos:**

```bash
python3 scripts/plot-hpl.py \
    --entrada "$REVIEW_DIR/processed/statistics.csv" \
    --saida "$REVIEW_DIR/plots"
```

Os procedimentos reproduzem o processamento dos registros existentes, sem realizar novas execuções do HPL.

## Validação das medições

A validação das medições considerou a consistência dos registros, a configuração experimental, os recursos utilizados, a afinidade dos processos MPI, a aprovação da validação numérica do HPL e a composição do conjunto experimental.

| Critério | Resultado |
| --- | --- |
| Medições esperadas | 15 |
| Medições encontradas | 15 |
| Medições válidas | 15 |
| Medições inválidas | 0 |
| Medições com avisos | 0 |
| Medições com afinidade válida | 15 |
| Conjunto experimental completo | Sim |
| Conjunto experimental válido | Sim |

Todos os experimentos apresentaram o resultado `PASSED`, sem testes reprovados ou ignorados.

As 15 medições foram mantidas para a análise estatística.

Os resultados individuais e os registros das validações estão disponíveis em [`measurements.csv`](../data/processed/hpl/baseline/measurements.csv).

## Resultados experimentais

### Medições individuais

| Nós | Repetição | JobID | Tempo (s) | GFLOPS |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 1 | `1150` | 50,96 | 460,36 |
| 1 | 2 | `1155` | 50,97 | 460,26 |
| 1 | 3 | `1157` | 50,89 | 460,95 |
| 1 | 4 | `1159` | 51,04 | 459,60 |
| 1 | 5 | `1163` | 50,96 | 460,35 |
| 2 | 1 | `1151` | 26,91 | 871,86 |
| 2 | 2 | `1153` | 26,74 | 877,20 |
| 2 | 3 | `1158` | 26,79 | 875,64 |
| 2 | 4 | `1161` | 26,74 | 877,38 |
| 2 | 5 | `1162` | 26,87 | 872,93 |
| 3 | 1 | `1152` | 19,09 | 1228,70 |
| 3 | 2 | `1154` | 19,13 | 1226,50 |
| 3 | 3 | `1156` | 19,27 | 1217,20 |
| 3 | 4 | `1160` | 19,18 | 1223,10 |
| 3 | 5 | `1164` | 19,06 | 1230,90 |

### Resultados consolidados

Os valores de tempo e desempenho computacional correspondem às médias e aos desvios-padrão amostrais das cinco repetições de cada configuração.

| Nós | *Ranks* MPI | Tempo (s) | GFLOPS | *Speed-up* | Eficiência |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 16 | 50,964 ± 0,053 | 460,304 ± 0,480 | 1,000 | 100,00% |
| 2 | 32 | 26,810 ± 0,077 | 875,002 ± 2,503 | 1,901 | 95,05% |
| 3 | 48 | 19,146 ± 0,083 | 1225,280 ± 5,357 | 2,662 | 88,73% |

As estatísticas completas estão disponíveis em [`statistics.csv`](../data/processed/hpl/baseline/statistics.csv).

### Tempo de execução e desempenho computacional

<p align="center">
  <img src="../plots/hpl/baseline/time.png" alt="Tempo médio de execução do HPL" width="48%">
  <img src="../plots/hpl/baseline/gflops.png" alt="Desempenho computacional médio do HPL" width="48%">
</p>

O aumento da quantidade de nós resultou na redução do tempo de execução e no aumento do desempenho computacional.

### *Speed-up* e eficiência paralela

<p align="center">
  <img src="../plots/hpl/baseline/speedup.png" alt="Speed-up do HPL" width="48%">
  <img src="../plots/hpl/baseline/efficiency.png" alt="Eficiência paralela do HPL" width="48%">
</p>

O *speed-up* foi calculado utilizando o tempo médio da configuração de um nó como referência.

Os resultados caracterizam uma escalabilidade sublinear, na qual o aumento dos recursos computacionais proporciona ganhos de desempenho inferiores aos teoricamente ideais.

A redução da eficiência paralela é comum em aplicações distribuídas, estando associada, entre outros fatores, aos custos adicionais de comunicação e sincronização. Apesar dessa redução, a ampliação dos recursos computacionais proporcionou ganhos de desempenho com bom aproveitamento dos recursos adicionais nas configurações avaliadas.

### Variabilidade das medições

A variabilidade dos resultados foi avaliada por meio do desvio-padrão amostral e do coeficiente de variação.

| Nós | Desvio-padrão do tempo (s) | CV do tempo (%) | Desvio-padrão dos GFLOPS | CV dos GFLOPS (%) |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 0,053 | 0,1044 | 0,480 | 0,1042 |
| 2 | 0,077 | 0,2877 | 2,503 | 0,2860 |
| 3 | 0,083 | 0,4317 | 5,357 | 0,4372 |

A variabilidade relativa aumentou com a quantidade de nós. Entretanto, os coeficientes de variação permaneceram inferiores a 0,5%, indicando baixa dispersão dos resultados durante o período de coleta.

### Identificação de valores atípicos

A identificação de possíveis valores atípicos (*outliers*) foi realizada utilizando o método do intervalo interquartil (IQR), conforme os critérios estabelecidos na metodologia experimental.

Foram sinalizadas duas medições da configuração de um nó.

| JobID | Repetição | Tempo (s) | GFLOPS | Métricas sinalizadas |
| ---: | ---: | ---: | ---: | --- |
| `1157` | 3 | 50,89 | 460,95 | Tempo e GFLOPS |
| `1159` | 4 | 51,04 | 459,60 | Tempo e GFLOPS |

Apesar da sinalização pelo método IQR, as medições apresentaram pequenas diferenças em relação às respectivas médias.

Como ambas atenderam aos critérios de validação experimental, foram mantidas nas estatísticas consolidadas.

Os resultados da classificação estão disponíveis em [`outliers.csv`](../data/processed/hpl/baseline/outliers.csv).

## Estabelecimento do *baseline*

A referência de desempenho foi estabelecida a partir das 15 medições válidas, utilizando as médias e as medidas de dispersão das configurações de um, dois e três nós.

Para a comparação com medições posteriores, devem ser preservados:

- Os conjuntos de nós computacionais;
- A quantidade e a afinidade dos processos MPI;
- Os parâmetros experimentais do HPL;
- O ambiente de software;
- A interface de comunicação;
- As condições de alocação dos recursos.

A variação percentual de uma métrica em relação ao *baseline* pode ser calculada por:

```text
Variação (%) = 100 × (Xnovo − Xbaseline) / Xbaseline
```

Em que `Xnovo` corresponde ao valor da métrica obtido em uma nova medição e `Xbaseline` corresponde à média da mesma métrica na configuração de referência.

O aumento do tempo de execução ou a redução dos GFLOPS indica uma diminuição de desempenho em relação à referência, mas não comprova, isoladamente, a ocorrência de uma falha.

Os registros originais, as estatísticas e os gráficos devem ser preservados. Alterações significativas nas condições experimentais podem exigir o estabelecimento de uma nova referência de desempenho.

## Avaliação complementar com InfiniBand nativo

Após o estabelecimento do *baseline*, investigou-se a possibilidade de habilitar a comunicação nativa InfiniBand, com o objetivo de verificar se sua utilização proporcionaria ganhos de desempenho em relação ao TCP sobre IPoIB. Para isso, foi configurado um ambiente de software independente com suporte ao UCX.

Foram realizadas execuções do HPL com dois e três nós, preservando os parâmetros algorítmicos e a quantidade de processos MPI das configurações de referência e utilizando diferentes mecanismos de comunicação.

| JobID | Nós | Comunicação | Tempo (s) | GFLOPS |
| ---: | ---: | --- | ---: | ---: |
| `1205` | 2 | TCP sobre Ethernet | 77,04 | 304,49 |
| `1205` | 2 | TCP sobre IPoIB | 26,98 | 869,39 |
| `1205` | 2 | InfiniBand nativo (UCX) | 28,23 | 830,93 |
| `1207` | 3 | TCP sobre Ethernet | 68,49 | 342,49 |
| `1207` | 3 | TCP sobre IPoIB | 20,04 | 1170,50 |
| `1207` | 3 | InfiniBand nativo (UCX) | 20,21 | 1160,80 |

Todos os experimentos apresentaram aprovação da validação numérica.

A comunicação nativa InfiniBand apresentou desempenho superior à Ethernet, mas não proporcionou ganhos de desempenho em relação ao IPoIB nas configurações avaliadas.

Os experimentos tiveram caráter exploratório, com uma execução por configuração, não permitindo estabelecer conclusões definitivas sobre a superioridade dos mecanismos de comunicação.

Optou-se por preservar o ambiente de software original e as condições experimentais do *baseline*, mantendo a utilização do IPoIB nas medições posteriores. A incorporação do suporte nativo ao InfiniBand permanece como possibilidade de trabalho futuro.

A influência da comunicação nativa InfiniBand sobre a latência e a largura de banda foi investigada posteriormente, conforme descrito na seção [Avaliação complementar com InfiniBand nativo](osu-preliminary.md#avaliação-complementar-com-infiniband-nativo) do documento [OSU Micro-Benchmarks — Configuração e execução preliminar](osu-preliminary.md).

## Considerações finais

Os experimentos permitiram validar a execução distribuída do HPL, avaliar diferentes interfaces de comunicação e selecionar as configurações utilizadas para o estabelecimento de uma referência de desempenho do *cluster* Tuco-Tuco.

A comunicação via TCP sobre IPoIB apresentou desempenho superior à comunicação via Ethernet nas configurações avaliadas. A padronização da grade lógica e do mapeamento dos processos permitiu estabelecer condições experimentais consistentes para a coleta das medições de referência.

Os resultados apresentaram baixa variabilidade durante o período de coleta e demonstraram escalabilidade positiva, embora sublinear, nas configurações de até três nós.

A referência estabelecida caracteriza o desempenho observado nas condições experimentais adotadas, não representando necessariamente o desempenho máximo atingível pelo *cluster*.

A configuração de quatro nós permanece pendente de validação. Além disso, as cinco repetições por configuração não caracterizam a variabilidade de longo prazo, sendo necessária a coleta de medições históricas para avaliar tendências e estabelecer critérios de alerta.

As configurações experimentais e os procedimentos estabelecidos nesta etapa serviram de base para o desenvolvimento posterior da automação das rodadas experimentais, descrita em [HPL — Automação das rodadas experimentais](hpl-automation.md).
