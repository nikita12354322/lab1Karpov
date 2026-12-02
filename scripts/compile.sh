#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
module load mpi/openmpi/4.1.6/gcc/11
module load python/3.10.20
mkdir -p build
gcc -O2 -std=c11 -DTHREADS -pthread src/metropolis.c -lm -o build/metropolis_pthreads
gcc -O2 -std=c11 -DOMP -fopenmp src/metropolis.c -lm -o build/metropolis_openmp
mpicc -O2 -std=c11 -DMPI src/metropolis.c -lm -o build/metropolis_mpi
python3 -m py_compile src/metropolis_mpi.py
