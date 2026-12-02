#!/bin/bash
#SBATCH --job-name=test_threads
#SBATCH --partition=cascade
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --time=00:10:00
#SBATCH --output=test_threads_%j.out
#SBATCH --error=test_threads_%j.err

set -e
cd "$SLURM_SUBMIT_DIR"
module load mpi/openmpi/4.1.6/gcc/11
export OMP_DYNAMIC=FALSE
hostname
for p in 1 2 4; do
  for repeat in 1; do
    echo "WORKERS=$p REPEAT=$repeat"
    srun -n 1 -c 4 ./build/metropolis_pthreads 1000000 "$p"
    srun -n 1 -c 4 ./build/metropolis_openmp 1000000 "$p"
  done
done
echo "=== FINISHED ==="
