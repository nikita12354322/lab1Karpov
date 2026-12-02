#!/bin/bash
#SBATCH --job-name=bench_threads_full
#SBATCH --partition=cascade
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=48
#SBATCH --hint=nomultithread
#SBATCH --time=00:20:00
#SBATCH --output=bench_threads_full_%j.out
#SBATCH --error=bench_threads_full_%j.err

set -e
cd "$SLURM_SUBMIT_DIR"
module load mpi/openmpi/4.1.6/gcc/11
export OMP_DYNAMIC=FALSE
export OMP_PLACES=cores
export OMP_PROC_BIND=spread
hostname
for p in 1 2 4 8 16 24 32 48; do
  for repeat in 1 2 3; do
    echo "WORKERS=$p REPEAT=$repeat"
    srun -n 1 -c 48 --cpu-bind=cores ./build/metropolis_pthreads 100000000 "$p"
    srun -n 1 -c 48 --cpu-bind=cores ./build/metropolis_openmp 100000000 "$p"
  done
done
echo "=== FINISHED ==="
