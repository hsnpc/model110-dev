"""Small balanced-order CPU-time probe. No device inference."""
import csv
import subprocess


def run(root,out,pin=None):
    prefix=[] if pin is None else ['taskset','-c',str(pin)]
    from edge import write
    rows=[]
    orders=('SWG','WGS','GSW','GWS','WSG','SGW')
    labels={'S':'stock','W':'wide','G':'guarded'}
    for b,order in enumerate(orders):
        for pos,s in enumerate(order):
            variant=labels[s]
            text=subprocess.check_output(prefix+[root/variant/'probe','timing'],text=True)
            parts=list(csv.DictReader(text.splitlines()))
            if len(parts)!=10:
                raise ValueError('Expected 10 timed trials')
            rows.append(dict(block=b+1,position=pos+1,variant=variant,
                        acquired=sum(int(r['acquired']) for r in parts),
                        cpu_ms=round(sum(float(r['cpu_ms']) for r in parts),4)))
    write(out/('timing.csv' if pin is None else 'timing-pinned.csv'),rows)
