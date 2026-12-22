# HPL — Configuração e execução preliminar

Este documento descreve os procedimentos realizados durante a configuração e a validação funcional inicial do HPL no *cluster* Tuco-Tuco.

As características da infraestrutura computacional estão descritas em [Ambiente computacional — *cluster* Tuco-Tuco](cluster.md). Os procedimentos de instalação e configuração do ambiente de software estão documentados em [Ambiente de software](software-environment.md).

## Objetivos

- Validar o funcionamento do HPL no ambiente computacional.
- Verificar a integração entre o Slurm e o Open MPI.
- Validar a distribuição e a afinidade dos processos MPI.
- Verificar a conclusão do *benchmark* e a aprovação da validação numérica.
- Obter uma medição inicial de desempenho computacional.

## Ambiente experimental

O experimento foi realizado utilizando o ambiente Spack localizado em `benchmarks/spack-env/`.

| Componente | Versão |
| --- | --- |
| HPL | 2.3 |
| Open MPI | 4.1.8 |
| OpenBLAS | 0.3.34 |
| GCC | 12.1.0 |

O HPL foi instalado com o suporte ao OpenMP desabilitado (`~openmp`) e o OpenBLAS sem paralelismo interno (`threads=none`), concentrando o paralelismo da execução nos processos MPI.

As configurações do ambiente estão preservadas nos seguintes arquivos:

- [`spack.yaml`](../benchmarks/spack-env/spack.yaml)
- [`spack.lock`](../benchmarks/spack-env/spack.lock)

## Configuração do HPL

O HPL utiliza o arquivo `HPL.dat` para definir as características do problema computacional e os parâmetros do algoritmo de resolução do sistema linear.

O arquivo utilizado na execução preliminar está disponível em [`HPL.dat`](../benchmarks/hpl/configs/preliminary/HPL.dat).

### Tamanho do problema e grade lógica de processos

| Parâmetro | Valor | Descrição |
| --- | ---: | --- |
| `N` | 8192 | Ordem da matriz de coeficientes |
| `NB` | 128 | Tamanho dos blocos utilizados na distribuição da matriz |
| `P` | 4 | Quantidade de linhas da grade lógica de processos |
| `Q` | 4 | Quantidade de colunas da grade lógica de processos |
| `PMAP` | 0 | Mapeamento dos processos por linhas (*row-major*) |

A configuração utiliza uma matriz de coeficientes de dimensão 8192 × 8192, correspondendo a aproximadamente 512 MiB de armazenamento em precisão dupla, sem considerar as estruturas auxiliares utilizadas pelo HPL.

A grade lógica de processos foi definida de modo que:

$$
P \times Q = 4 \times 4 = 16
$$

Essa configuração corresponde à quantidade de processos MPI utilizados na execução.

### Parâmetros do algoritmo

Os demais parâmetros utilizados na configuração preliminar são apresentados na tabela a seguir.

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

### Validação numérica

O limiar de validação numérica foi definido como `16.0` no arquivo `HPL.dat`.

O HPL verifica a precisão da solução obtida por meio do cálculo do resíduo normalizado. O teste é aprovado quando o resíduo calculado é inferior ao limiar estabelecido.

## Configuração da execução

A execução foi realizada por meio de um script Bash submetido ao Slurm para a alocação dos recursos computacionais, utilizando o `mpirun` para a inicialização dos processos MPI.

O script utilizado na execução preliminar está disponível em [`run-hpl-preliminary.sh`](../scripts/run-hpl-preliminary.sh).

### Alocação de recursos com Slurm

As diretivas utilizadas no script foram:

| Diretiva | Finalidade |
| --- | --- |
| `--job-name=hpl-teste` | Identificar o *job* |
| `--nodes=1` | Solicitar um nó computacional |
| `--ntasks=16` | Solicitar 16 tarefas |
| `--overcommit` | Permitir a solicitação de tarefas considerando a divergência dos recursos registrados no Slurm |
| `--time=00:05:00` | Estabelecer um limite de execução de cinco minutos |
| `--output=hpl-%j.out` | Definir o arquivo de saída padrão |
| `--error=hpl-%j.err` | Definir o arquivo de saída de erros |

A utilização da opção `--overcommit` considerou as particularidades da configuração do Slurm no *cluster*, descritas em [Ambiente computacional — *cluster* Tuco-Tuco](cluster.md).

### Distribuição e afinidade dos processos MPI

O comando utilizado para inicializar os processos MPI foi:

```bash
mpirun -np "$SLURM_NTASKS" \
       --nooversubscribe \
       --map-by core \
       --bind-to core \
       --report-bindings \
       xhpl
```

| Parâmetro | Finalidade |
| --- | --- |
| `-np "$SLURM_NTASKS"` | Definir a quantidade de processos MPI |
| `--nooversubscribe` | Impedir a sobrealocação de processos MPI em relação aos *slots* disponíveis |
| `--map-by core` | Distribuir os processos pelos núcleos |
| `--bind-to core` | Vincular os processos aos núcleos |
| `--report-bindings` | Registrar a afinidade dos processos |

A configuração foi direcionada à utilização de um processo MPI por núcleo físico.

## Procedimentos de execução

Os comandos apresentados a seguir permitem reproduzir a execução preliminar do HPL utilizando os arquivos disponíveis no projeto.

**Acessar o diretório principal do projeto:**

```bash
cd ~/hpc-performance-monitoring

PROJECT_DIR="$PWD"
```

**Carregar o Spack e ativar o ambiente HPL:**

```bash
source ~/spack/share/spack/setup-env.sh

spack env activate -p ./benchmarks/spack-env
```

**Verificar os executáveis disponíveis:**

```bash
command -v xhpl
command -v mpirun
```

**Preparar o diretório dos registros experimentais:**

```bash
mkdir -p data/raw/hpl/preliminary
```

**Submeter o experimento ao Slurm:**

```bash
sbatch \
    --nodelist=n002 \
    --chdir="$PROJECT_DIR/benchmarks/hpl/configs/preliminary" \
    --output="$PROJECT_DIR/data/raw/hpl/preliminary/hpl-%j.out" \
    --error="$PROJECT_DIR/data/raw/hpl/preliminary/hpl-%j.err" \
    "$PROJECT_DIR/scripts/run-hpl-preliminary.sh"
```

A opção `--chdir` define o diretório de trabalho da execução, permitindo que o HPL localize o arquivo `HPL.dat`.

As opções adicionais de submissão permitem selecionar o mesmo nó utilizado no experimento original e armazenar os novos registros nos diretórios correspondentes do projeto.

**Acompanhar a execução:**

```bash
squeue -u "$USER"
```

**Desativar o ambiente após a conclusão da execução:**

```bash
spack env deactivate
```

## Validação e resultados

### Identificação da execução

| Informação | Valor |
| --- | --- |
| JobID | `1085` |
| Nó computacional | `n002` |
| Quantidade de nós | 1 |
| Quantidade de processos MPI | 16 |
| Versão do HPL | 2.3 |

Os parâmetros registrados na saída do *benchmark* correspondem àqueles definidos no arquivo `HPL.dat`.

### Validação da distribuição e afinidade

Os registros de afinidade confirmaram a distribuição dos 16 processos MPI pelos 16 núcleos físicos do nó `n002`.

| *Socket* | Núcleos físicos | *Ranks* MPI | Quantidade de processos |
| --- | --- | --- | ---: |
| 0 | 0–7 | 0–7 | 8 |
| 1 | 8–15 | 8–15 | 8 |

Cada processo MPI foi vinculado a um núcleo físico distinto, com afinidade aos dois processadores lógicos associados ao respectivo núcleo.

O arquivo de saída de erros contém 16 registros de afinidade, correspondentes aos 16 processos MPI. Não foram identificadas mensagens de erro nesse arquivo.

### Resultados experimentais

| Métrica | Resultado |
| --- | ---: |
| Tempo de execução | 1,10 s |
| Desempenho computacional | 332,14 GFLOPS |
| Resíduo normalizado | 2,23350767 × 10⁻³ |
| Limiar de validação numérica | 16,0 |
| Validação numérica | `PASSED` |

O resíduo calculado foi inferior ao limiar estabelecido, resultando na aprovação da validação numérica.

O resumo apresentado pelo HPL confirmou a conclusão de um teste, com aprovação da verificação do resíduo, sem testes reprovados ou ignorados devido a parâmetros inválidos.

### Registros da execução

Os arquivos originais do experimento estão preservados no projeto:

| Arquivo | Conteúdo |
| --- | --- |
| [`hpl-1085.out`](../data/raw/hpl/preliminary/hpl-1085.out) | Identificação da execução, parâmetros experimentais, métricas de desempenho e validação numérica |
| [`hpl-1085.err`](../data/raw/hpl/preliminary/hpl-1085.err) | Registros de distribuição e afinidade dos processos MPI |

## Considerações finais

A execução preliminar confirmou o funcionamento do HPL no ambiente computacional, a integração entre o Slurm e o Open MPI, a distribuição dos processos MPI pelos núcleos físicos e a aprovação da validação numérica.

O experimento teve caráter de validação funcional. Como foi realizada uma única medição válida, não foram avaliadas a variabilidade do desempenho ou a escalabilidade da execução.

Os procedimentos consolidados e os experimentos realizados posteriormente para o estabelecimento da referência de desempenho estão descritos em [HPL — Estabelecimento da referência de desempenho](hpl-baseline.md).
