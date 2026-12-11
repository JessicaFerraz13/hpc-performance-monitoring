#!/bin/bash

#SBATCH --job-name=hpl-teste
#SBATCH --nodes=1
#SBATCH --ntasks=16
#SBATCH --overcommit
#SBATCH --time=00:05:00
#SBATCH --output=hpl-%j.out
#SBATCH --error=hpl-%j.err

echo "Data: $(date -u)"
echo "JobID: $SLURM_JOB_ID"
echo "Nos: $SLURM_JOB_NODELIST"
echo "Quantidade de nos: $SLURM_JOB_NUM_NODES"
echo "Processos MPI: $SLURM_NTASKS"

mpirun -np "$SLURM_NTASKS" \
       --nooversubscribe \
       --map-by core \
       --bind-to core \
       --report-bindings \
       xhpl
