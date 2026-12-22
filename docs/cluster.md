# Ambiente computacional — *cluster* Tuco-Tuco

Este documento descreve a arquitetura do *cluster* Tuco-Tuco, do Centro de Ciências Computacionais (C3) da Universidade Federal do Rio Grande - FURG, os procedimentos básicos de acesso e utilização do Slurm e as particularidades do ambiente relevantes para o projeto `hpc-performance-monitoring`.

As características apresentadas correspondem ao ambiente observado durante o desenvolvimento do projeto. Os estados dos nós e as configurações do sistema podem mudar, devendo ser consultados antes de novas execuções.

As ferramentas, os compiladores, as bibliotecas e os ambientes de software utilizados no projeto estão descritos em [Ambiente de software](software-environment.md).

## Arquitetura do *cluster*

O *cluster* possui um nó de acesso (`c3cluster`) e quatro nós de cálculo (`n001`, `n002`, `n003` e `n004`). O nó de acesso é utilizado para gerenciamento de arquivos, preparação do ambiente de software, submissão de tarefas e processamento dos resultados. Os *benchmarks* devem ser executados nos nós de cálculo, mediante alocação de recursos pelo Slurm.

<p align="center">
  <img src="images/cluster-architecture.png"
       alt="Arquitetura funcional do cluster Tuco-Tuco"
       width="500">
</p>

Representação funcional simplificada; não descreve a topologia física das redes.

### Hardware e sistema operacional

| Característica     | Configuração por nó (`n002`, `n003` e `n004`)             |
| ------------------- | ------------------------------------------------------------------ |
| Processador         | Intel Xeon E5-2640 v3                                              |
| Arquitetura         | x86-64                                                             |
| Frequência nominal | 2,60 GHz                                                           |
| *Sockets*             | 2                                                                  |
| Núcleos físicos   | 8 por *socket*; 16 por nó                                           |
| CPUs lógicas       | 32 por nó                                                         |
| Domínios NUMA      | 2                                                                  |
| Memória RAM        | 64 GB documentados; aproximadamente 62 GiB reconhecidos pelo Linux |
| Sistema operacional | CentOS Linux 7                                                     |
| *Kernel*              | `3.10.0-514.el7.x86_64`                                          |
| Interfaces de rede  | Ethernet e InfiniBand                                              |

A caracterização do hardware e do sistema operacional confirmou a homogeneidade das configurações dos nós `n002`, `n003` e `n004` quanto às características apresentadas. Segundo a documentação do *cluster*, o nó `n001` possui a mesma configuração de hardware, embora não tenha sido possível verificar suas características diretamente devido à sua indisponibilidade.

Os 32 processadores lógicos de cada nó correspondem a 16 núcleos físicos com duas *threads* de hardware por núcleo (SMT). A distribuição dos núcleos entre *sockets* e domínios NUMA é relevante para a afinidade dos processos e o desempenho do acesso à memória.

### Redes de interconexão

Foram identificadas duas redes de interconexão no nó de acesso e nos nós de cálculo examinados (`n002`, `n003` e `n004`).

| Característica             | Ethernet         | InfiniBand        |
| --------------------------- | ---------------- | ----------------- |
| Tecnologia                  | Gigabit Ethernet | 4X FDR InfiniBand |
| Taxa nominal do enlace      | 1 Gbps           | 56 Gbps           |
| Interface IP                | `bond0`        | `ib0` (IPoIB)   |
| MTU da interface IP         | 1500 bytes       | 65520 bytes       |
| Dispositivo RDMA            | —               | `mlx4_0`        |
| Dispositivo de acesso Verbs | —               | `uverbs0`       |
| MTU nativa InfiniBand ativa | —               | 4096 bytes        |

A interface `bond0` utiliza o modo de *bonding active-backup*, destinado à tolerância a falhas, sem agregação de largura de banda. Durante a caracterização, foi identificado apenas um enlace Ethernet operacional associado ao `bond0` em cada máquina examinada.

A infraestrutura InfiniBand disponibiliza tanto comunicação IP sobre InfiniBand (IPoIB), por meio da interface `ib0`, quanto mecanismos de acesso nativo por meio da infraestrutura Verbs/RDMA.

As taxas apresentadas correspondem às velocidades nominais dos enlaces, não à largura de banda efetivamente obtida pelas aplicações.

A caracterização das redes foi realizada nos nós computacionais disponíveis. O nó `n001` não pôde ser examinado por se encontrar indisponível no momento da caracterização.

#### Transporte utilizado nos experimentos

O Open MPI 4.1.8 instalado por meio do Spack foi configurado com a opção `fabrics=auto`, sem a inclusão explícita do suporte ao UCX. A instalação resultante não disponibilizou componentes de transporte nativo InfiniBand, razão pela qual a comunicação MPI entre os nós nos experimentos de referência do HPL e nos experimentos preliminares do OSU foi realizada utilizando TCP sobre IPoIB, por meio da interface `ib0`.

Optou-se por preservar o ambiente de software validado, mantendo a consistência das condições experimentais e a comparabilidade das medições com o *baseline* estabelecido.

Posteriormente, foi configurado um ambiente de software independente com suporte ao UCX, no qual foram realizadas avaliações complementares de desempenho utilizando comunicação nativa InfiniBand. A incorporação desse suporte ao ambiente de software do projeto constitui uma possibilidade de trabalho futuro.

Consulte [HPL — Estabelecimento da referência de desempenho](hpl-baseline.md) e [OSU Micro-Benchmarks — Configuração e execução preliminar](osu-preliminary.md) para conhecer as condições experimentais adotadas e os resultados das comparações entre os mecanismos de comunicação avaliados.

### Armazenamento compartilhado

O ambiente dispõe de armazenamento compartilhado: o sistema de arquivos `/home` reside no nó de acesso e é montado nos nós de cálculo, conforme a [documentação institucional do *cluster* Tuco-Tuco](https://tuco-tuco.gitlab.io/).

Isso permite acessar os executáveis, as configurações e os resultados experimentais a partir das diferentes máquinas, sem copiar os arquivos individualmente para cada nó.

## Acesso ao ambiente

O acesso requer uma conta autorizada no *cluster*, conexão à rede interna da FURG ou à VPN do C3 e um cliente SSH. O fluxo utilizado no projeto foi:

```text
Computador local → VPN institucional → rede interna → SSH → c3cluster
```

1. Conectar à VPN institucional utilizando o perfil fornecido pelo C3 (foi utilizado OpenVPN Community Edition).
2. Estabelecer a conexão SSH com o nó de acesso, utilizando autenticação por chave criptográfica.
3. Confirmar o acesso ao ambiente remoto e ao diretório pessoal.

A configuração de acesso deve seguir a [documentação institucional do *cluster* Tuco-Tuco](https://tuco-tuco.gitlab.io/) e as orientações do administrador. Não são distribuídos neste repositório perfis VPN, chaves privadas, credenciais ou endereços internos.

### Configuração do cliente SSH

Para simplificar o acesso, pode-se configurar um *alias* no arquivo `~/.ssh/config` do computador local. Exemplo (substituir os valores pelos dados fornecidos pelo C3 e pelo caminho da chave local):

```sshconfig
Host tuco-tuco
    HostName HOST_FORNECIDO_PELO_C3
    User USUARIO_DO_CLUSTER
    IdentityFile ~/.ssh/id_ed25519
```

Com o *alias* configurado, executar no computador local:

```bash
ssh tuco-tuco
```

Após a conexão SSH, os comandos apresentados nesta documentação são executados no nó de acesso, salvo indicação contrária.

### Transferência de arquivos

O `scp` permite copiar arquivos entre o computador local e o *cluster*; o `rsync` permite sincronizar diretórios de maneira incremental. Os exemplos a seguir devem ser executados no computador local, considerando o *alias* SSH configurado anteriormente e as ferramentas instaladas.

**Enviar um arquivo local para o *cluster*:**

```bash
scp arquivo.txt tuco-tuco:~/
```

**Copiar os resultados do projeto para um diretório local:**

```bash
scp -r tuco-tuco:~/hpc-performance-monitoring/plots ./plots-cluster
```

**Simular a sincronização do diretório do projeto com uma cópia local:**

```bash
rsync -avh --dry-run --exclude=".spack-env/" --exclude=".git/" tuco-tuco:~/hpc-performance-monitoring/ ./hpc-performance-monitoring/
```

A sincronização incremental permite manter uma cópia local atualizada do projeto, transferindo apenas arquivos novos ou modificados. Os diretórios internos gerados pelo Spack e os metadados do Git são excluídos da transferência.

A opção `--dry-run` deve ser removida somente após a conferência da operação simulada. No Windows, o `rsync` precisa estar disponível no ambiente local. Antes da sincronização, deve-se verificar se existem alterações locais ainda não enviadas ao *cluster*, evitando sua sobrescrita inadvertida.

## Gerenciamento de recursos com Slurm

O Slurm gerencia as solicitações de recursos, o escalonamento e a execução das tarefas nos nós de cálculo. Um *job* submetido ao escalonador recebe um identificador (JobID) e pode permanecer na fila até que os recursos solicitados estejam disponíveis.

### Configuração observada

| Componente                         | Configuração                         |
| ---------------------------------- | -------------------------------------- |
| Versão do Slurm                   | 20.11.9                            |
| Controlador                        | `c3cluster`                          |
| Partição padrão                 | `all`                                |
| Nós da partição                 | `n001`, `n002`, `n003`, `n004` |
| Seleção de recursos              | `select/linear`                      |
| Compartilhamento normal entre *jobs* | `OverSubscribe=NO`                   |
| Contabilidade persistente          | Não habilitada                        |

### Consulta e acompanhamento

**Consultar partições e disponibilidade dos nós:**

```bash
sinfo
sinfo -N -l
sinfo -N -h -p all -o "%N %T"
sinfo -R
```

**Consultar os *jobs* do usuário:**

```bash
squeue -u "$USER"
```

**Consultar a configuração de um nó registrada no Slurm:**

```bash
scontrol show node n002
```

| Estado do nó             | Interpretação                                             |
| ------------------------- | ----------------------------------------------------------- |
| `idle`                  | Disponível para alocação                                 |
| `allocated` / `mixed` | Recursos ocupados total ou parcialmente                     |
| `completing`            | Finalizando uma tarefa                                      |
| `down` / `drain`      | Indisponível para novas alocações nas condições usuais |
| Sufixo `*`              | Nó sem resposta ao controlador                             |

Esses estados descrevem os nós, não as tarefas. A disponibilidade imediata não é requisito para submeter um *job*: recursos temporariamente ocupados podem ser liberados posteriormente, conforme as regras do escalonador.

### Consultas ao hardware

O hardware do nó de acesso não deve ser confundido com o dos nós de cálculo. Para consultar as características de um nó de cálculo, utilizar uma alocação leve pelo Slurm:

```bash
srun --mpi=none --partition=all --nodes=1 --ntasks=1 \
     --nodelist=n002 --time=00:02:00 \
     bash -c 'hostname; lscpu; free -h; uname -r; cat /etc/os-release; ip addr'
```

O exemplo solicita recursos no nó `n002` e pode permanecer na fila até que estejam disponíveis. A opção `--mpi=none` é utilizada porque a consulta às informações do sistema não requer a inicialização de uma aplicação MPI.

### Submissão e cancelamento de *jobs*

`sbatch` submete um script para execução não interativa. Exemplo mínimo de teste, a ser salvo como `teste-slurm.sh` em um diretório de trabalho do usuário:

```bash
#!/bin/bash
#SBATCH --job-name=teste-slurm
#SBATCH --partition=all
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --time=00:02:00
#SBATCH --output=slurm-%j.out
#SBATCH --error=slurm-%j.err

hostname
```

```bash
sbatch teste-slurm.sh
squeue -u "$USER"
```

O `%j` é substituído pelo JobID, permitindo identificar os registros de cada *job*. Para consultar ou cancelar um *job* próprio, utilizar o identificador retornado na submissão (substituir `1234` pelo JobID correto):

```bash
scontrol show job 1234
scancel 1234
```

O limite de tempo solicitado ao Slurm refere-se ao período de execução do *job*, não à espera na fila nem necessariamente ao tempo de resolução medido pelo *benchmark*. Os scripts específicos do projeto definem os recursos, a afinidade e os parâmetros adequados a cada experimento.

## Particularidades e limitações do ambiente

### Recursos registrados no Slurm e afinidade MPI

Durante a caracterização, o Slurm registrava apenas duas CPUs (`CPUTot=2`) e 1 MiB de memória (`RealMemory=1`) por nó, apesar de os nós examinados possuírem 16 núcleos físicos e aproximadamente 62 GiB de RAM reconhecidos pelo Linux. Solicitações convencionais de mais de duas tarefas por nó foram recusadas. Consultas à afinidade e aos mecanismos de controle de recursos indicaram que os processos examinados não estavam efetivamente limitados a esses valores.

A estratégia adotada para o HPL utiliza `--overcommit` na submissão ao Slurm e lançamento pelo Open MPI com um *rank* vinculado a cada núcleo físico. A opção flexibiliza a contabilização das tarefas pelo escalonador; ela não cria recursos físicos nem autoriza o uso de nós fora da alocação. O Open MPI é utilizado sem *oversubscription*, e a distribuição efetiva dos processos é verificada pelos registros de afinidade.

Esse procedimento foi validado na configuração observada e não deve ser aplicado indiscriminadamente a outros *clusters*. Se o cadastro dos recursos ou a política de utilização mudar, o procedimento de alocação deverá ser reavaliado.

### Integração MPI–Slurm

A configuração padrão do Slurm indicava `MpiDefault=pmix`, mas o *plugin* PMIx correspondente não estava disponível. A consulta abaixo listou apenas `pmi2` e `none`:

```bash
srun --mpi=list
```

Para consultas simples, utilizou-se `srun --mpi=none`. Nos experimentos do HPL e do OSU, os processos MPI foram iniciados por meio do `mpirun`, dentro das alocações de recursos realizadas pelo Slurm, utilizando a integração disponível na instalação do Open MPI. Essa estratégia não exige a alteração da configuração administrativa do escalonador.

### Histórico de *jobs*

A contabilidade persistente estava desabilitada (`AccountingStorageType=accounting_storage/none`). Portanto, o comando `sacct` não disponibilizava um histórico permanente dos *jobs*. O `scontrol show job` permite consultar *jobs* recentes enquanto seus registros permanecem disponíveis no controlador.

Por esse motivo, o projeto preserva os JobIDs, metadados, saídas e mensagens de diagnóstico em arquivos próprios. O histórico experimental não depende exclusivamente dos registros do Slurm.

## Cuidados de utilização

- Executar aplicações computacionalmente intensivas somente nos nós de cálculo alocados pelo Slurm.
- Utilizar o nó de acesso para submissão de *jobs*, preparação do ambiente e processamento leve de resultados.
- Respeitar as políticas de utilização e as orientações administrativas do *cluster*.
