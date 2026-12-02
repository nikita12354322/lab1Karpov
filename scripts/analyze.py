"""Rebuild CSV files and plots from the three original benchmark logs."""
import csv
import math
from collections import defaultdict
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
FILES = [('bench_threads_full_9261342.out', 1, ('pthreads', 'openmp'), [1,2,4,8,16,24,32,48]),
         ('bench_mpi_single_9261427.out', 1, ('c_mpi', 'python_mpi'), [1,2,4,8,16,24,32,48]),
         ('bench_mpi_multi_9261440.out', 3, ('c_mpi', 'python_mpi'), [64,96,112])]
LABELS = {'pthreads':'C / Pthreads', 'openmp':'C / OpenMP', 'c_mpi':'C / MPI', 'python_mpi':'Python / MPI'}

def read_rows():
    rows = []
    for name, nodes, methods, ps in FILES:
        counts = defaultdict(int)
        for line in (ROOT / 'results/raw' / name).read_text().splitlines():
            if not line.startswith('METHOD='):
                continue
            d = dict(pair.split('=', 1) for pair in line.split())
            method, p = d['METHOD'], int(d['WORKERS'])
            assert method in methods and p in ps
            counts[method,p] += 1
            row = dict(method=method, workers=p, allocated_nodes=nodes, repeat=counts[method,p], steps=int(d['STEPS']), seconds=float(d['SECONDS']), mean=float(d['MEAN']), variance=float(d['VAR']), acceptance=float(d['ACCEPT']), source=name)
            assert row['steps'] == 100_000_000 and row['seconds'] > 0
            assert all(math.isfinite(row[k]) for k in ('seconds','mean','variance','acceptance'))
            rows.append(row)
        assert counts == {(m,p):3 for m in methods for p in ps}, (name, counts)
    assert len(rows)==114
    return rows

def summarize(rows):
    groups = defaultdict(list)
    for r in rows:
        groups[r['method'],r['workers']].append(r)
    base = {m:median(r['seconds'] for r in groups[m,1]) for m in LABELS}
    result=[]
    for m in LABELS:
        for (method,p), group in sorted(groups.items()):
            if m!=method: continue
            times=[r['seconds'] for r in group]
            t=median(times); s=base[m]/t
            result.append(dict(method=m,workers=p,allocated_nodes=group[0]['allocated_nodes'],repeats=len(group),time_median=t,time_min=min(times),time_max=max(times),speedup=s,efficiency=s/p))
    return result

def write_csv(name, rows):
    with (ROOT/'results'/name).open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

def plot(summary):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    for field,name,ylab in [('time_median','time','Время, с (лог. шкала)'),('speedup','speedup','Ускорение S(p)'),('efficiency','efficiency','Эффективность E(p), %')]:
        fig,ax=plt.subplots(figsize=(9,5.2),layout='constrained')
        for m,label in LABELS.items():
            g=[r for r in summary if r['method']==m]
            x=[r['workers'] for r in g]; y=[r[field]*(100 if field=='efficiency' else 1) for r in g]
            ax.plot(x,y,marker='o',label=label,linewidth=1.8)
        if field=='time_median': ax.set_yscale('log')
        if field=='speedup': ax.plot([1,112],[1,112],'--',color='gray',label='Идеальное ускорение')
        if field=='efficiency': ax.axhline(100,ls='--',color='gray',label='Идеальная эффективность')
        ax.axvline(48,ls=':',color='gray',alpha=.6)
        ax.set_xticks([1,8,16,24,32,48,64,96,112]); ax.set_xlabel('Число потоков / MPI-процессов'); ax.set_ylabel(ylab)
        ax.set_title('Алгоритм Метрополиса · 100 млн наблюдений'); ax.grid(True,alpha=.25); ax.legend(fontsize=9)
        fig.savefig(ROOT/'images'/f'{name}.png',dpi=180); plt.close(fig)

if __name__=='__main__':
    rows=read_rows(); summary=summarize(rows)
    write_csv('measurements.csv',rows); write_csv('summary.csv',summary); plot(summary)
    print(f'{len(rows)} measurements; {len(summary)} configurations')
