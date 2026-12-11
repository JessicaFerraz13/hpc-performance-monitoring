#!/bin/bash

#SBATCH --job-name=hpl
#SBATCH --partition=all
#SBATCH --overcommit
#SBATCH --exclusive
#SBATCH --time=00:10:00
#SBATCH --output=data/raw/hpl/reproduction/hpl-%j.out
#SBATCH --error=data/raw/hpl/reproduction/hpl-%j.err

set -e

# Verificar se o script esta sendo executado pelo Slurm
if [[ -z "${SLURM_JOB_ID:-}" ]]; then
    echo "Erro: execute este script utilizando sbatch." >&2
    exit 1
fi

# Definir os caminhos do projeto
PROJECT_DIR="$HOME/hpc-performance-monitoring"
CONFIG_DIR="$PROJECT_DIR/benchmarks/hpl/configs/reference"
SPACK_ENV="$PROJECT_DIR/benchmarks/spack-env"
VIEW="$SPACK_ENV/.spack-env/view"

# Identificar os recursos solicitados
NODES="$SLURM_JOB_NUM_NODES"
TASKS="$SLURM_NTASKS"
TASKS_PER_NODE=16

# Verificar a quantidade de processos
if [[ "$TASKS" -ne $((NODES * TASKS_PER_NODE)) ]]; then
    echo "Erro: sao necessarios 16 processos MPI por no." >&2
    exit 1
fi

# Selecionar o arquivo de configuracao
case "$NODES" in
    1) CONFIG="$CONFIG_DIR/hpl-1-no.dat" ;;
    2) CONFIG="$CONFIG_DIR/hpl-2-nos.dat" ;;
    3) CONFIG="$CONFIG_DIR/hpl-3-nos.dat" ;;
    4) CONFIG="$CONFIG_DIR/hpl-4-nos.dat" ;;
    *)
        echo "Erro: quantidade de nos invalida." >&2
        exit 1
        ;;
esac

CONFIG="${1:-$CONFIG}"

# Verificar se a configuracao existe e possui conteudo
if [[ ! -f "$CONFIG" ]]; then
    echo "Erro: arquivo de configuracao nao encontrado: $CONFIG" >&2
    exit 1
fi

if [[ ! -s "$CONFIG" ]]; then
    echo "Erro: arquivo de configuracao vazio: $CONFIG" >&2
    exit 1
fi

# Verificar e disponibilizar os executaveis do ambiente Spack
if [[ ! -x "$VIEW/bin/xhpl" || ! -x "$VIEW/bin/mpirun" ]]; then
    echo "Erro: executaveis do ambiente Spack indisponiveis." >&2
    exit 1
fi

# Configurar o ambiente de execucao
export PATH="$VIEW/bin:$PATH"
export LC_ALL=C
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1

# Padronizar a comunicacao MPI conforme o baseline
export OMPI_MCA_btl_tcp_if_include=ib0
unset OMPI_MCA_btl_tcp_if_exclude
unset OMPI_MCA_oob_tcp_if_include
unset OMPI_MCA_oob_tcp_if_exclude

# Criar diretorio de trabalho exclusivo para o job
WORK_DIR=$(mktemp -d "$PROJECT_DIR/benchmarks/hpl/.run-${SLURM_JOB_ID}-XXXXXX")

# Remover o diretorio temporario ao finalizar
trap 'rm -f -- "$WORK_DIR/HPL.dat"; rmdir -- "$WORK_DIR"' EXIT

# Preparar o arquivo de entrada do HPL
cp "$CONFIG" "$WORK_DIR/HPL.dat"
cd "$WORK_DIR"

# Registrar informacoes da execucao
echo "========================================"
echo "HPL - Monitoramento de desempenho"
echo "========================================"

echo "Data inicial: $(date -u +%FT%TZ)"
echo "JobID: $SLURM_JOB_ID"
echo "Nos: $SLURM_JOB_NODELIST"
echo "Quantidade de nos: $NODES"
echo "Processos MPI: $TASKS"
echo "Processos por no: $TASKS_PER_NODE"
echo "Nome do job: $SLURM_JOB_NAME"
echo "Interface BTL TCP include: ${OMPI_MCA_btl_tcp_if_include:-auto}"
echo "Interface BTL TCP exclude: ${OMPI_MCA_btl_tcp_if_exclude:-default}"
echo "Interface OOB TCP include: ${OMPI_MCA_oob_tcp_if_include:-auto}"
echo "Threads OpenMP: $OMP_NUM_THREADS"
echo "Threads OpenBLAS: $OPENBLAS_NUM_THREADS"
echo "Configuracao: $CONFIG"
echo "Executavel HPL: $(readlink -f "$VIEW/bin/xhpl")"

mpirun --version

echo "Checksum do ambiente Spack:"
sha256sum "$SPACK_ENV/spack.lock"

echo "Checksum da configuracao HPL:"
sha256sum HPL.dat

echo "Configuracao utilizada:"
cat HPL.dat

# Executar o benchmark e verificar o codigo de retorno
if mpirun -np "$TASKS" \
          --nooversubscribe \
          --map-by "ppr:${TASKS_PER_NODE}:node" \
          --bind-to core \
          --display-allocation \
          --report-bindings \
          "$VIEW/bin/xhpl"; then

    echo "Data final: $(date -u +%FT%TZ)"

else
    STATUS=$?

    echo "Data final: $(date -u +%FT%TZ)"
    echo "Erro: mpirun terminou com codigo $STATUS." >&2

    exit "$STATUS"
fi
