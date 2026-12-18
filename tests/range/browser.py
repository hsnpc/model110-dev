"""Build a network-free comparison browser next to clips/."""
from run import *

def export(root,path):
    catalog=read(root/'catalog.csv')
    clips={r['id']:[r[k] for k in ('family','instrument','note','dynamic','band','source','review','clip','ref_delta_c')] for r in catalog}
    rows={}
    for folder in ['native','probes']:
        for r in read(root/folder/'trials.csv'):
            item=rows.setdefault(r['case'],[r['id'],r['suite'],int(r['rate']),float(r['a4']),float(r['shift']),float(r['level_db']),float(r['delay_ms']),r['tail_id']])
            assert len(item)==(8 if r['mode']=='standard' else 9)
            item.append([r['track'],r['first_hit_ms'],r['first_hz'],int(r['late_full']),r['aim_hz']])
    assert all(len(i)==10 for i in rows.values())
    data=json.dumps([clips,list(rows.values())],ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    template=Path(__file__).with_name('review.html').read_text()
    path.write_text(template.replace('/*DATA*/[{},[]]',data),encoding='utf-8')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--html',type=Path,required=True)
    a=p.parse_args();export(a.root,a.html)
