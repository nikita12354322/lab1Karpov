#!/bin/bash
#SBATCH --job-name=bench_mpi_single
#SBATCH --partition=cascade
#SBATCH --nodes=1
#SBATCH --ntasks=48
#SBATCH --cpus-per-task=1
#SBATCH --hint=nomultithread
#SBATCH --time=00:25:00
#SBATCH --output=bench_mpi_single_%j.out
#SBATCH --error=bench_mpi_single_%j.err

set -e
cd "$SLURM_SUBMIT_DIR"
module load mpi/openmpi/4.1.6/gcc/11
module load python/3.10.20
export OMP_NUM_THREADS=1
scontrol show hostnames "$SLURM_JOB_NODELIST"
for p in 1 2 4 8 16 24 32 48; do
  for repeat in 1 2 3; do
    echo "WORKERS=$p REPEAT=$repeat"
    mpirun -np "$p" ./build/metropolis_mpi 100000000
    mpirun -np "$p" python3 src/metropolis_mpi.py 100000000
  done
done
echo "=== FINISHED ==="
