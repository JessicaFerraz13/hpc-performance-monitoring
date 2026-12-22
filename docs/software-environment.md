# Ambiente de software

Este documento descreve as ferramentas, os compiladores, as bibliotecas e os ambientes de software utilizados no projeto `hpc-performance-monitoring`, bem como os procedimentos realizados durante sua configuração, instalação e validação.

As orientações e ressalvas para a reprodução dos ambientes estão apresentadas na seção [Reprodução dos ambientes](#reprodução-dos-ambientes).

As características da infraestrutura computacional e os procedimentos de acesso ao *cluster* estão documentados em [Ambiente computacional — *cluster* Tuco-Tuco](cluster.md).

## Visão geral

O ambiente de software foi configurado utilizando o Spack para o gerenciamento dos *benchmarks* e de suas dependências. O processamento dos resultados e a automação dos experimentos utilizam scripts Bash e Python.

| Componente           | Versão      | Finalidade                          |
| -------------------- | ----------- | ----------------------------------- |
| Spack                | 1.3.0.dev0  | Gerenciamento de pacotes e dependências          |
| GCC                  | 12.1.0      | Compilação C, C++ e Fortran         |
| Open MPI             | 4.1.8       | Comunicação entre processos MPI     |
| OpenBLAS             | 0.3.34      | Operações de álgebra linear         |
| HPL                  | 2.3         | Avaliação do desempenho computacional |
| OSU Micro-Benchmarks | 7.5.3       | Avaliação da comunicação MPI        |
| Bash                 | 4.2.46      | Scripts de execução                 |
| Python               | 3.6.8       | Automação e processamento de dados  |
| NumPy                | 1.19.5      | Processamento numérico              |
| Matplotlib           | 3.3.4       | Geração de gráficos                 |
| Git                  | 1.8.3.1     | Controle de versão                  |

## Gerenciamento de pacotes com Spack

O [Spack](https://spack.io/) é um gerenciador de pacotes voltado à instalação e configuração de software científico em ambientes de computação de alto desempenho. Permite controlar versões, compiladores, variantes e dependências, possibilitando a coexistência de diferentes configurações de um mesmo software.

### Instalação e configuração

O Spack foi instalado no diretório pessoal do usuário (`~/spack/`), sem necessidade de privilégios administrativos ou alterações nos pacotes do sistema.

Como o diretório `/home` é compartilhado entre os nós do *cluster*, os softwares instalados pelo Spack podem ser acessados tanto pelo nó de acesso quanto pelos nós computacionais.

**Instalação do Spack:**

```bash
cd ~
git clone https://github.com/spack/spack.git
```

**Carregamento na sessão Bash:**

```bash
source ~/spack/share/spack/setup-env.sh
```

O comando `source` configura a sessão atual do terminal, disponibilizando os comandos do Spack. Deve ser executado em novas sessões caso o carregamento automático não esteja configurado.

**Verificação da versão:**

```bash
spack --version
```

### Compiladores

O Spack permite utilizar compiladores previamente instalados no sistema.

**Identificar e registrar os compiladores disponíveis:**

```bash
spack compiler find
```

**Consultar os compiladores registrados no Spack:**

```bash
spack compiler list
```

Entre as versões disponíveis no *cluster*, foi selecionado o GCC 12.1.0 para a compilação dos *benchmarks* e de suas dependências.

### Especificações de pacotes

O Spack utiliza especificações (*specs*) para descrever as características desejadas de uma instalação, incluindo versões, compiladores, variantes e dependências.

A tabela a seguir apresenta exemplos de sintaxe utilizados na configuração dos pacotes do projeto.

| Sintaxe              | Finalidade                        |
| -------------------- | --------------------------------- |
| `hpl`                | Selecionar um pacote              |
| `hpl@2.3`            | Especificar uma versão            |
| `%gcc@=12.1.0`       | Selecionar exatamente a versão do GCC |
| `+fortran`           | Habilitar uma variante            |
| `~openmp`            | Desabilitar uma variante          |
| `threads=none`       | Definir o valor de uma variante   |
| `^openmpi@4.1.8`     | Especificar uma dependência       |
| `^/usptl2x`          | Selecionar uma dependência por *hash* |
| `target=x86_64_v3`   | Definir o alvo de compilação      |

O processo de resolução dessas especificações é denominado concretização. O Spack utiliza o resolvedor Clingo para determinar uma configuração compatível entre os pacotes e suas dependências.

O Clingo foi disponibilizado automaticamente pelo Spack, por meio de um binário pré-compilado durante a preparação inicial do ambiente.

### Ambientes do projeto

Foram configurados dois ambientes Spack independentes, armazenados diretamente no diretório do projeto:

```text
benchmarks/
├── spack-env/
│   ├── spack.yaml
│   └── spack.lock
└── spack-env-osu/
    ├── spack.yaml
    └── spack.lock
```

| Ambiente        | Finalidade                       |
| --------------- | -------------------------------- |
| `spack-env/`     | Instalação e execução do HPL     |
| `spack-env-osu/` | Instalação e execução do OSU     |

Cada ambiente é definido por dois arquivos principais:

- `spack.yaml`: registra os pacotes solicitados, as versões, as variantes e as restrições de configuração.
- `spack.lock`: registra as especificações concretizadas, incluindo versões, compiladores, arquitetura, dependências e *hashes*.

Ambos os arquivos são versionados no repositório do projeto.

Os ambientes utilizam o recurso de *view* do Spack, que reúne referências aos arquivos dos pacotes instalados, facilitando o acesso aos executáveis e às bibliotecas sem duplicar integralmente as instalações.

Embora possuam especificações e ativações independentes, os ambientes podem compartilhar instalações compatíveis. No projeto, o HPL e o OSU reutilizam a mesma instalação do Open MPI.

### Comandos de gerenciamento

| Comando                 | Finalidade                          |
| ----------------------- | ----------------------------------- |
| `spack list hpl`        | Procurar um pacote no catálogo      |
| `spack info hpl`        | Consultar informações sobre o pacote |
| `spack spec hpl`        | Resolver e exibir uma especificação |
| `spack env status`      | Consultar o ambiente ativo          |
| `spack find`            | Listar os pacotes instalados        |
| `spack find -d`         | Exibir a árvore de dependências     |
| `spack find -lv`        | Exibir *hashes* e configurações dos pacotes |
| `spack location -i hpl` | Localizar o diretório de instalação |
| `spack add`             | Adicionar uma especificação ao ambiente |
| `spack concretize`      | Resolver as dependências do ambiente |
| `spack install -j 2`    | Instalar os pacotes do ambiente     |
| `spack env deactivate`  | Desativar o ambiente atual          |

A desativação de um ambiente não remove os pacotes instalados.

## Ambiente HPL

O ambiente de software destinado ao High Performance Linpack (HPL) está localizado em `benchmarks/spack-env/`.

### Configuração e dependências

O HPL foi instalado utilizando o GCC 12.1.0, o Open MPI para comunicação entre processos paralelos e o OpenBLAS para as operações de álgebra linear.

| Componente  | Versão | *Hash* Spack | Finalidade                         |
| ----------- | ------ | ---------- | ---------------------------------- |
| HPL         | 2.3    | `ed2d6ql`  | *Benchmark* computacional            |
| Open MPI    | 4.1.8  | `usptl2x`  | Comunicação entre processos MPI    |
| OpenBLAS    | 0.3.34 | `b7x3ug6`  | Operações de álgebra linear        |
| GCC         | 12.1.0 | `f6y7ikx`  | Compilação                         |
| GCC Runtime | 12.1.0 | `tvfakjc`  | Bibliotecas de suporte à execução  |
| glibc       | 2.17   | `vwvaikt`  | Biblioteca padrão C do sistema    |

A configuração concretizada utiliza o alvo de compilação `x86_64_v3`, compatível com os processadores dos nós computacionais utilizados nos experimentos.

As principais opções de instalação foram:

| Pacote   | Opção          | Finalidade                              |
| -------- | -------------- | --------------------------------------- |
| HPL      | `~openmp`      | Desabilitar o suporte ao OpenMP         |
| OpenBLAS | `threads=none` | Utilizar a biblioteca sem paralelismo interno |

As opções de configuração do Open MPI estão descritas na seção [Comunicação MPI](#comunicação-mpi).

A desativação do OpenMP e do paralelismo interno do OpenBLAS permite concentrar o paralelismo dos experimentos nos processos MPI, facilitando o controle da distribuição dos recursos computacionais.

### Criação e instalação do ambiente

A criação e a instalação do ambiente foram realizadas conforme os procedimentos apresentados a seguir.

**Criação do ambiente:**

```bash
cd ~/hpc-performance-monitoring

spack env create --dir benchmarks/spack-env

spack env activate -p ./benchmarks/spack-env
```

**Especificação dos pacotes e dependências:**

```bash
spack add "hpl@2.3~openmp %gcc@=12.1.0 \
    ^openblas@0.3.34 threads=none \
    ^openmpi@4.1.8+internal-pmix+internal-hwloc+internal-libevent \
    fabrics=auto schedulers=auto"
```

**Concretização e instalação:**

```bash
spack concretize

spack install -j 2
```

A concretização definiu as versões e configurações das dependências, registrando-as no arquivo `spack.lock`. A instalação foi realizada no nó de acesso, com paralelismo de compilação limitado a dois trabalhos (`-j 2`).

A configuração está preservada nos seguintes arquivos:

- [`spack.yaml`](../benchmarks/spack-env/spack.yaml)
- [`spack.lock`](../benchmarks/spack-env/spack.lock)

### Ativação do ambiente e localização dos executáveis

Para utilizar o ambiente HPL já configurado, a partir do diretório principal do projeto:

```bash
source ~/spack/share/spack/setup-env.sh

spack env activate -p ./benchmarks/spack-env
```

**Verificar o ambiente ativo:**

```bash
spack env status
```

**Consultar os pacotes instalados e suas configurações:**

```bash
spack find -lv
```

Com a ativação do ambiente, os executáveis disponibilizados pela *view* podem ser acessados diretamente pelo terminal.

**Localizar os executáveis:**

```bash
command -v xhpl
command -v mpirun
```

A estrutura da *view* disponibiliza os executáveis nos seguintes caminhos relativos ao projeto:

```text
benchmarks/spack-env/.spack-env/view/bin/xhpl
benchmarks/spack-env/.spack-env/view/bin/mpirun
```

### Validação da instalação

A instalação foi verificada quanto à disponibilidade dos executáveis, à versão do Open MPI e à vinculação das bibliotecas dinâmicas.

**Consultar a versão do Open MPI:**

```bash
mpirun --version
```

**Verificar as bibliotecas vinculadas ao HPL:**

```bash
ldd "$(command -v xhpl)"
```

A verificação confirmou a vinculação do executável `xhpl` às bibliotecas `libmpi.so.40` e `libopenblas.so.0`, correspondentes às instalações previstas do Open MPI e do OpenBLAS, sem dependências dinâmicas não localizadas.

A validação funcional do *benchmark* foi realizada posteriormente nos nós computacionais.

Os procedimentos de configuração e execução inicial do HPL estão descritos em [HPL — Configuração e execução preliminar](hpl-preliminary.md).

**Desativar o ambiente:**

```bash
spack env deactivate
```

## Ambiente OSU Micro-Benchmarks

O ambiente de software destinado ao OSU Micro-Benchmarks está localizado em `benchmarks/spack-env-osu/`.

### Configuração e dependências

O OSU Micro-Benchmarks foi instalado em um ambiente separado, reutilizando a instalação do Open MPI previamente configurada para o HPL. Essa organização permite gerenciar os *benchmarks* de forma independente, mantendo uma implementação MPI comum aos experimentos.

| Componente           | Versão | *Hash* Spack | Finalidade                        |
| -------------------- | ------ | ---------- | --------------------------------- |
| OSU Micro-Benchmarks | 7.5.3  | `qi2ujvs`  | *Benchmarks* de comunicação MPI    |
| Open MPI             | 4.1.8  | `usptl2x`  | Comunicação entre processos MPI   |
| GCC Runtime          | 12.1.0 | `tvfakjc`  | Bibliotecas de suporte à execução |
| glibc                | 2.17   | `vwvaikt`  | Biblioteca padrão C do sistema   |

A configuração concretizada utiliza o alvo de compilação `x86_64_v3`, compatível com os processadores dos nós computacionais utilizados nos experimentos.

As principais opções de instalação foram:

| Opção               | Finalidade                               |
| ------------------- | ---------------------------------------- |
| `~cuda`             | Desabilitar o suporte à tecnologia CUDA  |
| `~rocm`             | Desabilitar o suporte à tecnologia ROCm  |
| `~papi`             | Desabilitar o suporte aos contadores de desempenho do PAPI |
| `~graphing`         | Desabilitar a geração integrada de gráficos |

A configuração foi direcionada à avaliação da comunicação MPI utilizando os processadores e as redes de interconexão disponíveis no *cluster*, sem suporte à comunicação envolvendo aceleradores gráficos.

### Criação e instalação do ambiente

A criação e a instalação do ambiente foram realizadas conforme os procedimentos apresentados a seguir.

A criação do ambiente OSU foi realizada após a instalação do Open MPI no ambiente HPL, permitindo a reutilização dessa dependência.

**Criação do ambiente:**

```bash
cd ~/hpc-performance-monitoring

spack env create --dir benchmarks/spack-env-osu

spack env activate -p ./benchmarks/spack-env-osu
```

**Especificação do pacote e da dependência MPI:**

```bash
spack add "osu-micro-benchmarks@=7.5.3~cuda~graphing~papi~rocm \
    target=x86_64_v3 \
    ^/usptl2xdzgktn2srvgwsoq2d3ivoqkv2"
```

O *hash* completo identifica a configuração concretizada do Open MPI utilizada pelo HPL, garantindo a seleção da mesma instalação como dependência do ambiente OSU.

No arquivo `spack.yaml`, foi habilitada a opção `reuse: true`, permitindo que o concretizador reutilize configurações compatíveis já disponíveis.

**Concretização e instalação:**

```bash
spack concretize

spack install -j 2
```

A concretização definiu as versões e configurações das dependências, registrando-as no arquivo `spack.lock`. A instalação foi realizada no nó de acesso, com paralelismo de compilação limitado a dois trabalhos (`-j 2`).

A configuração está preservada nos seguintes arquivos:

- [`spack.yaml`](../benchmarks/spack-env-osu/spack.yaml)
- [`spack.lock`](../benchmarks/spack-env-osu/spack.lock)

### Ativação do ambiente e localização dos executáveis

A partir do diretório principal do projeto:

```bash
source ~/spack/share/spack/setup-env.sh

spack env activate -p ./benchmarks/spack-env-osu
```

**Verificar o ambiente ativo:**

```bash
spack env status
```

**Consultar os pacotes instalados e suas configurações:**

```bash
spack find -lv
```

Diferentemente do HPL, os executáveis do OSU utilizados no projeto estão armazenados em um subdiretório `libexec/` da instalação do pacote.

**Localizar o diretório de instalação:**

```bash
OSU_DIR=$(spack location -i osu-micro-benchmarks)

echo "$OSU_DIR"
```

**Definir o diretório dos *benchmarks* ponto a ponto:**

```bash
OSU_BIN="$OSU_DIR/libexec/osu-micro-benchmarks/mpi/pt2pt"
```

**Verificar os executáveis utilizados:**

```bash
ls -lh "$OSU_BIN/osu_latency" "$OSU_BIN/osu_bw"
```

| Executável    | Finalidade                                      |
| ------------- | ----------------------------------------------- |
| `osu_latency` | Medição da latência de comunicação ponto a ponto |
| `osu_bw`      | Medição da largura de banda de comunicação ponto a ponto |

A localização dos executáveis por meio do Spack evita a necessidade de utilizar caminhos absolutos específicos de uma instalação.

### Validação da instalação

A instalação foi verificada quanto à disponibilidade dos executáveis e à vinculação das bibliotecas dinâmicas.

**Verificar as bibliotecas vinculadas:**

```bash
ldd "$OSU_BIN/osu_latency"

ldd "$OSU_BIN/osu_bw"
```

A verificação confirmou que ambos os executáveis estão vinculados à biblioteca `libmpi.so.40` da mesma instalação do Open MPI 4.1.8 utilizada pelo HPL, identificada pelo *hash* `usptl2x`.

Não foram identificadas dependências dinâmicas não localizadas.

A validação funcional dos *benchmarks* foi realizada nos nós computacionais. Os procedimentos de execução e os resultados experimentais estão descritos em [OSU Micro-Benchmarks — Configuração e execução preliminar](osu-preliminary.md).

**Desativar o ambiente:**

```bash
spack env deactivate
```

## Comunicação MPI

O projeto utiliza o Open MPI 4.1.8 como implementação do padrão MPI (Message Passing Interface), responsável pela comunicação entre processos paralelos dentro de um mesmo nó ou entre diferentes nós computacionais.

Os ambientes HPL e OSU compartilham a mesma instalação do Open MPI, identificada pelo *hash* `usptl2x`.

### Configuração da instalação

O Open MPI foi instalado por meio do Spack com as seguintes opções:

| Opção                | Finalidade |
| -------------------- | ---------- |
| `fabrics=auto`       | Detecção automática dos recursos de comunicação durante a configuração da instalação |
| `schedulers=auto`    | Detecção automática do suporte a escalonadores durante a configuração da instalação |
| `+internal-pmix`     | Utilização do PMIx interno para gerenciamento de processos paralelos |
| `+internal-hwloc`    | Utilização do hwloc interno para identificação da topologia de hardware e afinidade dos processos |
| `+internal-libevent` | Utilização do libevent interno para tratamento de eventos |

Com um dos ambientes Spack do projeto ativo, é possível consultar as características da instalação.

**Consultar a versão, a configuração de compilação e as dependências:**

```bash
mpirun --version
ompi_info --config
spack find -d openmpi
```

### Componentes de comunicação

O Open MPI possui uma arquitetura modular denominada MCA (Modular Component Architecture), que permite selecionar diferentes componentes para implementar suas funcionalidades.

Na comunicação ponto a ponto, destacam-se duas camadas da arquitetura MCA:

- PML (Point-to-point Messaging Layer): implementa as operações de comunicação ponto a ponto do MPI.
- BTL (Byte Transfer Layer): disponibiliza mecanismos de transporte de dados, como memória compartilhada e comunicação por TCP.

O Open MPI pode utilizar diferentes componentes PML, associados a diferentes mecanismos de transporte. No ambiente de software configurado para o projeto, o PML `ob1` pode utilizar os seguintes componentes BTL:

| Componente | Mecanismo de comunicação |
| ---------- | ------------------------ |
| `self`     | Comunicação do processo consigo mesmo |
| `vader`    | Comunicação por memória compartilhada entre processos de um mesmo nó |
| `tcp`      | Comunicação por TCP, utilizada entre diferentes nós computacionais |

**Consultar os componentes de comunicação disponíveis:**

```bash
ompi_info --param pml all
ompi_info --param btl all
```

### Comunicação entre os nós

O componente BTL `tcp` permite utilizar tanto a rede Ethernet quanto a rede InfiniBand por meio do IPoIB (IP over InfiniBand).

A instalação realizada não disponibiliza os componentes `ucx` e `openib` para comunicação nativa InfiniBand, limitando a utilização dessa rede ao transporte TCP sobre IPoIB.

Optou-se por manter essa configuração ao longo do desenvolvimento do projeto, uma vez que a adoção de mecanismos de comunicação nativa InfiniBand exigiria alterações nas dependências e a repetição dos experimentos já realizados. Essa decisão permitiu preservar a consistência das condições experimentais e a comparabilidade dos resultados.

A utilização de mecanismos de comunicação nativa InfiniBand foi investigada posteriormente em um ambiente independente, com o objetivo de avaliar seu impacto no desempenho dos *benchmarks*.

A interface de rede utilizada para o transporte TCP dos dados MPI pode ser selecionada por meio da variável de ambiente `OMPI_MCA_btl_tcp_if_include`.

**Selecionar a rede Ethernet:**

```bash
export OMPI_MCA_btl_tcp_if_include=bond0
```

**Selecionar a rede InfiniBand por meio do IPoIB:**

```bash
export OMPI_MCA_btl_tcp_if_include=ib0
```

Essa configuração restringe o transporte de dados do componente BTL `tcp` à interface selecionada, sem necessariamente restringir as mensagens de controle do Open MPI.

Ambas as interfaces foram avaliadas durante os testes do HPL. A partir dos resultados obtidos, foi selecionada a interface `ib0` para os experimentos de referência do HPL e os experimentos preliminares do OSU.

Os resultados da comparação entre as interfaces estão descritos em [HPL — Estabelecimento da referência de desempenho](hpl-baseline.md).

As características das redes de interconexão disponíveis no *cluster* estão descritas em [Ambiente computacional — *cluster* Tuco-Tuco](cluster.md).

### Integração com o Slurm

A instalação do Open MPI possui suporte à integração com o Slurm, permitindo a identificação dos recursos computacionais alocados e a inicialização dos processos MPI nesses recursos.

Na execução dos *benchmarks*, o Slurm é utilizado para solicitar e alocar os recursos computacionais, enquanto o `mpirun` é responsável pela inicialização, distribuição e vinculação dos processos MPI aos recursos disponíveis.

Essa abordagem considera as particularidades da configuração do Slurm no *cluster*, descritas em [Ambiente computacional — *cluster* Tuco-Tuco](cluster.md).

Os critérios de distribuição e afinidade dos processos MPI estão descritos em [Metodologia experimental](benchmark-methodology.md). Os parâmetros específicos de cada execução são apresentados nas respectivas documentações experimentais.

## Ambiente de processamento e análise de resultados

Os scripts de automação, extração, processamento e visualização dos resultados utilizam o interpretador Python disponibilizado pelo sistema e bibliotecas instaladas no espaço do usuário.

| Componente | Versão | Finalidade                         |
| ---------- | ------ | ---------------------------------- |
| Python     | 3.6.8  | Execução dos scripts               |
| NumPy      | 1.19.5 | Operações numéricas                |
| Matplotlib | 3.3.4  | Geração de gráficos                |

O interpretador Python utilizado está localizado em `/usr/bin/python3`.

As versões das bibliotecas foram selecionadas considerando a compatibilidade com a versão do Python disponível no *cluster*.

### Instalação das dependências

As bibliotecas foram instaladas no espaço do usuário, sem necessidade de privilégios administrativos, utilizando o gerenciador de pacotes `pip`.

```bash
python3 -m pip install --user \
    numpy==1.19.5 \
    matplotlib==3.3.4
```

A instalação dessas bibliotecas é independente dos ambientes Spack utilizados pelo HPL e pelo OSU.

### Verificação do ambiente

**Localizar o interpretador Python:**

```bash
command -v python3
```

**Consultar a versão do Python:**

```bash
python3 --version
```

**Consultar as versões das bibliotecas:**

```bash
python3 -c 'import numpy; print("NumPy:", numpy.__version__)'

python3 -c 'import matplotlib; print("Matplotlib:", matplotlib.__version__)'
```

### Geração de gráficos

Os scripts de visualização utilizam o *backend* `Agg` do Matplotlib, que permite gerar imagens sem depender de uma interface gráfica.

Essa configuração é adequada à execução remota em ambientes HPC, permitindo salvar os gráficos diretamente em arquivos PNG.

### Execução dos scripts

Os scripts de automação, processamento e visualização dos resultados utilizam o interpretador Python do sistema e as bibliotecas instaladas no espaço do usuário, sem necessidade de ativação dos ambientes Spack.

Essa separação permite manter o ambiente de processamento independente dos ambientes de execução dos *benchmarks*.

Os procedimentos de automação e processamento estão descritos em [HPL — Automação das rodadas experimentais](hpl-automation.md).

## Reprodução dos ambientes

### Requisitos

A reprodução dos ambientes deve considerar os seguintes componentes e características:

| Componente           | Configuração |
| -------------------- | ------------ |
| Sistema operacional  | CentOS Linux 7 |
| Arquitetura          | `x86_64` |
| Alvo de compilação   | `x86_64_v3` |
| Compilador           | GCC 12.1.0 |
| glibc                | 2.17 |
| Spack                | 1.3.0.dev0 |
| Python               | 3.6.8 |

A reprodução dos ambientes deve considerar, além das versões apresentadas, a disponibilidade dos compiladores externos, a compatibilidade das bibliotecas do sistema e as características da infraestrutura computacional.

Os arquivos `spack.yaml` e `spack.lock` preservam as especificações e as configurações concretizadas dos ambientes, mas não garantem, isoladamente, sua reprodução integral em sistemas diferentes.

Para reproduzir os ambientes existentes, devem ser utilizados os arquivos de configuração versionados no repositório do projeto. Com o respectivo ambiente Spack ativo, a instalação dos pacotes deve ser realizada por meio do comando `spack install -j 2`, preservando as especificações registradas no arquivo `spack.lock` e evitando uma nova concretização.

Recomenda-se reproduzir inicialmente o ambiente HPL e, posteriormente, o ambiente OSU, considerando o compartilhamento da instalação do Open MPI.

Os comandos de criação, concretização e instalação apresentados nas seções anteriores registram os procedimentos realizados durante a configuração inicial dos ambientes e não devem ser executados indiscriminadamente sobre os ambientes de referência já configurados.

### Preservação das configurações de referência

Os ambientes utilizados nos experimentos de referência devem ser preservados para permitir a comparação dos resultados ao longo do desenvolvimento do projeto.

Alterações nas versões dos *benchmarks*, compiladores, bibliotecas, variantes de instalação ou mecanismos de comunicação podem influenciar o desempenho observado.

Por esse motivo, recomenda-se:

- Não reconcretizar os ambientes de referência desnecessariamente.
- Não atualizar suas dependências sem avaliar os impactos.
- Utilizar ambientes independentes para testar novas configurações.
- Versionar os arquivos de configuração dos ambientes.
- Registrar as configurações de software associadas às medições.

Uma alteração relevante no ambiente de software pode exigir o estabelecimento de um novo *baseline*.

Os procedimentos apresentados constituem uma referência para a reprodução dos ambientes. A reinstalação integral em uma nova infraestrutura ainda não foi validada.