# HPC Performance Monitoring

Projeto de desenvolvimento de um sistema de monitoramento histórico de desempenho do *cluster* Tuco-Tuco, do Centro de Ciências Computacionais (C3) da Universidade Federal do Rio Grande - FURG.

O projeto utiliza dois *benchmarks* com finalidades complementares:

- HPL (High Performance Linpack): avaliação do desempenho computacional e da escalabilidade.
- OSU Micro-Benchmarks: avaliação da latência e da largura de banda da comunicação MPI entre os nós.

## Funcionalidades implementadas

- Execução automatizada de rodadas experimentais do HPL sob demanda, com seleção da quantidade de nós e de repetições.
- Extração e validação das medições, análise estatística e geração dos gráficos do HPL.
- Armazenamento independente dos registros e resultados de cada rodada experimental.
- Estabelecimento de uma referência de desempenho (*baseline*) do HPL para um, dois e três nós.
- Configuração e execução preliminar dos testes de comunicação ponto a ponto do OSU.

## Estrutura do projeto

| Diretório | Conteúdo |
| --- | --- |
| [`benchmarks/`](benchmarks/) | Configurações dos *benchmarks* e dos ambientes Spack |
| [`scripts/`](scripts/) | Scripts de execução, automação e processamento |
| [`data/`](data/) | Registros experimentais e dados processados |
| [`plots/`](plots/) | Gráficos de desempenho |
| [`docs/`](docs/) | Documentação técnica |
| `reports/` | Diretório reservado à geração futura de relatórios |

## Pré-requisitos

- Acesso autorizado ao *cluster* Tuco-Tuco e ao Slurm.
- Ambientes Spack configurados para os respectivos *benchmarks*.
- Bash, Python e bibliotecas de processamento e visualização dos resultados.

As versões utilizadas, as dependências e os procedimentos de reprodução dos ambientes estão descritos em [Ambiente de software](docs/software-environment.md).

## Utilização

Com o ambiente HPL configurado e os nós disponíveis, acessar o diretório do projeto no *cluster* e iniciar uma rodada experimental:

```bash
cd ~/hpc-performance-monitoring

python3 scripts/automate-hpl.py \
    --nos 1 2 3 \
    --repeticoes 5
```

O comando planeja 15 execuções e armazena os resultados na categoria `monitoring`, em diretórios exclusivos nos caminhos `data/raw/hpl/`, `data/processed/hpl/` e `plots/hpl/`, preservando os registros do *baseline*.

As opções de execução e os procedimentos de processamento estão descritos em [HPL — Automação das rodadas experimentais](docs/hpl-automation.md). Para a execução dos testes de comunicação MPI, consultar [OSU Micro-Benchmarks — Configuração e execução preliminar](docs/osu-preliminary.md).

## Resultados experimentais

A referência de desempenho do HPL foi estabelecida utilizando escalabilidade forte e cinco repetições válidas por configuração. Os resultados médios obtidos foram:

| Nós | Processos MPI | Tempo (s) | GFLOPS | *Speed-up* | Eficiência |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 16 | 50,964 | 460,304 | 1,000 | 100,00% |
| 2 | 32 | 26,810 | 875,002 | 1,901 | 95,05% |
| 3 | 48 | 19,146 | 1225,280 | 2,662 | 88,73% |

<p align="center">
  <img src="plots/hpl/baseline/gflops.png" alt="Desempenho computacional médio do HPL" width="48%">
  <img src="plots/hpl/baseline/speedup.png" alt="Speed-up do HPL" width="48%">
</p>

Os resultados completos, incluindo as demais métricas e a análise da variabilidade, estão disponíveis em [HPL — Estabelecimento da referência de desempenho](docs/hpl-baseline.md).

## Documentação

- [Ambiente computacional — *cluster* Tuco-Tuco](docs/cluster.md)
- [Ambiente de software](docs/software-environment.md)
- [Metodologia experimental](docs/benchmark-methodology.md)
- [HPL — Configuração e execução preliminar](docs/hpl-preliminary.md)
- [HPL — Estabelecimento da referência de desempenho](docs/hpl-baseline.md)
- [HPL — Automação das rodadas experimentais](docs/hpl-automation.md)
- [OSU Micro-Benchmarks — Configuração e execução preliminar](docs/osu-preliminary.md)
- [Organização dos dados e resultados experimentais](docs/data-organization.md)
- [Diagnóstico e resolução de problemas](docs/troubleshooting.md)
- [Manutenção e continuidade do projeto](docs/maintenance.md)

## Limitações e trabalhos futuros

A indisponibilidade do nó `n001` durante os experimentos restringiu a validação do HPL às configurações de até três nós. Os experimentos do OSU permanecem em caráter preliminar.

O sistema atual constitui a base para o monitoramento histórico de desempenho. A validação da configuração de quatro nós, a consolidação e a automação dos experimentos do OSU, a execução periódica dos *benchmarks*, a análise histórica, a identificação de possíveis regressões e a geração automatizada de relatórios permanecem como etapas futuras, descritas em [Manutenção e continuidade do projeto](docs/maintenance.md).
