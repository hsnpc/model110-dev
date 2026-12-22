"""Compare every PCM and output digest of two full settlement replays."""
from audit import *
from collections import defaultdict


def streams(folder):
    identity=json.loads((folder/'identity.json').read_text())
    core=identity['core']
    for name in ('legacy','boundary'):
        assert json.loads((folder/(name+'-identity.json')).read_text())['core']==core
    result={}
    for panel,file,id_key in (('historical','legacy-trials.csv','id'),
                              ('boundary','boundary-trials.csv','index'),
                              ('long','inputs.csv','id')):
        for r in read(folder/file):
            key=(panel,r[id_key],r['mode'],r['path'])
            assert key not in result
            result[key]=(r['pcm_sha256'],r['stream_sha256'])
    assert len(result)==4212
    return core,result


def summarize(left,right):
    (first,old),(second,new)=map(streams,(left,right))
    assert old.keys()==new.keys()
    by_panel=defaultdict(list)
    for key in sorted(old):
        assert old[key][0]==new[key][0],key
        by_panel[key[0]].append(key)
    groups=[]
    for panel,keys in by_panel.items():
        def fingerprint(mapping):
            content=''.join(','.join(key+mapping[key])+'\n' for key in keys).encode()
            return hashlib.sha256(content).hexdigest()
        groups.append(dict(panel=panel,first=first,second=second,n=len(keys),
                           identical=sum(old[k]==new[k] for k in keys),
                           before=fingerprint(old),after=fingerprint(new)))
    return groups


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--earlier',type=Path,required=True)
    p.add_argument('--candidate',type=Path,required=True)
    p.add_argument('--report',type=Path,required=True)
    args=p.parse_args()
    groups=summarize(args.earlier,args.candidate)
    with args.report.open('w',newline='')as out:
        table=csv.DictWriter(out,fieldnames=list(groups[0]),lineterminator='\n')
        table.writeheader()
        table.writerows(groups)
    for row in groups:
        print(row['panel'],row['identical'],'of',row['n'],'identical output streams')
