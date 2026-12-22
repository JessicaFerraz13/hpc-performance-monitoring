# Diagnóstico e resolução de problemas

Este documento reúne orientações de diagnóstico e resolução dos principais problemas relacionados ao ambiente computacional, à execução dos *benchmarks* e à automação dos experimentos no *cluster* Tuco-Tuco.

## Acesso ao ambiente

Em caso de falha na conexão SSH, verificar a conexão VPN, a configuração do cliente SSH e a disponibilidade da chave de autenticação.

No computador local, consultar as mensagens detalhadas da conexão:

```bash
ssh -v tuco-tuco
```

Caso a autenticação seja concluída, mas a sessão seja encerrada pelo servidor, consultar a administração do *cluster*.

Os procedimentos de acesso estão descritos na seção [Acesso ao ambiente](cluster.md#acesso-ao-ambiente) do documento [Ambiente computacional — *cluster* Tuco-Tuco](cluster.md).

## Ambiente de software

| Problema | Procedimento |
| --- | --- |
| Comando `spack` indisponível | Carregar o Spack com `source ~/spack/share/spack/setup-env.sh` |
| Executáveis do HPL ou do OSU indisponíveis | Verificar a instalação do ambiente Spack correspondente e a disponibilidade de sua *view* |
| Erro de importação de bibliotecas Python | Verificar o interpretador utilizado e a instalação das dependências |

Os procedimentos de configuração e verificação estão descritos em [Ambiente de software](software-environment.md).

## Slurm

Consultar o estado dos nós e dos *jobs*:

```bash
sinfo -N -l
squeue -u "$USER"
```

Para consultar um *job* específico, utilizar `scontrol show job 1234`, substituindo `1234` pelo JobID correspondente.

| Problema | Procedimento |
| --- | --- |
| Nó indisponível | Consultar seu estado com `scontrol show node` seguido do nome do nó e utilizar configurações de nós disponíveis e validadas |
| *Job* pendente | Consultar o motivo informado pelo Slurm e verificar a disponibilidade dos recursos solicitados |
| Divergência entre os recursos físicos e os registrados no Slurm | Utilizar o procedimento de alocação com `--overcommit` validado para o HPL neste ambiente |
| Falha de inicialização MPI associada ao PMIx | Utilizar `mpirun` dentro da alocação concedida pelo Slurm, conforme os scripts de execução |

A correção de problemas relacionados à infraestrutura e à configuração administrativa do Slurm depende da administração do *cluster*. As condições observadas e as soluções adotadas estão descritas na seção [Particularidades e limitações do ambiente](cluster.md#particularidades-e-limitações-do-ambiente) do documento [Ambiente computacional — *cluster* Tuco-Tuco](cluster.md).

## Execução dos *benchmarks*

| Problema | Procedimento |
| --- | --- |
| Falha na execução distribuída do HPL | Verificar a interface selecionada para a comunicação MPI. A configuração de referência utiliza TCP sobre IPoIB (`ib0`) |
| Distribuição ou afinidade incorreta dos processos MPI | Consultar os registros de afinidade nos arquivos `.err` e conferir os parâmetros de execução |
| Falha na validação numérica do HPL | Consultar os arquivos `.out` e `.err` e verificar a configuração experimental utilizada |

A restrição do componente BTL `tcp` à interface `ib0` permitiu concluir as execuções distribuídas do HPL. A causa exata das falhas iniciais não foi determinada.

Os procedimentos de execução e validação estão descritos em [HPL — Estabelecimento da referência de desempenho](hpl-baseline.md) e [OSU Micro-Benchmarks — Configuração e execução preliminar](osu-preliminary.md).

## Automação e processamento dos resultados

| Situação | Procedimento |
| --- | --- |
| Rodada com pendências ou interrompida por erro | Consultar o arquivo `round.log` e os registros das execuções correspondentes |
| Medição inválida | Consultar `diagnostico_medicao`, `diagnostico_binding` e `mensagens_stderr` no arquivo `measurements.csv`, além dos registros originais da execução |
| Estatísticas indisponíveis | Verificar a quantidade de medições válidas da configuração |
| Gráficos de *speed-up* e eficiência ausentes | Verificar a existência de medições válidas da configuração de um nó |
| Interrupção manual da automação | Consultar os *jobs* ativos com `squeue -u "$USER"` e cancelar, se necessário, o *job* correspondente com `scancel` seguido do JobID |

A ausência de determinadas estatísticas ou gráficos não constitui necessariamente uma falha. Os critérios de processamento, os códigos de retorno e os procedimentos de interrupção estão descritos na seção [Tratamento de falhas](hpl-automation.md#tratamento-de-falhas) do documento [HPL — Automação das rodadas experimentais](hpl-automation.md).

## Preservação dos registros experimentais

Durante o diagnóstico, preservar os registros originais das execuções e realizar novos testes em diretórios independentes, sem substituir os resultados do *baseline*.

A organização e a preservação dos resultados estão descritas em [Organização dos dados e resultados experimentais](data-organization.md).
