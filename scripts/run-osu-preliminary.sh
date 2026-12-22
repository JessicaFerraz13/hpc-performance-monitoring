#!/bin/bash

#SBATCH --job-name=osu-preliminary
#SBATCH --nodes=2
#SBATCH --ntasks=2
#SBATCH --ntasks-per-node=1
#SBATCH --exclusive
#SBATCH --time=00:10:00
#SBATCH --output=osu-%j.out
#SBATCH --error=osu-%j.err

set -euo pipefail

OSU_BIN="$SLURM_SUBMIT_DIR/benchmarks/spack-env-osu/.spack-env/view/libexec/osu-micro-benchmarks/mpi/pt2pt"

export LC_ALL=C
export OMPI_MCA_btl_tcp_if_include=ib0

unset OMPI_MCA_btl_tcp_if_exclude
unset OMPI_MCA_oob_tcp_if_include
unset OMPI_MCA_oob_tcp_if_exclude

echo "Data: $(date -u)"
echo "JobID: $SLURM_JOB_ID"
echo "Nos: $SLURM_JOB_NODELIST"
echo "Quantidade de nos: $SLURM_JOB_NUM_NODES"
echo "Processos MPI: $SLURM_NTASKS"
echo "Interface TCP: $OMPI_MCA_btl_tcp_if_include"

echo
echo "=== LATENCY ==="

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

echo
echo "=== BANDWIDTH ==="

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

echo
echo "Execucao concluida."
