import math
import random
import sys
from mpi4py import MPI

comm = MPI.COMM_WORLD
rank, workers = comm.rank, comm.size

if len(sys.argv) != 2 or not sys.argv[1].isdigit() or int(sys.argv[1]) < 1:
    if rank == 0:
        print("Usage: srun -n P python3 metropolis_mpi.py STEPS")
    comm.Abort(2)

steps = int(sys.argv[1])
local_steps = steps // workers + (rank < steps % workers)
rng = random.Random(123456 + rank * 1000003)

x = 0.0
sx = 0.0
ss = 0.0
accepted = 0

comm.Barrier()
start = MPI.Wtime()

for i in range(local_steps + 1000):
    y = x + 4.0 * rng.random() - 2.0
    delta = 0.5 * (x*x - y*y)
    ok = delta >= 0 or rng.random() < math.exp(delta)
    if ok:
        x = y
    if i >= 1000:
        sx += x
        ss += x*x
        accepted += ok

sx = comm.reduce(sx, op=MPI.SUM, root=0)
ss = comm.reduce(ss, op=MPI.SUM, root=0)
accepted = comm.reduce(accepted, op=MPI.SUM, root=0)
elapsed = comm.reduce(MPI.Wtime() - start, op=MPI.MAX, root=0)

if rank == 0:
    mean = sx / steps
    var = ss / steps - mean*mean
    print(f"METHOD=python_mpi WORKERS={workers} STEPS={steps} "
          f"SECONDS={elapsed:.8f} MEAN={mean:.8f} VAR={var:.8f} "
          f"ACCEPT={accepted/steps:.8f}")