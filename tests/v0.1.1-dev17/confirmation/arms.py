"""Summarize only the component runs performed during candidate development."""
from confirm_inputs import *
import pandas as pd
import gzip

if __name__=='__main__':
    lab=Path(sys.argv[1])
    target=OUT/'rejected'
    target.mkdir(exist_ok=True)
    hashes=[]
    def save(src,name):
        original=src.read_bytes()
        out=target/(name+'.csv.gz')
        out.write_bytes(gzip.compress(original,compresslevel=6,mtime=0))
        assert sha(gzip.decompress(out.read_bytes()))==sha(original)
        hashes.append(dict(file=out.name,uncompressed_sha256=sha(original),compressed_sha256=sha(out.read_bytes())))
    all_rows=[]
    records=[]
    for panel,versions in [('gap',['16','A','A2','A4','A5']),('veto',['16','A3','A4','A5']),('sweep',['16','A6','A7'])]:
        for tag in versions:
            src=lab/(tag.lower()+'.cpp') if tag!='16' else Path(os.environ['APP16'])/'app/src/main/cpp/mono/settling.cpp'
            arm='A1' if tag=='A' else tag
            raw=CACHE/(panel+tag+'.csv')
            save(raw,arm+'-'+panel)
            if panel=='sweep' and tag!='16':
                save(CACHE/('shift-events'+tag+'.csv'),arm+'-events')
            d=pd.read_csv(raw).assign(panel=panel,arm=arm,source=sha(src.read_bytes()))
            if panel!='sweep':
                d['kind']=d['shape']
                d['pad']=0
                d['shift_samples']=0
            keys=['rate','sign','shape']
            d['candidate_step']=1200*np.log2(d.candidate_hz/d.groupby(keys).candidate_hz.shift())
            d['carrier_step']=1200*np.log2(d.carrier_hz/d.groupby(keys).carrier_hz.shift())
            all_rows.append(d)
            for kind,g in d.groupby('kind'):
                external=(abs(g.candidate_step)>5)|(abs(g.carrier_step)>5)
                step=abs(g.step)
                records.append(dict(panel=panel,arm=arm,source=d.source.iloc[0],kind=kind,
                     cases=g.groupby(keys).ngroups,positions=len(g),steps5=int((step>5).sum()),
                     input5=int(external.sum()),other5=int((step[~external]>5).sum()),
                     peak=step.max(),peak_other=step[~external].max()))
    pd.concat(all_rows,ignore_index=True).to_csv(target/'component-trials.csv.gz',index=False)
    write_csv(target/'component-trials-summary.csv',records)
    write_csv(target/'checksums.csv',hashes)
