# Metodologia experimental

Este documento descreve a metodologia adotada no projeto `hpc-performance-monitoring` para o planejamento, a execução, a validação e a análise dos experimentos de desempenho computacional e de comunicação MPI.

As características da infraestrutura computacional estão descritas em [Ambiente computacional — *cluster* Tuco-Tuco](cluster.md). As ferramentas, as bibliotecas e os ambientes utilizados estão documentados em [Ambiente de software](software-environment.md).

Os procedimentos específicos de configuração e execução dos *benchmarks*, bem como os resultados obtidos, são apresentados nas respectivas documentações experimentais.

## Objetivos dos experimentos

Os experimentos foram realizados com o objetivo de caracterizar o desempenho do *cluster* e estabelecer condições experimentais que permitam comparar medições ao longo do desenvolvimento do projeto.

Os principais objetivos foram:

- Avaliar o desempenho computacional utilizando diferentes quantidades de nós.
- Investigar a escalabilidade das execuções distribuídas.
- Caracterizar a latência e a largura de banda da comunicação MPI entre os nós.
- Identificar a variabilidade das medições de desempenho.
- Estabelecer uma referência para futuras avaliações de desempenho.

## Seleção dos *benchmarks*

Foram selecionados dois *benchmarks* com finalidades complementares: HPL (High Performance Linpack) e OSU Micro-Benchmarks.

### HPL

O HPL avalia o desempenho computacional por meio da resolução de um sistema denso de equações lineares em precisão dupla, distribuindo o problema entre processos MPI.

O *benchmark* foi utilizado para avaliar o tempo de execução, o desempenho em operações de ponto flutuante e a escalabilidade obtida com o aumento da quantidade de nós computacionais.

Os procedimentos consolidados de configuração e execução do HPL estão descritos em [HPL — Estabelecimento da referência de desempenho](hpl-baseline.md).

### OSU Micro-Benchmarks

O OSU Micro-Benchmarks reúne testes destinados à avaliação do desempenho da comunicação MPI. Foram utilizados os executáveis `osu_latency` e `osu_bw`, responsáveis pela medição da latência e da largura de banda da comunicação ponto a ponto, respectivamente.

Diferentemente do HPL, que combina operações computacionais e comunicação entre processos, esses testes permitem avaliar características específicas da comunicação MPI em função do tamanho das mensagens.

Os procedimentos experimentais do OSU ainda não foram consolidados. Os testes realizados, os procedimentos de execução e os resultados preliminares estão descritos em [OSU Micro-Benchmarks — Configuração e execução preliminar](osu-preliminary.md).

## Configuração dos recursos computacionais

### Seleção dos nós

As execuções foram realizadas nos nós de cálculo do *cluster*, mediante alocação de recursos pelo Slurm.

Para os experimentos de referência do HPL, foram selecionadas combinações fixas de nós, mantendo o nó `n002` em todas as configurações e acrescentando os nós `n003` e `n004` conforme a quantidade de recursos solicitada.

| Quantidade de nós | Nós selecionados | Processos MPI no HPL | Situação |
| ---: | --- | ---: | --- |
| 1 | `n002` | 16 | Validada |
| 2 | `n002`, `n003` | 32 | Validada |
| 3 | `n002`, `n003`, `n004` | 48 | Validada |
| 4 | `n001`, `n002`, `n003`, `n004` | 64 | Não validada |

A configuração de quatro nós foi preparada, mas não pôde ser validada devido à indisponibilidade do nó `n001` durante os experimentos.

Nos testes preliminares de comunicação entre nós com o OSU, foram utilizados dois processos MPI, distribuídos em dois nós computacionais.

### Alocação de recursos com Slurm

Nos experimentos do HPL e do OSU, o Slurm foi utilizado para solicitar e alocar os recursos computacionais, enquanto o `mpirun` foi utilizado para inicializar os processos MPI dentro das alocações.

Nos experimentos de referência do HPL e na execução preliminar do OSU, os nós foram alocados de maneira exclusiva, reduzindo a interferência de outros *jobs* gerenciados pelo escalonador. As execuções do HPL foram realizadas sequencialmente.

A opção `--overcommit` foi utilizada nas submissões do HPL devido à divergência entre os recursos registrados no Slurm e os recursos físicos disponíveis nos nós. As particularidades dessa configuração estão descritas em [Ambiente computacional — *cluster* Tuco-Tuco](cluster.md).

### Distribuição e afinidade dos processos MPI

Nos experimentos de referência do HPL, foram utilizados 16 processos MPI por nó, com um processo por núcleo físico e uma *thread* por processo nas bibliotecas numéricas.

Os principais parâmetros utilizados foram:

| Parâmetro | Finalidade |
| --- | --- |
| `--map-by ppr:16:node` | Distribuir 16 processos MPI por nó |
| `--bind-to core` | Vincular os processos MPI aos núcleos |
| `--nooversubscribe` | Impedir a sobrealocação de processos MPI |
| `--report-bindings` | Registrar a afinidade dos processos |
| `OMP_NUM_THREADS=1` | Limitar a quantidade de *threads* OpenMP |
| `OPENBLAS_NUM_THREADS=1` | Limitar a quantidade de *threads* do OpenBLAS |

Essa configuração manteve constante a quantidade de processos por nó, permitindo avaliar o efeito da ampliação dos recursos computacionais sem alterar a estratégia de paralelização local.

Nos testes de comunicação entre nós com o OSU, foi utilizado um processo MPI por nó, de acordo com a finalidade dos testes ponto a ponto.

### Rede de comunicação

A comunicação MPI entre os nós nos experimentos de referência do HPL e nos experimentos preliminares do OSU utilizou TCP sobre IPoIB, por meio da interface `ib0`.

A configuração de comunicação foi preservada nas medições de referência. Alterações no mecanismo de transporte devem ser consideradas na interpretação dos resultados, uma vez que podem modificar os custos de comunicação entre os processos.

As características das redes e os mecanismos de comunicação disponíveis estão descritos em [Ambiente computacional — *cluster* Tuco-Tuco](cluster.md) e [Ambiente de software](software-environment.md).

## Planejamento experimental

### Controle das condições experimentais

Antes do estabelecimento das configurações de referência do HPL, foram realizadas verificações funcionais, testes de execução distribuída e avaliações preliminares de diferentes configurações do *benchmark*.

Após a seleção das configurações de referência, foram preservadas as seguintes condições experimentais:

- Versões e configurações dos ambientes de software.
- Combinações de nós utilizadas em cada configuração.
- Quantidade de processos MPI por nó e estratégia de afinidade.
- Quantidade de *threads* por processo.
- Mecanismo de comunicação MPI entre os nós.
- Parâmetros do *benchmark* definidos para cada quantidade de nós.

Os testes destinados à investigação de novas configurações foram distinguidos das execuções utilizadas na construção do *baseline*, evitando combinar medições obtidas sob condições experimentais diferentes.

### Escalabilidade forte

Para avaliar a escalabilidade do HPL, foi adotada a metodologia de escalabilidade forte (*strong scaling*), na qual o tamanho total do problema permanece constante enquanto a quantidade de recursos computacionais aumenta.

O tamanho do problema (`N`) e o tamanho dos blocos (`NB`) foram mantidos constantes. A quantidade de processos MPI foi ampliada proporcionalmente à quantidade de nós, com ajuste da grade lógica de processos (`P × Q`) para cada configuração.

Essa metodologia permite avaliar a redução do tempo de execução e o ganho de desempenho obtido com a ampliação dos recursos. O aumento da quantidade de processos não implica necessariamente um ganho proporcional de desempenho, devido aos custos de comunicação, sincronização e distribuição do trabalho.

As configurações selecionadas e os resultados da avaliação de escalabilidade estão descritos em [HPL — Estabelecimento da referência de desempenho](hpl-baseline.md).

### Repetições e ordem de execução

Neste projeto, denomina-se rodada experimental o conjunto planejado de execuções do HPL, definido pelas configurações a serem avaliadas e pela quantidade de repetições de cada configuração. Cada execução individual produz uma medição de desempenho.

Na construção do *baseline*, foram realizadas cinco repetições para cada quantidade de nós disponível, totalizando 15 execuções. A ordem das configurações foi alternada entre os ciclos de repetição para reduzir a influência de uma ordem fixa sobre os resultados.

A automação desenvolvida posteriormente permite solicitar novas rodadas com diferentes quantidades de nós e repetições. Nessa rotina, as execuções são realizadas sequencialmente, seguindo a ordem definida pelo script de automação.

Os experimentos do OSU tiveram caráter preliminar. Ainda não foi estabelecido um procedimento de repetições independentes e consolidação estatística dos resultados, como o desenvolvido para o HPL.

## Métricas de desempenho

### Tempo de execução e desempenho computacional

O HPL fornece o tempo de execução da resolução do sistema linear, em segundos, e o desempenho computacional em GFLOPS (bilhões de operações de ponto flutuante por segundo).

Para a análise, foram utilizados os valores informados pelo próprio *benchmark*. O tempo medido pelo HPL não corresponde necessariamente ao tempo total do *job*, que também pode incluir preparação, inicialização dos processos e finalização da execução.

Mantido o tamanho do problema, menores tempos de execução e maiores valores de GFLOPS indicam maior desempenho nas condições avaliadas.

### *Speed-up* e eficiência paralela

O *speed-up* representa o ganho de velocidade obtido com o aumento da quantidade de recursos computacionais. Foi calculado utilizando os tempos médios das medições válidas de cada configuração:

$$
S(p) = \frac{\overline{T}_1}{\overline{T}_p}
$$

Em que $p$ representa a quantidade de nós, $\overline{T}_1$ o tempo médio de execução com um nó e $\overline{T}_p$ o tempo médio com $p$ nós.

A eficiência paralela foi calculada em relação ao ganho ideal proporcional à quantidade de nós:

$$
E(p) = \frac{S(p)}{p} \times 100
$$

A configuração de referência utiliza um nó com 16 processos MPI, e não uma execução sequencial com um único processo. Portanto, as métricas expressam o ganho relativo à ampliação da quantidade de nós, mantendo a quantidade de processos por nó constante.

Na análise automatizada, é utilizada a referência de um nó da própria rodada. Na ausência de medições válidas dessa configuração, o *speed-up* e a eficiência não são calculados.

### Latência e largura de banda

Os testes do OSU fornecem as seguintes métricas para diferentes tamanhos de mensagens:

| Métrica | Unidade | Interpretação |
| --- | --- | --- |
| Latência | µs | Tempo estimado de transferência de uma mensagem em um sentido |
| Largura de banda | MB/s | Taxa de transferência de dados observada na comunicação ponto a ponto |

O `osu_latency` utiliza trocas de mensagens de ida e volta para estimar a latência em um sentido. O `osu_bw` utiliza múltiplas mensagens para avaliar a taxa de transferência de dados.

As métricas devem ser interpretadas considerando o tamanho das mensagens e as condições de comunicação. A largura de banda observada não corresponde necessariamente à velocidade nominal do enlace físico.

## Validação das medições

### Validação da execução

As verificações funcionais realizadas antes dos experimentos de referência permitiram avaliar a execução dos *benchmarks* e a distribuição dos processos MPI nos recursos alocados.

Os registros das execuções do HPL incluem informações sobre os recursos utilizados, a configuração experimental, o ambiente de software e o resultado da validação numérica realizada pelo próprio *benchmark*.

A validação numérica verifica a precisão da solução do sistema linear por meio do resíduo normalizado, comparando-o com o limiar definido na configuração do HPL. O resultado `PASSED` indica que o teste numérico foi aprovado.

### Critérios de validade dos resultados

No processamento das medições do HPL, foram consideradas a identificação da execução, a conformidade com a configuração esperada, a conclusão do *benchmark*, a aprovação da validação numérica e a presença de métricas de desempenho válidas.

A validade de cada medição é distinguida da completude do conjunto experimental. Uma rodada pode apresentar medições válidas mesmo quando algumas execuções não foram concluídas ou não puderam ser realizadas.

As medições inválidas não são utilizadas no cálculo das estatísticas. Quando existem medições válidas, é possível produzir uma análise parcial, identificando as configurações e repetições efetivamente disponíveis.

Os critérios implementados nos scripts estão descritos em [HPL — Automação das rodadas experimentais](hpl-automation.md).

## Tratamento e análise dos resultados

### Estatísticas descritivas

As medições válidas do HPL são agrupadas de acordo com a quantidade de nós. As estatísticas são calculadas separadamente para o tempo de execução e o desempenho em GFLOPS.

| Estatística | Finalidade |
| --- | --- |
| Média | Representar o desempenho médio observado |
| Mediana | Representar o valor central das medições |
| Mínimo e máximo | Identificar os extremos observados |
| Desvio-padrão amostral | Quantificar a dispersão das medições |
| Coeficiente de variação (CV) | Expressar a dispersão relativa à média |

O coeficiente de variação é expresso em percentual, pela razão entre o desvio-padrão amostral e a média, multiplicada por 100. O desvio-padrão amostral e o coeficiente de variação requerem pelo menos duas medições válidas para sua avaliação nas condições do projeto.

A quantidade de medições válidas deve ser considerada na interpretação das estatísticas, especialmente em rodadas incompletas.

### Identificação de valores atípicos

Foi adotado o método do intervalo interquartil (IQR), definido pela diferença entre o terceiro e o primeiro quartil:

$$
IQR = Q_3 - Q_1
$$

Os quartis são calculados utilizando o método inclusivo, com interpolação linear.

Os limites utilizados para sinalizar possíveis valores atípicos são:

$$
L_i = Q_1 - 1{,}5 \times IQR
$$

$$
L_s = Q_3 + 1{,}5 \times IQR
$$

O método é aplicado separadamente às métricas de tempo e GFLOPS de cada configuração, quando existem pelo menos cinco medições válidas. Essa quantidade mínima foi adotada como critério do projeto, não como garantia de representatividade estatística.

A sinalização de um possível valor atípico não implica sua exclusão automática. A medição permanece no conjunto utilizado para análise quando atende aos critérios de validade experimental. A ocorrência deve ser investigada considerando os registros da execução e a magnitude da variação observada.

### Visualização dos resultados

Foram definidos quatro gráficos para a avaliação de desempenho e escalabilidade do HPL:

- Tempo médio de execução em função da quantidade de nós.
- Desempenho computacional médio em função da quantidade de nós.
- *Speed-up* em função da quantidade de nós.
- Eficiência paralela em função da quantidade de nós.

Os gráficos de *speed-up* e eficiência são gerados somente quando existe uma referência válida de um nó na rodada analisada.

Os dados brutos, as medições extraídas, as estatísticas e os gráficos são mantidos separadamente, permitindo consultar os resultados e reproduzir as etapas de processamento. Os procedimentos implementados estão descritos em [HPL — Automação das rodadas experimentais](hpl-automation.md).

## Estabelecimento do *baseline*

O *baseline* corresponde ao conjunto de medições e estatísticas de referência obtidas sob condições experimentais definidas e registradas.

Foi estabelecido um *baseline* inicial para o HPL, utilizando as configurações validadas de um, dois e três nós. Os resultados constituem uma referência para a comparação com novas rodadas realizadas sob condições equivalentes, e não uma estimativa do desempenho máximo teórico do *cluster*.

A comparação com o *baseline* deve considerar as configurações de hardware e software, os parâmetros experimentais e a variabilidade das medições de referência. Alterações relevantes nessas condições podem exigir o estabelecimento de uma nova referência.

Os resultados e as condições específicas da referência estão descritos em [HPL — Estabelecimento da referência de desempenho](hpl-baseline.md).

Os experimentos preliminares do OSU não constituem, nesta etapa, um *baseline* consolidado de comunicação MPI.

## Reprodutibilidade e limitações

A preservação das configurações dos *benchmarks*, dos ambientes de software, dos scripts e dos registros das execuções permite consultar as condições experimentais e realizar novas medições comparáveis.

A reprodução dos experimentos depende da disponibilidade dos nós, da manutenção das características da infraestrutura e da compatibilidade dos ambientes de software. A alocação exclusiva reduz a interferência de outros *jobs*, mas não elimina todas as fontes de variabilidade do sistema.

A indisponibilidade do nó `n001` limitou a avaliação de escalabilidade do HPL a três nós. As avaliações complementares de comunicação nativa InfiniBand tiveram caráter preliminar e foram realizadas em um ambiente independente, sem substituir as condições utilizadas no *baseline*.

O projeto dispõe de automação para a realização de rodadas do HPL sob demanda. O agendamento periódico das execuções e a consolidação de uma série histórica de desempenho permanecem como etapas futuras. Assim, a referência estabelecida não caracteriza, isoladamente, a variabilidade do desempenho ao longo do tempo.
