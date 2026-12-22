# OSU Micro-Benchmarks — Configuração e execução preliminar

Este documento descreve os procedimentos realizados durante a configuração e a validação funcional inicial dos testes de latência e largura de banda do OSU Micro-Benchmarks no *cluster* Tuco-Tuco.

As características da infraestrutura computacional estão descritas em [Ambiente computacional — *cluster* Tuco-Tuco](cluster.md). Os procedimentos de instalação e configuração do ambiente de software estão documentados em [Ambiente de software](software-environment.md).

## Objetivos

- Validar o funcionamento dos *benchmarks* de latência e largura de banda no ambiente computacional.
- Verificar a integração entre o Slurm e o Open MPI.
- Validar a distribuição e a afinidade dos processos MPI em dois nós computacionais.
- Verificar a conclusão dos testes de comunicação ponto a ponto.
- Obter medições iniciais de latência e largura de banda da comunicação entre os nós.

## Ambiente experimental

O experimento foi realizado utilizando o ambiente Spack localizado em `benchmarks/spack-env-osu/`.

| Componente | Versão |
| --- | --- |
| OSU Micro-Benchmarks | 7.5.3 |
| Open MPI | 4.1.8 |
| GCC | 12.1.0 |

O OSU Micro-Benchmarks foi instalado utilizando o alvo de compilação `x86_64_v3`, sem suporte à CUDA (`~cuda`), ao ROCm (`~rocm`), à geração integrada de gráficos (`~graphing`) e aos contadores de desempenho PAPI (`~papi`).

As configurações do ambiente estão preservadas nos seguintes arquivos:

- [`spack.yaml`](../benchmarks/spack-env-osu/spack.yaml)
- [`spack.lock`](../benchmarks/spack-env-osu/spack.lock)

## Configuração dos *benchmarks*

Foram utilizados dois *benchmarks* de comunicação ponto a ponto do OSU Micro-Benchmarks: `osu_latency` e `osu_bw`. Ambos utilizam dois processos MPI, distribuídos em nós distintos para avaliar a comunicação entre os nós computacionais.

Os parâmetros experimentais são fornecidos diretamente aos executáveis no script de execução.

### Teste de latência

O `osu_latency` realiza trocas de mensagens entre dois processos MPI pelo método *ping-pong*, no qual um processo envia uma mensagem e aguarda a resposta do outro processo.

A latência média é estimada a partir do tempo de ida e volta das mensagens, dividido por dois e pela quantidade de iterações de medição:

$$
L = \frac{T}{2I}
$$

Em que $T$ corresponde ao tempo total medido, expresso em microssegundos (µs), e $I$ à quantidade de iterações de medição. O resultado representa a latência média de comunicação em um único sentido para cada tamanho de mensagem.

### Teste de largura de banda

O `osu_bw` mede a largura de banda unidirecional da comunicação MPI. O processo emissor transmite uma janela de mensagens antes de aguardar a confirmação do processo receptor.

A largura de banda é calculada pela razão entre a quantidade de dados transmitidos e o tempo de comunicação medido, sendo apresentada em megabytes por segundo (MB/s) para cada tamanho de mensagem.

### Parâmetros experimentais

Os parâmetros utilizados nos dois testes são apresentados na tabela a seguir.

| Parâmetro | `osu_latency` | `osu_bw` |
| --- | ---: | ---: |
| Tamanho mínimo da mensagem | 1 B | 1 B |
| Tamanho máximo da mensagem | 4 MiB | 4 MiB |
| Fator de multiplicação | 2 | 2 |
| Iterações para mensagens de até 8 KiB | 1000 | 100 |
| Iterações para mensagens superiores a 8 KiB | 100 | 20 |
| Iterações de aquecimento | 20 | 20 |
| Janela de comunicação | — | 64 |
| Tipo de dado MPI | `MPI_CHAR` | `MPI_CHAR` |

A opção `-m` permite definir os tamanhos das mensagens em uma progressão geométrica, especificando o tamanho mínimo, o tamanho máximo e o fator de multiplicação, respectivamente. Para os parâmetros adotados, foi utilizada a opção `-m 1:4194304:2` em ambos os testes. Dessa forma, o tamanho das mensagens é duplicado a cada etapa, abrangendo 23 tamanhos distintos, de 1 byte a 4 MiB.

A opção `-i` permite definir a quantidade de iterações de medição em função do tamanho das mensagens, especificando, respectivamente, o tamanho limite, a quantidade de iterações para mensagens de até esse limite e a quantidade de iterações para mensagens superiores a ele. Foram utilizadas as opções `-i 8192:1000:100` no teste de latência e `-i 8192:100:20` no teste de largura de banda. A redução da quantidade de iterações para mensagens superiores a 8 KiB busca limitar o volume de dados transferidos e o tempo de execução dos testes.

A opção `-x` define a quantidade de iterações de aquecimento (*warm-up*) realizadas antes da medição de cada tamanho de mensagem. Foi utilizada a opção `-x 20` em ambos os testes, buscando reduzir a influência dos custos iniciais da comunicação sobre os resultados.

A opção `-W`, utilizada no teste de largura de banda, define a quantidade de mensagens que compõem uma janela de comunicação. Foi utilizada a opção `-W 64`, de modo que, a cada iteração, o emissor transmite 64 mensagens antes de aguardar a confirmação do receptor. Esse valor corresponde à configuração padrão da versão utilizada do *benchmark*.

O tipo de dado `MPI_CHAR` corresponde à configuração padrão dos dois testes. Como cada elemento ocupa um byte, a quantidade de elementos transmitidos corresponde diretamente ao tamanho da mensagem em bytes.

## Configuração da execução

A execução foi realizada por meio de um script Bash submetido ao Slurm para a alocação dos recursos computacionais, utilizando o `mpirun` para a inicialização dos processos MPI.

O script utilizado na execução preliminar está disponível em [`run-osu-preliminary.sh`](../scripts/run-osu-preliminary.sh).

### Alocação de recursos com Slurm

As diretivas utilizadas no script foram:

| Diretiva | Finalidade |
| --- | --- |
| `--job-name=osu-preliminary` | Identificar o *job* |
| `--nodes=2` | Solicitar dois nós computacionais |
| `--ntasks=2` | Solicitar duas tarefas |
| `--ntasks-per-node=1` | Solicitar uma tarefa por nó |
| `--exclusive` | Reservar os nós exclusivamente para o *job* |
| `--time=00:10:00` | Estabelecer um limite de execução de dez minutos |
| `--output=osu-%j.out` | Definir o arquivo de saída padrão |
| `--error=osu-%j.err` | Definir o arquivo de saída de erros |

A alocação exclusiva dos nós foi utilizada para reduzir a interferência de outros *jobs* executados nos mesmos nós computacionais.

### Distribuição e afinidade dos processos MPI

Os comandos utilizados para inicializar os processos MPI foram:

```bash
mpirun -np "$SLURM_NTASKS" \
       --nooversubscribe \
       --map-by ppr:1:node \
       --bind-to core \
       --report-bindings \
       --mca pml ob1 \
       --mca btl self,tcp \
       "$OSU_BIN/osu_latency" \
       -m 1:4194304:2 \
       -i 8192:1000:100 \
       -x 20

mpirun -np "$SLURM_NTASKS" \
       --nooversubscribe \
       --map-by ppr:1:node \
       --bind-to core \
       --report-bindings \
       --mca pml ob1 \
       --mca btl self,tcp \
       "$OSU_BIN/osu_bw" \
       -m 1:4194304:2 \
       -i 8192:100:20 \
       -x 20 \
       -W 64
```

| Parâmetro | Finalidade |
| --- | --- |
| `-np "$SLURM_NTASKS"` | Definir a quantidade de processos MPI |
| `--nooversubscribe` | Impedir a sobrealocação de processos MPI em relação aos *slots* disponíveis |
| `--map-by ppr:1:node` | Distribuir um processo MPI por nó computacional |
| `--bind-to core` | Vincular os processos aos núcleos físicos |
| `--report-bindings` | Registrar a afinidade dos processos |
| `--mca pml ob1` | Selecionar o componente PML `ob1` para a comunicação MPI ponto a ponto |
| `--mca btl self,tcp` | Selecionar os componentes de transporte `self` e `tcp` |

A configuração foi direcionada à utilização de um processo MPI vinculado a um núcleo físico em cada nó computacional.

A variável `OSU_BIN` identifica o diretório dos executáveis dos testes de comunicação ponto a ponto na *view* do ambiente Spack. O script utiliza `SLURM_SUBMIT_DIR` para localizar o ambiente a partir do diretório de submissão do *job*.

### Configuração da comunicação entre os nós

A comunicação MPI entre os nós foi configurada para utilizar TCP sobre IPoIB (*IP over InfiniBand*), conforme as características do ambiente de comunicação do *cluster*.

```bash
export OMPI_MCA_btl_tcp_if_include=ib0

unset OMPI_MCA_btl_tcp_if_exclude
unset OMPI_MCA_oob_tcp_if_include
unset OMPI_MCA_oob_tcp_if_exclude
```

| Configuração | Finalidade |
| --- | --- |
| `OMPI_MCA_btl_tcp_if_include=ib0` | Restringir o transporte TCP dos dados MPI à interface `ib0` |
| `unset OMPI_MCA_btl_tcp_if_exclude` | Remover possíveis restrições de exclusão conflitantes no transporte TCP |
| `unset OMPI_MCA_oob_tcp_if_include` | Remover possíveis restrições herdadas de inclusão de interfaces na comunicação de controle |
| `unset OMPI_MCA_oob_tcp_if_exclude` | Remover possíveis restrições herdadas de exclusão de interfaces na comunicação de controle |

Essa configuração não utiliza diretamente os mecanismos nativos de comunicação InfiniBand, como RDMA. A utilização da comunicação nativa InfiniBand foi investigada posteriormente, conforme descrito na seção [Avaliação complementar com InfiniBand nativo](#avaliação-complementar-com-infiniband-nativo).

## Procedimentos de execução

Os comandos apresentados a seguir permitem reproduzir a execução preliminar do OSU Micro-Benchmarks utilizando os arquivos disponíveis no projeto.

**Acessar o diretório principal do projeto:**

```bash
cd ~/hpc-performance-monitoring

PROJECT_DIR="$PWD"
```

**Carregar o Spack e ativar o ambiente OSU:**

```bash
source ~/spack/share/spack/setup-env.sh

spack env activate -p ./benchmarks/spack-env-osu
```

**Verificar os executáveis disponíveis:**

```bash
OSU_BIN="$PROJECT_DIR/benchmarks/spack-env-osu/.spack-env/view/libexec/osu-micro-benchmarks/mpi/pt2pt"

command -v mpirun
ls -l "$OSU_BIN/osu_latency" "$OSU_BIN/osu_bw"
```

**Verificar a disponibilidade dos nós computacionais:**

```bash
sinfo -N -l
```

**Preparar o diretório dos registros experimentais:**

```bash
mkdir -p data/raw/osu/preliminary
```

**Submeter o experimento ao Slurm:**

```bash
sbatch \
    --nodelist=n002,n003 \
    --output="$PROJECT_DIR/data/raw/osu/preliminary/osu-%j.out" \
    --error="$PROJECT_DIR/data/raw/osu/preliminary/osu-%j.err" \
    "$PROJECT_DIR/scripts/run-osu-preliminary.sh"
```

As opções adicionais de submissão permitem selecionar os mesmos nós utilizados no experimento original e armazenar os novos registros nos diretórios correspondentes do projeto.

**Acompanhar a execução:**

```bash
squeue -u "$USER"
```

**Verificar o estado final da execução:**

```bash
scontrol show job JOBID
```

O identificador `JOBID` deve ser substituído pelo número retornado pelo `sbatch`. Como o armazenamento do histórico de execuções do Slurm está desabilitado no *cluster*, a consulta deve ser realizada enquanto o registro do *job* ainda estiver disponível no controlador.

**Desativar o ambiente após a conclusão da execução:**

```bash
spack env deactivate
```

## Validação e resultados

### Identificação da execução

| Informação | Valor |
| --- | --- |
| JobID | `1226` |
| Nós computacionais | `n002` e `n003` |
| Quantidade de nós | 2 |
| Quantidade de processos MPI por teste | 2 |
| Versão do OSU Micro-Benchmarks | 7.5.3 |
| Interface TCP configurada | `ib0` |
| Estado do *job* | `COMPLETED` |
| Código de saída | `0:0` |
| Tempo total do *job* | 10 s |

O estado final e o código de saída foram confirmados por meio do comando `scontrol show job 1226`. O tempo informado pelo Slurm corresponde à duração total do *job*, incluindo os dois testes e a inicialização dos processos MPI.

### Validação da distribuição e afinidade

Os registros de afinidade confirmaram a distribuição de um processo MPI por nó computacional, mantendo a mesma configuração nos dois testes.

| Nó computacional | *Rank* MPI | *Socket* | Núcleo físico | Processadores lógicos |
| --- | ---: | ---: | ---: | --- |
| `n002` | 0 | 0 | 0 | 0–1 |
| `n003` | 1 | 0 | 0 | 0–1 |

Cada processo MPI foi vinculado a um núcleo físico do respectivo nó, com afinidade aos dois processadores lógicos associados ao núcleo.

O arquivo de saída de erros contém quatro registros de afinidade, correspondentes aos dois processos MPI de cada teste. Não foram identificadas mensagens de erro nesse arquivo.

### Resultados experimentais

Os dois testes produziram as 23 medições esperadas para os tamanhos de mensagem definidos, totalizando 46 valores experimentais positivos e finitos.

A tabela a seguir apresenta uma seleção dos resultados obtidos para tamanhos representativos de mensagem. A análise considera o conjunto completo de medições, disponível no arquivo de saída padrão da execução.

| Tamanho da mensagem | Latência média (µs) | Largura de banda (MB/s) |
| --- | ---: | ---: |
| 1 B | 11,32 | 0,22 |
| 64 B | 10,30 | 17,43 |
| 1 KiB | 12,72 | 273,40 |
| 4 KiB | 16,77 | 893,23 |
| 8 KiB | 20,09 | 1499,54 |
| 16 KiB | 27,15 | 2130,14 |
| 64 KiB | 85,85 | 2242,40 |
| 256 KiB | 132,02 | 2367,65 |
| 1 MiB | 413,55 | 2856,22 |
| 4 MiB | 1583,96 | 2676,82 |

**Latência:** para mensagens de 1 a 128 bytes, a latência permaneceu relativamente estável, variando entre 10,30 e 11,32 µs. Com o aumento do tamanho das mensagens, observou-se um crescimento da latência, atingindo 1583,96 µs para mensagens de 4 MiB.

**Largura de banda:** observou-se um crescimento da largura de banda com o aumento do tamanho das mensagens, seguido por uma tendência de estabilização com oscilações. O maior valor registrado foi de 2856,22 MB/s para mensagens de 1 MiB, equivalente a aproximadamente 22,85 Gbit/s.

A mensagem `Execucao concluida.` registrada ao final do arquivo de saída padrão, juntamente com o estado `COMPLETED` e o código de saída `0:0`, confirmou a conclusão dos dois testes.

A validação realizada teve caráter funcional. A opção de validação do conteúdo dos dados transmitidos (`-c`) não foi habilitada.

### Registros da execução

Os arquivos originais do experimento estão preservados no projeto:

| Arquivo | Conteúdo |
| --- | --- |
| [`osu-1226.out`](../data/raw/osu/preliminary/osu-1226.out) | Identificação da execução, medições de latência e largura de banda e mensagem de conclusão |
| [`osu-1226.err`](../data/raw/osu/preliminary/osu-1226.err) | Registros de distribuição e afinidade dos processos MPI |

## Avaliação complementar com InfiniBand nativo

Após a execução preliminar, investigou-se a influência da comunicação nativa InfiniBand sobre a latência e a largura de banda, utilizando o mesmo ambiente de software independente com suporte ao UCX empregado nos experimentos descritos na seção [Avaliação complementar com InfiniBand nativo](hpl-baseline.md#avaliação-complementar-com-infiniband-nativo) do documento [HPL — Estabelecimento da referência de desempenho](hpl-baseline.md).

Os testes foram realizados nos nós `n002` e `n003`, em uma única alocação exclusiva (JobID `1227`), preservando os parâmetros experimentais e a distribuição e afinidade dos processos MPI da execução preliminar. A tabela apresenta os resultados para tamanhos representativos de mensagem, comparando a comunicação por TCP sobre IPoIB e a comunicação nativa InfiniBand por meio do UCX.

| Tamanho da mensagem | Latência IPoIB (µs) | Latência UCX (µs) | Largura de banda IPoIB (MB/s) | Largura de banda UCX (MB/s) |
| --- | ---: | ---: | ---: | ---: |
| 1 B | 7,81 | 1,61 | 0,25 | 2,42 |
| 64 B | 7,66 | 1,32 | 18,99 | 150,35 |
| 1 KiB | 8,89 | 2,82 | 278,49 | 2040,78 |
| 8 KiB | 17,72 | 4,66 | 1572,92 | 5702,50 |
| 64 KiB | 81,44 | 15,23 | 2168,08 | 5932,55 |
| 1 MiB | 396,86 | 168,57 | 2589,96 | 6397,84 |
| 4 MiB | 1724,12 | 660,91 | 2674,68 | 6394,84 |

Todos os testes foram concluídos sem erros, com as medições esperadas e a confirmação da afinidade dos processos MPI.

A comunicação nativa InfiniBand apresentou menor latência e maior largura de banda em todos os tamanhos de mensagem avaliados em relação ao TCP sobre IPoIB. Entretanto, esses ganhos não se refletiram no desempenho computacional das configurações do HPL avaliadas anteriormente.

Os experimentos tiveram caráter exploratório, com uma execução por configuração, não permitindo estabelecer conclusões definitivas sobre o desempenho dos mecanismos de comunicação em outras condições. Optou-se por preservar o ambiente de software original, mantendo a incorporação do suporte nativo ao InfiniBand como possibilidade de trabalho futuro.

## Considerações finais

A execução preliminar confirmou o funcionamento dos testes de latência e largura de banda do OSU Micro-Benchmarks no ambiente computacional, a integração entre o Slurm e o Open MPI e a distribuição e afinidade dos processos MPI em dois nós computacionais.

O experimento permitiu obter medições iniciais do desempenho da comunicação MPI configurada para utilizar TCP sobre IPoIB.

A avaliação complementar demonstrou que, nas condições avaliadas, a comunicação nativa InfiniBand apresentou menor latência e maior largura de banda em comparação ao TCP sobre IPoIB. Esses ganhos não implicaram melhoria do desempenho computacional nas configurações do HPL avaliadas anteriormente.

Os experimentos tiveram caráter de validação funcional e avaliação exploratória. Como foi realizada uma única execução independente por configuração, não foi avaliada a variabilidade do desempenho entre execuções. Os resultados não constituem uma referência de desempenho para monitoramento histórico.
