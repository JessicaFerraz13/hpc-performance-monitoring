# HPL — Automação das rodadas experimentais

Este documento descreve o sistema desenvolvido para automatizar rodadas experimentais do High Performance Linpack (HPL) no *cluster* Tuco-Tuco, incluindo a submissão e a execução dos *jobs*, a extração e validação das medições, a análise estatística e a geração dos gráficos.

Uma rodada experimental corresponde ao conjunto planejado de execuções, definido pelas configurações de nós e pela quantidade de repetições de cada configuração. Neste projeto, cada configuração é definida pela quantidade de nós, à qual está associado um conjunto fixo de nós computacionais.

A automação utiliza as configurações experimentais estabelecidas em [HPL — Estabelecimento da referência de desempenho](hpl-baseline.md) e os critérios definidos em [Metodologia experimental](benchmark-methodology.md).

## Objetivos

- Automatizar a execução de rodadas experimentais do HPL.
- Permitir a seleção das configurações de nós e da quantidade de repetições.
- Padronizar as condições de execução.
- Integrar a extração, a validação e o processamento dos resultados.
- Permitir o aproveitamento de medições válidas em rodadas incompletas.
- Organizar e preservar os registros experimentais de cada rodada.

## Arquitetura da automação

A automação foi implementada utilizando Bash e Python, com integração ao escalonador Slurm.

O sistema é composto por cinco scripts:

| Script                                           | Responsabilidade                              |
| ------------------------------------------------ | --------------------------------------------- |
| [`run-hpl.sh`](../scripts/run-hpl.sh)           | Preparação do ambiente e execução do HPL  |
| [`extract-hpl.py`](../scripts/extract-hpl.py)   | Extração e validação das medições       |
| [`analyze-hpl.py`](../scripts/analyze-hpl.py)   | Análise estatística das medições válidas |
| [`plot-hpl.py`](../scripts/plot-hpl.py)         | Geração dos gráficos                       |
| [`automate-hpl.py`](../scripts/automate-hpl.py) | Orquestração das rodadas experimentais      |

O script `automate-hpl.py` constitui o ponto de entrada da automação, integrando os demais componentes.

### Fluxo de execução

<p align="center">
  <img src="images/hpl-automation-flow.png"
       alt="Fluxo de automação das rodadas experimentais do HPL"
       width="500">
</p>

A etapa de pós-processamento é iniciada após a conclusão da etapa de execução, desde que a rodada não tenha sido interrompida e existam registros do HPL.

Os scripts [`run-hpl.sh`](../scripts/run-hpl.sh), [`extract-hpl.py`](../scripts/extract-hpl.py), [`analyze-hpl.py`](../scripts/analyze-hpl.py) e [`plot-hpl.py`](../scripts/plot-hpl.py) também podem ser utilizados individualmente, sem a utilização do `automate-hpl.py`.

### Dependências

| Componente   | Finalidade                                 |
| ------------ | ------------------------------------------ |
| Bash | Execução do script `run-hpl.sh` |
| Python | Automação e processamento dos resultados |
| Slurm        | Gerenciamento dos recursos computacionais  |
| Open MPI     | Execução distribuída do HPL             |
| HPL          | *Benchmark* de desempenho computacional  |
| Matplotlib   | Geração dos gráficos                    |

Os scripts `automate-hpl.py`, `extract-hpl.py` e `analyze-hpl.py` utilizam exclusivamente módulos da biblioteca padrão do Python.

O script `plot-hpl.py` utiliza Matplotlib com o *backend* `Agg`, permitindo a geração dos gráficos sem interface gráfica.

A configuração das dependências está descrita em [Ambiente de software](software-environment.md).

## Componentes da automação

### Execução do HPL — `run-hpl.sh`

O script `run-hpl.sh` é submetido ao Slurm e executado no contexto dos recursos computacionais alocados.

Suas principais responsabilidades são:

- Identificar a quantidade de nós e processos MPI alocados.
- Selecionar o arquivo de configuração correspondente.
- Disponibilizar os executáveis por meio da *view* do ambiente Spack.
- Configurar as variáveis de ambiente.
- Criar um diretório de trabalho temporário.
- Executar o HPL utilizando `mpirun`.
- Registrar as condições experimentais e os resultados.
- Remover o diretório temporário ao término da execução.
- Propagar o código de retorno do `mpirun` em caso de falha.

A execução utiliza as seguintes condições:

| Parâmetro                 | Configuração                  |
| -------------------------- | ------------------------------- |
| Partição Slurm           | `all`                         |
| Alocação exclusiva       | Habilitada                      |
| `--overcommit`           | Habilitado                      |
| Limite de execução       | 10 minutos                      |
| Processos MPI por nó      | 16                              |
| Afinidade                  | Um processo por núcleo físico |
| *Oversubscription* MPI   | Desabilitada                    |
| *Threads* OpenMP         | 1                               |
| *Threads* OpenBLAS       | 1                               |
| Interface BTL TCP          | `ib0`                         |
| Seleção da interface OOB | Automática                     |

Os arquivos de configuração são selecionados no diretório [`benchmarks/hpl/configs/reference/`](../benchmarks/hpl/configs/reference/).

A configuração experimental e os procedimentos de execução manual estão descritos em [HPL — Estabelecimento da referência de desempenho](hpl-baseline.md).

Durante uma rodada automatizada, os caminhos dos arquivos `.out` e `.err` são definidos pelo `automate-hpl.py`.

### Extração e validação — `extract-hpl.py`

O script `extract-hpl.py` percorre os arquivos `hpl-*.out` do diretório informado e identifica os respectivos arquivos `.err`.

As informações extraídas são consolidadas no arquivo `measurements.csv`, que possui 61 colunas.

| Categoria             | Informações extraídas                                  |
| --------------------- | --------------------------------------------------------- |
| Identificação       | JobID, nome do *job*, repetição e horários           |
| Recursos              | Nós e processos MPI                                      |
| Ambiente              | Versões, interfaces, *threads* e *checksums*         |
| Configuração        | Parâmetros experimentais do HPL                          |
| Desempenho            | Tempo de execução, GFLOPS e tempos internos             |
| Validação numérica | Resíduo, limiar e resultado                              |
| Afinidade MPI         | Distribuição e vinculação dos processos               |
| Diagnóstico          | Classificação das medições, avisos e inconsistências |

#### Parâmetros de entrada

| Argumento        | Descrição                               |
| ---------------- | ----------------------------------------- |
| `--entrada`    | Diretório dos registros brutos           |
| `--saida`      | Caminho do arquivo CSV                    |
| `--nos`        | Configurações de nós esperadas         |
| `--repeticoes` | Repetições esperadas por configuração |

Todos os argumentos são obrigatórios.

#### Validação das medições

A validação individual considera:

- Presença dos campos obrigatórios.
- Consistência dos valores numéricos e horários.
- Correspondência entre JobID e nome do arquivo.
- Consistência entre recursos alocados e grade lógica de processos.
- Correspondência com os parâmetros de referência verificados pelo script.
- Aprovação da validação numérica do HPL.
- Afinidade e distribuição dos processos MPI.
- Ausência de mensagens adicionais aos registros de afinidade no arquivo `.err`.
- Ausência de repetições duplicadas.

Os parâmetros experimentais verificados diretamente são:

| Parâmetro            | Valor esperado   |
| --------------------- | ---------------- |
| `N`                 | 32768            |
| `NB`                | 128              |
| `P`                 | 4                |
| `PMAP`              | 1 (*column-major*) |
| Processos MPI por nó | 16               |
| *Threads* OpenMP    | 1                |
| *Threads* OpenBLAS  | 1                |
| Limiar de validação numérica    | 16,0             |

O valor de `Q` é verificado por meio da relação entre a grade lógica e a quantidade de processos MPI.

A validação da afinidade verifica a presença dos *ranks* esperados, a quantidade de registros, a utilização de núcleos distintos e a distribuição de 16 processos por nó.

A ausência de informações complementares ou a presença de tempos internos inválidos pode gerar avisos sem invalidar a medição.

#### Validação do conjunto experimental

| Campo                   | Descrição                                                                                           |
| ----------------------- | ----------------------------------------------------------------------------------------------------- |
| `medicao_valida`      | Indica se a medição atende aos critérios individuais                                               |
| `conjunto_completo`   | Indica se o conjunto contém exatamente as combinações esperadas de nós e repetições, sem duplicações |
| `conjunto_valido`     | Indica se o conjunto está completo e todas as medições são válidas                               |
| `diagnostico_medicao` | Registra os motivos de invalidação da medição                                                     |
| `diagnostico_binding` | Registra inconsistências na validação da afinidade                                                 |
| `avisos_medicao`      | Registra problemas em informações complementares                                                    |

As medições inválidas são preservadas no CSV juntamente com seus diagnósticos.

Um conjunto incompleto pode conter medições individualmente válidas, permitindo seu aproveitamento durante a análise.

### Análise estatística — `analyze-hpl.py`

O script `analyze-hpl.py` utiliza exclusivamente as medições classificadas como válidas pelo extrator, agrupando-as conforme a quantidade de nós.

São gerados os seguintes arquivos:

| Arquivo            | Conteúdo                                                                                   |
| ------------------ | ------------------------------------------------------------------------------------------- |
| `statistics.csv` | Estatísticas consolidadas por configuração                                               |
| `outliers.csv`   | Classificação individual das medições válidas quanto à presença de valores atípicos |

#### Parâmetros de entrada

| Argumento        | Descrição                               |
| ---------------- | ----------------------------------------- |
| `--entrada`    | Arquivo CSV de medições                 |
| `--saida`      | Diretório dos arquivos de análise       |
| `--nos`        | Configurações de nós esperadas         |
| `--repeticoes` | Repetições esperadas por configuração |

Todos os argumentos são obrigatórios.

#### Disponibilidade das estatísticas

As métricas calculadas dependem da quantidade de medições válidas de cada configuração.

| Estatística                                    | Mínimo de medições válidas |
| ----------------------------------------------- | -----------------------------: |
| Média, mediana, mínimo e máximo              |                              1 |
| Desvio-padrão amostral                         |                              2 |
| Coeficiente de variação                       |                              2 |
| Quartis e intervalo interquartil                |                              2 |
| Limites interquartis                            |                              2 |
| Classificação de possíveis valores atípicos |                              5 |

Os campos correspondentes às estatísticas indisponíveis permanecem vazios.

Quando não existem medições suficientes para a classificação de valores atípicos, o arquivo `outliers.csv` registra `NAO_AVALIADO`.

As medições válidas sinalizadas como possíveis valores atípicos são mantidas nas estatísticas.

O *speed-up* e a eficiência paralela são calculados utilizando exclusivamente a referência de um nó da própria rodada experimental. Na ausência de uma medição válida nessa configuração, essas métricas não são calculadas.

As fórmulas e os critérios estatísticos estão descritos em [Metodologia experimental](benchmark-methodology.md).

### Geração dos gráficos — `plot-hpl.py`

O script `plot-hpl.py` utiliza o arquivo de estatísticas para gerar os gráficos das métricas disponíveis.

#### Parâmetros de entrada

| Argumento     | Descrição                  |
| ------------- | ---------------------------- |
| `--entrada` | Arquivo CSV de estatísticas |
| `--saida`   | Diretório dos gráficos     |

Ambos os argumentos são obrigatórios.

#### Gráficos gerados

| Arquivo            | Métrica                               |
| ------------------ | -------------------------------------- |
| `time.png`       | Tempo médio de execução             |
| `gflops.png`     | Desempenho computacional médio        |
| `speedup.png`    | *Speed-up* observado e ideal         |
| `efficiency.png` | Eficiência paralela observada e ideal |

Os gráficos são armazenados em formato PNG, com resolução de 300 DPI e dimensões configuradas de 7 × 4,5 polegadas.

Os gráficos de tempo e GFLOPS apresentam os valores médios, sem barras de erro.

Os gráficos de *speed-up* e eficiência não são gerados quando as respectivas métricas estão indisponíveis.

A ausência das médias de tempo ou GFLOPS impede a geração dos gráficos.

### Orquestração das rodadas — `automate-hpl.py`

O script `automate-hpl.py` coordena as execuções individuais do HPL e integra o processamento dos resultados de uma rodada experimental.

Suas principais responsabilidades são:

- Interpretar e validar os argumentos de entrada.
- Criar os diretórios exclusivos da rodada.
- Consultar os estados dos nós computacionais.
- Submeter sequencialmente os *jobs* ao Slurm.
- Registrar execuções bem-sucedidas, malsucedidas e não submetidas.
- Executar os scripts de pós-processamento.
- Verificar a geração dos arquivos esperados.
- Registrar as operações realizadas.

#### Seleção dos nós

Os conjuntos de nós são definidos de acordo com as configurações experimentais de referência.

| Quantidade de nós | Nós computacionais                    | Processos MPI |
| -----------------: | -------------------------------------- | ------------: |
|                  1 | `n002`                               |            16 |
|                  2 | `n002`, `n003`                     |            32 |
|                  3 | `n002`, `n003`, `n004`           |            48 |
|                  4 | `n001`, `n002`, `n003`, `n004` |            64 |

Não é realizada substituição automática dos nós computacionais.

#### Consulta ao Slurm

Antes de cada submissão, o script consulta os estados dos nós da partição `all`:

```bash
sinfo -N -h -p all -o "%N %T"
```

A consulta possui limite de execução de 15 segundos.

Os estados aceitos para submissão são:

- `idle`;
- `allocated`;
- `allocated+`;
- `mixed`;
- `completing`.

A aceitação de estados associados a nós ocupados permite que os *jobs* aguardem a liberação dos recursos na fila do Slurm.

Quando algum nó necessário apresenta um estado não permitido ou desconhecido, a execução correspondente não é submetida ao Slurm e é registrada no `round.log` com a classificação `OMITIDO`.

#### Submissão dos *jobs*

O orquestrador utiliza o comando `sbatch` com as seguintes opções:

| Opção        | Finalidade                                   |
| -------------- | -------------------------------------------- |
| `--wait`     | Aguardar a conclusão do *job*             |
| `--parsable` | Retornar o JobID em formato adequado ao processamento automatizado         |
| `--job-name` | Identificar a configuração e a repetição |
| `--nodes`    | Definir a quantidade de nós                 |
| `--nodelist` | Definir os nós computacionais               |
| `--ntasks`   | Definir a quantidade de tarefas solicitadas ao Slurm        |
| `--output`   | Definir o arquivo `.out`                   |
| `--error`    | Definir o arquivo `.err`                   |

Os nomes dos *jobs* seguem o padrão:

```text
hpl-<pasta>-<n>n-r<r>
```

Em que:

- `pasta` identifica a categoria da rodada;
- `n` representa a quantidade de nós;
- `r` representa a repetição.

As configurações são ordenadas pela quantidade de nós e executadas sequencialmente em cada ciclo de repetição.

Para três configurações e duas repetições, por exemplo:

```text
Ciclo 1: 1 nó → 2 nós → 3 nós
Ciclo 2: 1 nó → 2 nós → 3 nós
```

Diferentemente da coleta original do *baseline*, a ordem das configurações permanece fixa entre os ciclos de repetição.

#### Pós-processamento integrado

Após a conclusão da etapa de execução, desde que a rodada não tenha sido interrompida e exista pelo menos um arquivo `hpl-*.out`, o orquestrador realiza a extração e a validação das medições.

Caso exista pelo menos uma medição válida, é executado o script de análise estatística. Após a conclusão bem-sucedida dessa etapa, são gerados os gráficos das métricas disponíveis.

O orquestrador verifica a geração dos arquivos `measurements.csv`, `statistics.csv` e `outliers.csv`, além dos gráficos obrigatórios `time.png` e `gflops.png`.

Os gráficos de *speed-up* e eficiência são considerados complementares, pois dependem da disponibilidade da referência de um nó.

## Procedimentos de utilização

### Pré-requisitos

Antes de iniciar uma rodada experimental, devem estar disponíveis:

- Acesso ao *cluster* e ao Slurm.
- Ambiente Spack configurado para o HPL.
- Executáveis do HPL e do Open MPI na *view* do ambiente.
- Arquivos de configuração de referência.
- Interpretador Python e biblioteca Matplotlib.

A ativação prévia do ambiente Spack não é necessária quando os executáveis estão disponíveis na *view* utilizada pelo script `run-hpl.sh`.

### Parâmetros da automação

| Argumento        | Descrição                                            | Obrigatório |
| ---------------- | ------------------------------------------------------ | ------------ |
| `--nos`        | Quantidades de nós, entre 1 e 4                       | Sim          |
| `--repeticoes` | Quantidade positiva de repetições por configuração | Sim          |
| `--pasta`      | Nome da categoria de armazenamento                     | Não         |

O argumento `--nos` não admite valores duplicados.

O argumento `--pasta` possui valor padrão `monitoring` e aceita nomes iniciados por letra ou número, contendo letras, números, hífens e sublinhados.

### Execução de uma rodada experimental

**Acessar o diretório do projeto:**

```bash
cd ~/hpc-performance-monitoring
```

**Consultar os argumentos disponíveis:**

```bash
python3 scripts/automate-hpl.py --help
```

**Executar uma rodada com um, dois e três nós:**

```bash
python3 scripts/automate-hpl.py \
    --nos 1 2 3 \
    --repeticoes 5
```

O comando planeja 15 execuções, armazenando os resultados na categoria `monitoring`.

**Executar uma rodada com dois e três nós:**

```bash
python3 scripts/automate-hpl.py \
    --nos 2 3 \
    --repeticoes 5
```

Nesse caso, são planejadas dez execuções. Como não foi solicitada a configuração de um nó, o *speed-up* e a eficiência paralela não serão calculados.

**Executar uma rodada de teste:**

```bash
python3 scripts/automate-hpl.py \
    --nos 1 \
    --repeticoes 1 \
    --pasta integration-tests
```

O argumento `--pasta` permite separar rodadas de monitoramento, testes de integração e outras finalidades.

### Acompanhamento da execução

As mensagens da automação são apresentadas no terminal e armazenadas no arquivo `round.log`.

Ao término da execução, o código de retorno da automação pode ser consultado imediatamente com:

```bash
echo $?
```

Os códigos de retorno estão descritos na seção [Códigos de retorno](#códigos-de-retorno).

## Organização dos resultados

Os resultados são organizados em diretórios de acordo com a categoria e o identificador da rodada experimental.

A categoria é definida pelo argumento `--pasta`, permitindo separar rodadas de monitoramento, testes de integração e outras finalidades. Quando esse argumento não é informado, utiliza-se a categoria `monitoring`.

Para cada rodada, o orquestrador cria diretórios exclusivos, identificados pela data e hora em UTC e por um sufixo gerado automaticamente.

Exemplo de identificador:

```text
20261216T184332Z-il_hz7bn
```

O mesmo identificador é utilizado nos diretórios de dados brutos, dados processados e gráficos.

Na estrutura apresentada a seguir, `<pasta>` representa a categoria da rodada e `<rodada>` representa o identificador exclusivo gerado pelo orquestrador.

```text
data/
├── raw/hpl/<pasta>/<rodada>/
│   ├── round.log
│   ├── hpl-<JobID>.out
│   └── hpl-<JobID>.err
└── processed/hpl/<pasta>/<rodada>/
    ├── measurements.csv
    ├── statistics.csv
    └── outliers.csv

plots/hpl/<pasta>/<rodada>/
├── time.png
├── gflops.png
├── speedup.png
└── efficiency.png
```

Os três diretórios são criados no início da rodada. O arquivo `round.log` é gerado independentemente da realização das execuções. A presença dos demais arquivos depende das execuções realizadas e dos resultados das etapas de pós-processamento.

### Registro da rodada

O arquivo `round.log` contém:

- Identificador e categoria da rodada.
- Horários de início e término em UTC.
- Diretórios de armazenamento.
- Configurações e repetições solicitadas.
- Estados dos nós computacionais.
- Identificadores e códigos de retorno dos *jobs*.
- Execuções bem-sucedidas, malsucedidas, não submetidas ou sem resultado.
- Mensagens e códigos de retorno dos scripts de processamento.
- Caminhos dos arquivos gerados.
- Resultado final da automação.

### Proteção dos resultados de referência

A criação de diretórios exclusivos para cada rodada evita a sobrescrita dos resultados de rodadas anteriores durante a execução automatizada.

Os scripts de processamento também possuem verificações específicas para impedir a sobrescrita dos arquivos CSV e PNG originais do *baseline* nos respectivos caminhos protegidos.

## Tratamento de falhas

O sucesso da execução de um *job* e a validade experimental da medição são tratados separadamente.

O código de retorno do `sbatch`, utilizado com a opção `--wait`, indica o resultado da execução do *job*, enquanto a validade da medição é determinada posteriormente pelo extrator.

### Execução dos *jobs*

| Situação | Comportamento |
| --- | --- |
| Nó em estado não permitido ou desconhecido | Registra a execução como não submetida e prossegue |
| *Job* malsucedido com JobID identificado | Registra a falha e prossegue |
| Falha na consulta ao Slurm | Interrompe a rodada |
| JobID não identificado | Interrompe a rodada |
| Interrupção pelo usuário | Interrompe a automação |

Não são realizadas novas tentativas automáticas para as execuções não submetidas ou malsucedidas.

### Processamento dos resultados

| Situação | Comportamento |
| --- | --- |
| Conjunto completo e válido | Realiza o processamento normalmente |
| Conjunto incompleto ou inválido com medições válidas | Realiza o processamento parcial |
| Configuração sem medições válidas | Não inclui a configuração na análise |
| Nenhum arquivo `.out` | Não realiza o pós-processamento |
| Nenhuma medição válida | Preserva o CSV de medições, sem realizar a análise ou gerar os gráficos |
| Ausência de referência de um nó | Não calcula o *speed-up* e a eficiência nem gera os gráficos correspondentes |
| Falha na extração | Interrompe o processamento quando o código de retorno não é aceito ou o CSV de medições não está disponível |
| Falha na análise | Não realiza a geração dos gráficos |
| Falha na geração dos gráficos | Preserva os CSVs gerados |

### Códigos de retorno

| Código | `extract-hpl.py`               | `analyze-hpl.py`                                  | `plot-hpl.py`                      | `automate-hpl.py`                                           |
| ------: | -------------------------------- | --------------------------------------------------- | ------------------------------------ | ------------------------------------------------------------- |
|       0 | Conjunto completo e válido      | Análise concluída                                 | Gráficos disponíveis gerados       | Rodada concluída com sucesso                                 |
|       1 | Conjunto incompleto ou inválido | Erro de leitura ou ausência de medições válidas | Estatísticas ausentes ou inválidas | Rodada com pendências ou interrompida por erro na execução |
|       2 | Argumentos inválidos            | Argumentos inválidos                               | Argumentos inválidos                | Argumentos inválidos                                         |
|       3 | Erro de gravação               | Erro de gravação                                  | Erro de entrada/saída               | Falha no armazenamento ou pós-processamento                  |
|     130 | —                               | —                                                  | —                                   | Interrupção pelo usuário                                   |

Uma análise parcial pode retornar o código `0`. A completude do conjunto experimental é determinada pelo extrator e considerada pelo orquestrador na classificação final da rodada.

### Interrupção manual

A automação pode ser interrompida utilizando `Ctrl+C`.

A interrupção do orquestrador não garante o cancelamento dos *jobs* submetidos ao Slurm.

Após uma interrupção, verificar a existência de *jobs* ativos:

```bash
squeue -u "$USER"
```

Caso seja necessário cancelar um *job* específico, utilizar o comando `scancel`, substituindo `1234` pelo JobID correspondente:

```bash
scancel 1234
```

Se a interrupção ocorrer durante a etapa de execução do HPL, o pós-processamento automático não será realizado.

Os registros já produzidos permanecem disponíveis para processamento manual.

## Testes de integração

Os testes de integração foram realizados utilizando a categoria `integration-tests`.

Foram avaliados o funcionamento integrado dos scripts, a seleção dos nós, o processamento de rodadas completas e incompletas e o tratamento de métricas indisponíveis.

Todos os testes utilizaram uma repetição por configuração.

### Rodadas realizadas

| Teste | Identificador da rodada | Configurações solicitadas | Execuções planejadas | Medições válidas | Execuções não submetidas |
| ---: | --- | --- | ---: | ---: | ---: |
| 1 | `20261216T184332Z-il_hz7bn` | 1 | 1 | 1 | 0 |
| 2 | `20261216T184808Z-efp2zhs6` | 1, 2, 3, 4 | 4 | 3 | 1 |
| 3 | `20261217T112246Z-7fkj5882` | 1, 2, 3, 4 | 4 | 3 | 1 |
| 4 | `20261217T112603Z-zqo2fue_` | 2, 3 | 2 | 2 | 0 |
| 5 | `20261217T112742Z-ompinax3` | 4 | 1 | 0 | 1 |
| **Total** | | | **12** | **9** | **3** |

As execuções planejadas com quatro nós não foram submetidas devido à indisponibilidade do nó `n001`.

Todos os *jobs* submetidos foram concluídos com sucesso e apresentaram medições válidas.

### Arquivos gerados

| Teste | Arquivos `.out` | Arquivos `.err` | CSVs | Gráficos | Resultado |
| ---: | ---: | ---: | ---: | ---: | --- |
| 1 | 1 | 1 | 3 | 4 | Completo |
| 2 | 3 | 3 | 3 | 4 | Parcial |
| 3 | 3 | 3 | 3 | 4 | Parcial |
| 4 | 2 | 2 | 3 | 2 | Completo |
| 5 | 0 | 0 | 0 | 0 | Sem medições |
| **Total** | **9** | **9** | **12** | **14** | |

Cada rodada também gerou um arquivo `round.log`.

Nos testes 2 e 3, a indisponibilidade do nó `n001` não impediu o processamento das demais configurações.

No teste 4, a ausência da configuração de um nó resultou na geração apenas dos gráficos de tempo e GFLOPS, sem invalidar a rodada.

No teste 5, nenhuma execução foi submetida e o pós-processamento não foi realizado.

### Registros dos testes

Os registros e resultados dos testes estão disponíveis nos seguintes diretórios:

- [`data/raw/hpl/integration-tests/`](../data/raw/hpl/integration-tests/);
- [`data/processed/hpl/integration-tests/`](../data/processed/hpl/integration-tests/);
- [`plots/hpl/integration-tests/`](../plots/hpl/integration-tests/).

Os testes confirmaram o funcionamento integrado dos componentes nas situações avaliadas.

As rodadas de integração apresentadas não abrangem todos os cenários de falha previstos na implementação nem a execução automatizada com múltiplas repetições por configuração.

## Limitações

A implementação atual apresenta as seguintes limitações:

- A configuração de quatro nós ainda não foi validada experimentalmente.
- A ordem das configurações permanece fixa entre os ciclos de repetição.
- Não são realizadas novas tentativas automáticas de execuções não submetidas ou malsucedidas.
- Não existe limite definido para o tempo de espera dos *jobs* na fila do Slurm.
- A interrupção do orquestrador não garante o cancelamento dos *jobs* submetidos.
- Os resultados não são comparados automaticamente com o *baseline*.

O extrator verifica a presença das versões, interfaces e *checksums* registrados, mas não realiza a comparação integral dessas informações com os valores de referência.

A comparabilidade entre rodadas depende da preservação das condições experimentais estabelecidas, incluindo o ambiente de software, as configurações do HPL, os conjuntos de nós, a distribuição dos processos MPI e o mecanismo de comunicação.

Alterações nessas condições devem ser avaliadas antes da comparação dos resultados com o *baseline*, podendo exigir o estabelecimento de uma nova referência de desempenho.

A automação foi implementada para execução sob demanda. O agendamento periódico, a consolidação de séries históricas, a detecção de degradações de desempenho e a emissão de alertas permanecem como possibilidades de desenvolvimento posterior.

## Considerações finais

A automação integra a execução do HPL e o processamento dos resultados, permitindo a realização de rodadas parametrizadas e o armazenamento independente dos registros de cada rodada.

O sistema permite o aproveitamento de medições válidas em rodadas incompletas e registra as condições de execução, os resultados e as inconsistências identificadas.

A implementação constitui a infraestrutura necessária para a coleta sistemática de medições e para o desenvolvimento posterior do monitoramento histórico de desempenho do *cluster*.
