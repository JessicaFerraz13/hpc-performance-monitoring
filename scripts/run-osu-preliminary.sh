#!/bin/bash
#SBATCH --job-name=osu-preliminary
#SBATCH --partition=all
#SBATCH --nodes=2
#SBATCH --ntasks=2
#SBATCH --ntasks-per-node=1
#SBATCH --cpus-per-task=1
#SBATCH --exclusive
#SBATCH --time=00:10:00
#SBATCH --output=data/raw/osu/preliminary/osu-%j.out
#SBATCH --error=data/raw/osu/preliminary/osu-%j.err

set -euo pipefail

cd "$SLURM_SUBMIT_DIR"

ENV="$PWD/benchmarks/spack-env-osu"
VIEW="$ENV/.spack-env/view"

OSU_BIN="$VIEW/libexec/osu-micro-benchmarks/mpi/pt2pt"

export PATH="$VIEW/bin:$PATH"
export LC_ALL=C

export OMPI_MCA_btl_tcp_if_include=ib0

unset OMPI_MCA_btl_tcp_if_exclude
unset OMPI_MCA_oob_tcp_if_include
unset OMPI_MCA_oob_tcp_if_exclude

echo "Data inicial: $(date -u +%FT%TZ)"
echo "Job ID: $SLURM_JOB_ID"
echo "Nos: $SLURM_JOB_NODELIST"
echo "Quantidade de nos: $SLURM_JOB_NUM_NODES"
echo "Processos MPI: $SLURM_NTASKS"
echo "Interface TCP: $OMPI_MCA_btl_tcp_if_include"

echo "Executavel latency:"
readlink -f "$OSU_BIN/osu_latency"

echo "Executavel bandwidth:"
readlink -f "$OSU_BIN/osu_bw"

echo "Versao MPI:"
mpirun --version

echo "Checksum spack.lock:"
sha256sum "$ENV/spack.lock"

MPI_ARGS=(
    -np 2
    --nooversubscribe
    --map-by ppr:1:node
    --bind-to core
    --display-map
    --report-bindings
    --mca pml ob1
    --mca btl self,tcp
)

echo
echo "=== LATENCY ==="

mpirun "${MPI_ARGS[@]}" \
    "$OSU_BIN/osu_latency" \
    -m 1:1048576:2 \
    -i 8192:1000:100 \
    -x 20

echo
echo "=== BANDWIDTH ==="

mpirun "${MPI_ARGS[@]}" \
    "$OSU_BIN/osu_bw" \
    -m 1:1048576:2 \
    -i 8192:100:20 \
    -x 20 \
    -W 64

echo
echo "Data final: $(date -u +%FT%TZ)"
echo "Execucao concluida."
