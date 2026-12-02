#!/bin/bash
#SBATCH --job-name=test_mpi
#SBATCH --partition=cascade
#SBATCH --nodes=1
#SBATCH --ntasks=4
#SBATCH --cpus-per-task=1
#SBATCH --time=00:10:00
#SBATCH --output=test_mpi_%j.out
#SBATCH --error=test_mpi_%j.err

set -e
cd "$SLURM_SUBMIT_DIR"
module load mpi/openmpi/4.1.6/gcc/11
module load python/3.10.20
export OMP_NUM_THREADS=1
scontrol show hostnames "$SLURM_JOB_NODELIST"
for p in 1 2 4; do
  for repeat in 1; do
    echo "WORKERS=$p REPEAT=$repeat"
    mpirun -np "$p" ./build/metropolis_mpi 1000000
    mpirun -np "$p" python3 src/metropolis_mpi.py 1000000
  done
done
echo "=== FINISHED ==="
