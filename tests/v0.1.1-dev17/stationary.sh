#!/usr/bin/env bash
set -euo pipefail
mkdir -p "$SCRATCH/companions9" "$DEV/validation/v0.1.1-dev17/controls"
for s in bass swells;do
   flags=()
   if [[ $s == bass ]];then flags=(--blind);fi
   python "$DEV/tests/v0.1.1-dev15/controls/$s.py" --app "$APP17" --core "$CORE17" "${flags[@]}" --jobs 1 --out "$SCRATCH/companions9/${s}17.csv"
done
python - <<'PY'
import numpy as np,pandas as pd,os
from pathlib import Path
p=Path(os.environ['DEV'])/'validation'
for k,n in [('bass',216),('swells',144)]:
 a=p/'v0.1.1-dev16/controls'/(k+'16.csv')
 b=Path(os.environ['SCRATCH'])/'companions9'/(k+'17.csv')
 z=pd.read_csv(a);t=pd.read_csv(b)
 assert len(z)==len(t)==n
 print(k,len(t),z.equals(t),flush=True)
 with np.load(a.with_suffix('.npz'))as u,np.load(b.with_suffix('.npz'))as v:
  assert set(u.files)==set(v.files)
  for x in u.files:np.testing.assert_equal(u[x],v[x])
 t.to_csv(p/'v0.1.1-dev17/controls'/b.name,index=False)
 print('matched all supporting arrays',len(u.files),flush=True)
PY
