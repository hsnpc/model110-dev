"""Summarize changes from the frozen P10 roster for a later candidate."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from capture import read, save, sha


def keyed(path):
    rows = read(path/'changed-frames.csv')
    by_frame = {tuple(r[k] for k in ('id','mode','align','path','amp','sample')):r for r in rows}
    assert len(rows)==len(by_frame)
    return by_frame


def extract(old, new, dest):
    coverage,streams,details,metrics = [],[],[],[]
    for name,suffix in [('original',''),('transfer','transfer'),('confirmation','confirm'),
                        ('confirmation-transfer','confirm/transfer')]:
        p=old/suffix
        q=new/suffix
        assert (p/'plan.csv').read_bytes()==(q/'plan.csv').read_bytes()
        a,b=read(p/'streams.csv'),read(q/'streams.csv')
        changed=sum(r['dev2']!=r['dev1'] for r in a)
        c=dict(panel=name,all_streams=len(a),p10_vs_dev1=changed,amended_vs_dev1=sum(r['dev2']!=r['dev1'] for r in b),
               amended_vs_p10=0,different_frames=0,post_stop_different=0,metric_cells=0,
               p10_core=read(p/'builds.csv')[1]['core'],amended_core=read(q/'builds.csv')[1]['core'],
               p10_output_sha256=sha((p/'streams.csv').read_bytes()),amended_output_sha256=sha((q/'streams.csv').read_bytes()),
               p10_trials_sha256=sha((p/'trials.csv').read_bytes()),amended_trials_sha256=sha((q/'trials.csv').read_bytes()))
        for r,s in zip(a,b,strict=True):
            assert all(r[k]==s[k] for k in r if k!='dev2')
            if r==s:continue
            c['amended_vs_p10']+=1
            streams.append(dict(panel=name,**{k:r[k] for k in r if k!='dev2'},p10=r['dev2'],amended=s['dev2']))
        for r,s in zip(read(p/'trials.csv'),read(q/'trials.csv'),strict=True):
            case={k:r[k] for k in ('id','panel','split','mode','align','path','amp','label')}
            assert all(s[k]==value for k,value in case.items())
            for k in r:
                if r[k]!=s[k] and k!='changed':
                    c['metric_cells']+=1
                    metrics.append(dict(**case,column=k,p10=r[k],amended=s[k]))
        x,y=keyed(p),keyed(q)
        for key in sorted(set(x)|set(y)):
            if x.get(key)==y.get(key):continue
            r=x.get(key) or y[key]
            if key in x and key in y:
                assert all(x[key][k]==y[key][k] for k in r if k!='dev2')
            c['different_frames']+=1
            c['post_stop_different']+=int(float(r['since_stop_ms'])>=0)
            p10=x[key]['dev2'] if key in x else r['dev1']
            amended=y[key]['dev2'] if key in y else r['dev1']
            target=float(r['fixed'])+float(r['displacement']) if r['fixed'] else None
            def err(y):
                return round(abs(float(y)-target),6) if target is not None and y else ''
            details.append(dict(**{k:v for k,v in r.items() if k!='dev2'},p10=p10,amended=amended,
                                p10_abs_error=err(p10),amended_abs_error=err(amended)))
        print(name,{k:v for k,v in c.items() if type(v)==int})
        coverage.append(c)
    dest.mkdir(exist_ok=True,parents=True)
    for label,rows in [('coverage',coverage),('stream-changes',streams),('frame-changes',details),('metric-changes',metrics)]:
        if rows:
            save(dest/(label+'.csv'),rows)



def verify(folder):
    # Rebuild P10 stream and trial tables from the sparse ledger and match
    # their retained digests. Every score column must be common to both.
    ledger = folder/'amendment'
    streams = read(ledger/'stream-changes.csv')
    frames = read(ledger/'frame-changes.csv')
    coverage = read(ledger/'coverage.csv')
    assert sum(int(r['different_frames']) for r in coverage)==len(frames)
    assert all(float(r['since_stop_ms'])<0 for r in frames)
    assert len(coverage)==4
    assert sum(int(r['amended_vs_p10']) for r in coverage)==len(streams)
    for row,sub in zip(coverage,['','transfer','confirm','confirm/transfer'],strict=True):
        path=folder/sub
        assert read(path/'builds.csv')[1]['core']==row['amended_core']
        assert row['metric_cells']=='0'
        assert sha((path/'streams.csv').read_bytes())==row['amended_output_sha256']
        assert sha((path/'trials.csv').read_bytes())==row['amended_trials_sha256']
        def key(r):
            return tuple(r[k] for k in ('id','mode','align','path','sign'))
        changed={key(r):r for r in streams if r['panel']==row['panel']}
        assert len(changed)==int(row['amended_vs_p10'])
        original=read(path/'streams.csv')
        flags={}
        for stream in original:
            k=key(stream)
            if k in changed:
                expected=changed.pop(k)
                assert expected['amended']==stream['dev2']
                assert expected['pcm']==stream['pcm']
                stream['dev2']=expected['p10']
            flags[k]=int(stream['dev2']!=stream['dev1'])
        assert not changed and sum(flags.values())==int(row['p10_vs_dev1'])
        trials=read(path/'trials.csv')
        for trial in trials:
            sign='1' if float(trial['amp'])>0 else '-1'
            trial['changed']=flags[key(dict(trial,sign=sign))]
        with TemporaryDirectory() as tmp:
            file=Path(tmp)/'table.csv'
            for data,column in [(original,'p10_output_sha256'),(trials,'p10_trials_sha256')]:
                save(file,data)
                assert sha(file.read_bytes())==row[column]
    print('All amended tables match. The P10 stream and trial digests were recovered.')


if __name__=='__main__':
    if len(sys.argv)==2:
        verify(Path(sys.argv[1]))
    else:
        extract(*map(Path,sys.argv[1:]))
