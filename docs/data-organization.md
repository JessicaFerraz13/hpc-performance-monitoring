# Organização dos dados e resultados experimentais

Este documento descreve a organização dos registros experimentais, dos dados processados e dos gráficos do projeto `hpc-performance-monitoring`, bem como os critérios adotados para sua identificação, preservação e rastreabilidade.

A metodologia de validação e análise das medições está descrita em [Metodologia experimental](benchmark-methodology.md). Os procedimentos de geração dos arquivos nas rodadas automatizadas estão documentados em [HPL — Automação das rodadas experimentais](hpl-automation.md).

## Estrutura de diretórios

Os registros experimentais e os resultados são organizados nos seguintes diretórios:

```text
data/
├── raw/
│   ├── hpl/
│   │   ├── preliminary/
│   │   ├── validation/
│   │   ├── tuning/
│   │   ├── baseline/
│   │   ├── integration-tests/
│   │   ├── reproduction/
│   │   └── monitoring/
│   └── osu/
│       └── preliminary/
└── processed/
    ├── hpl/
    │   ├── baseline/
    │   ├── integration-tests/
    │   ├── reproduction/
    │   └── monitoring/
    └── osu/

plots/
├── hpl/
│   ├── baseline/
│   ├── integration-tests/
│   ├── reproduction/
│   └── monitoring/
└── osu/
```

| Diretório | Finalidade |
| --- | --- |
| [`data/raw/`](../data/raw/) | Armazenamento dos registros originais das execuções |
| [`data/processed/`](../data/processed/) | Armazenamento das medições extraídas e dos resultados da análise estatística |
| [`plots/`](../plots/) | Armazenamento dos gráficos gerados a partir dos dados processados |

A estrutura representa os diretórios existentes no ambiente de desenvolvimento, incluindo aqueles ainda sem arquivos. Os diretórios vazios não são representados no repositório Git até que contenham arquivos versionados.

## Dados brutos

Os dados brutos correspondem aos registros originais das execuções dos *benchmarks*, preservados para consulta, validação das medições e reprodução do processamento dos resultados.

### HPL

Os registros do HPL estão organizados em [`data/raw/hpl/`](../data/raw/hpl/) conforme a finalidade dos experimentos.

| Categoria | Finalidade |
| --- | --- |
| [`preliminary/`](../data/raw/hpl/preliminary/) | Execução preliminar e validação funcional inicial |
| [`validation/`](../data/raw/hpl/validation/) | Validação da execução distribuída e comparação entre interfaces de comunicação |
| [`tuning/`](../data/raw/hpl/tuning/) | Ajuste experimental da grade lógica e do mapeamento dos processos MPI |
| [`baseline/`](../data/raw/hpl/baseline/) | Execuções utilizadas no estabelecimento da referência de desempenho |
| [`integration-tests/`](../data/raw/hpl/integration-tests/) | Testes de integração e validação da automação |
| [`reproduction/`](../data/raw/hpl/reproduction/) | Rodadas destinadas à reprodução dos experimentos de referência |
| `monitoring/` | Rodadas destinadas ao monitoramento de desempenho |

Os arquivos de saída são identificados pelo JobID atribuído pelo Slurm, permitindo associar os registros de uma mesma execução.

| Arquivo | Conteúdo |
| --- | --- |
| `hpl-<JobID>.out` | Saída padrão da execução, incluindo os parâmetros, as medições e o resultado da validação numérica |
| `hpl-<JobID>.err` | Saída de erros, incluindo os registros de afinidade dos processos MPI e eventuais mensagens de diagnóstico |
| `round.log` | Registro das atividades de uma rodada automatizada |

Por exemplo, os arquivos [`hpl-1150.out`](../data/raw/hpl/baseline/hpl-1150.out) e [`hpl-1150.err`](../data/raw/hpl/baseline/hpl-1150.err) correspondem à execução de referência identificada pelo JobID `1150`.

Os procedimentos experimentais e os resultados estão descritos em [HPL — Configuração e execução preliminar](hpl-preliminary.md) e [HPL — Estabelecimento da referência de desempenho](hpl-baseline.md).

### OSU Micro-Benchmarks

Os registros da execução preliminar do OSU estão armazenados em [`data/raw/osu/preliminary/`](../data/raw/osu/preliminary/).

| Arquivo | Conteúdo |
| --- | --- |
| [`osu-1226.out`](../data/raw/osu/preliminary/osu-1226.out) | Identificação da execução e medições de latência e largura de banda |
| [`osu-1226.err`](../data/raw/osu/preliminary/osu-1226.err) | Registros de distribuição e afinidade dos processos MPI |

Nesta etapa, os resultados do OSU são consultados diretamente nos registros da execução. Ainda não foi implementada uma rotina de extração, análise estatística e geração de gráficos para esses testes.

As avaliações complementares com InfiniBand nativo foram realizadas em um ambiente de software independente. Seus registros brutos não integram a estrutura atual do repositório. Os resultados apresentados estão documentados em [HPL — Estabelecimento da referência de desempenho](hpl-baseline.md) e [OSU Micro-Benchmarks — Configuração e execução preliminar](osu-preliminary.md).

## Dados processados

Os dados processados do HPL são armazenados em formato CSV no diretório [`data/processed/hpl/`](../data/processed/hpl/), mantendo a separação entre os resultados de referência e os resultados das rodadas posteriores.

| Arquivo | Colunas | Conteúdo |
| --- | ---: | --- |
| `measurements.csv` | 61 | Medições individuais, condições experimentais e resultados das validações |
| `statistics.csv` | 29 | Estatísticas consolidadas por quantidade de nós |
| `outliers.csv` | 7 | Classificação individual das medições válidas quanto à presença de valores atípicos |

A estrutura de campos de cada tipo de arquivo é mantida nos diferentes conjuntos de dados processados.

O arquivo `measurements.csv` mantém a identificação dos *jobs* e dos respectivos arquivos de saída, permitindo consultar os registros que originaram as medições. As medições inválidas são preservadas juntamente com seus diagnósticos, mas não são utilizadas no cálculo das estatísticas.

Os arquivos de referência estão disponíveis em [`data/processed/hpl/baseline/`](../data/processed/hpl/baseline/). Os dados processados das demais rodadas são armazenados em seus respectivos diretórios de categoria e identificação.

A descrição dos campos de validação e os procedimentos de processamento estão apresentados em [HPL — Automação das rodadas experimentais](hpl-automation.md).

## Gráficos

Os gráficos do HPL são armazenados em formato PNG no diretório [`plots/hpl/`](../plots/hpl/), seguindo a organização dos dados processados.

| Arquivo | Métrica apresentada |
| --- | --- |
| `time.png` | Tempo médio de execução |
| `gflops.png` | Desempenho computacional médio |
| `speedup.png` | *Speed-up* observado e ideal |
| `efficiency.png` | Eficiência paralela observada e ideal |

Os gráficos de referência estão disponíveis em [`plots/hpl/baseline/`](../plots/hpl/baseline/). A geração dos gráficos das rodadas posteriores depende da disponibilidade das respectivas métricas nos dados processados.

## Organização das rodadas experimentais

Os resultados do *baseline* original são armazenados diretamente nos diretórios da categoria `baseline`. Nas rodadas automatizadas, é utilizado um nível adicional de identificação, comum aos diretórios de dados brutos, dados processados e gráficos.

A rodada de reprodução identificada por `20261221T172959Z-epcy1nea` exemplifica essa organização:

| Tipo de registro | Diretório |
| --- | --- |
| Dados brutos | [`data/raw/hpl/reproduction/20261221T172959Z-epcy1nea/`](../data/raw/hpl/reproduction/20261221T172959Z-epcy1nea/) |
| Dados processados | [`data/processed/hpl/reproduction/20261221T172959Z-epcy1nea/`](../data/processed/hpl/reproduction/20261221T172959Z-epcy1nea/) |
| Gráficos | [`plots/hpl/reproduction/20261221T172959Z-epcy1nea/`](../plots/hpl/reproduction/20261221T172959Z-epcy1nea/) |

A utilização do mesmo identificador permite relacionar os arquivos de uma rodada sem confundi-los com os resultados de outras rodadas ou com a referência original.

O arquivo `round.log` preserva o registro da rodada mesmo quando não são gerados arquivos de medições, estatísticas ou gráficos.

A formação dos identificadores, a seleção das categorias e os registros das rodadas estão descritos na seção [Organização dos resultados](hpl-automation.md#organização-dos-resultados) do documento [HPL — Automação das rodadas experimentais](hpl-automation.md).

## Preservação dos registros e rastreabilidade

A separação entre dados brutos, dados processados e gráficos permite consultar as medições originais e reproduzir o processamento sem alterar os registros das execuções.

A identificação das condições experimentais é complementada pelos seguintes arquivos:

- Configurações do HPL preservadas em [`benchmarks/hpl/configs/`](../benchmarks/hpl/configs/).
- Especificações dos ambientes Spack preservadas em [`benchmarks/spack-env/`](../benchmarks/spack-env/) e [`benchmarks/spack-env-osu/`](../benchmarks/spack-env-osu/).
- Scripts de execução e processamento preservados em [`scripts/`](../scripts/).

Os registros das execuções e os arquivos de medições do HPL incluem informações sobre os recursos utilizados, os parâmetros experimentais, as versões de software e os *checksums* das configurações, quando disponíveis.

Os resultados originais do *baseline* devem ser preservados. A reprodução dos experimentos e as novas rodadas de monitoramento devem utilizar diretórios distintos, evitando a substituição das medições e dos resultados de referência.

## Controle de versão dos resultados

O repositório Git preserva as configurações dos *benchmarks*, as especificações dos ambientes de software, os scripts, a documentação e os registros experimentais disponibilizados no projeto, incluindo os dados brutos, os arquivos CSV e os gráficos.

O arquivo [`.gitignore`](../.gitignore) exclui os arquivos internos gerados pelo Spack, os diretórios temporários de execução do HPL, os arquivos temporários de editores, o cache do Python e os ambientes virtuais Python. Os diretórios de resultados não são excluídos por essas regras.

A criação de uma rodada não implica seu versionamento automático. Os novos registros devem ser conferidos antes de sua inclusão no Git.

O diretório `reports/` está reservado à geração futura de relatórios automatizados de desempenho, não contendo arquivos nesta etapa do projeto. Os diretórios destinados ao processamento e à visualização dos resultados do OSU também não contêm arquivos nesta etapa do projeto. Ainda não foram realizadas rodadas na categoria `monitoring`, permanecendo a coleta periódica e a consolidação de uma série histórica de desempenho como possibilidades de continuidade do trabalho.
