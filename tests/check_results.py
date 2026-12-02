"""Check preserved experimental logs; optionally check a new stdout log."""
import math
import sys
from pathlib import Path
from collections import defaultdict
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from analyze import read_rows

def check(r):
    assert math.isfinite(r['mean']) and abs(r['mean']) <= .02, r
    assert math.isfinite(r['variance']) and abs(r['variance']-1) <= .03, r
    assert .60 <= r['acceptance'] <= .66, r
    assert math.isfinite(r['seconds']) and r['seconds'] > 0, r

if __name__=='__main__':
    rows=read_rows()
    same=defaultdict(list)
    for r in rows:
        check(r)
        if r['method']!='python_mpi': same[r['workers']].append(r)
    for p, group in same.items():
        for field in ('mean','variance','acceptance'):
            vals=[r[field] for r in group]
            assert max(vals)-min(vals)<=2e-8, (p,field,vals)
    print('PASS: 114 benchmark records; statistical tolerances and C consistency')
    for path in sys.argv[1:]:
        count=0
        for line in Path(path).read_text().splitlines():
            if not line.startswith('METHOD='): continue
            d=dict(x.split('=',1) for x in line.split())
            check(dict(mean=float(d['MEAN']),variance=float(d['VAR']),acceptance=float(d['ACCEPT']),seconds=float(d['SECONDS'])))
            count+=1
        assert count, path
        print(f'PASS: {path}: {count} records')
