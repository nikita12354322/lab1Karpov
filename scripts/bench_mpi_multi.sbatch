#!/bin/bash
#SBATCH --job-name=bench_mpi_multi
#SBATCH --partition=cascade
#SBATCH --nodes=3
#SBATCH --ntasks=112
#SBATCH --cpus-per-task=1
#SBATCH --ntasks-per-node=48
#SBATCH --hint=nomultithread
#SBATCH --time=00:25:00
#SBATCH --output=bench_mpi_multi_%j.out
#SBATCH --error=bench_mpi_multi_%j.err

set -e
cd "$SLURM_SUBMIT_DIR"
module load mpi/openmpi/4.1.6/gcc/11
module load python/3.10.20
export OMP_NUM_THREADS=1
scontrol show hostnames "$SLURM_JOB_NODELIST"
for p in 64 96 112; do
  for repeat in 1 2 3; do
    echo "WORKERS=$p REPEAT=$repeat"
    mpirun -np "$p" ./build/metropolis_mpi 100000000
    mpirun -np "$p" python3 src/metropolis_mpi.py 100000000
  done
done
echo "=== FINISHED ==="
