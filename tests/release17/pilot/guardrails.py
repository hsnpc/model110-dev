"""Look for displaced errors in the exploratory C#3 interventions."""
from score import w,v,results,os,Path,read,write
import json,sys,subprocess,shutil,argparse
d=Path(os.environ['D']);a=Path(os.environ['A']);b=w/'16';c=a/'app/src/main/cpp'
sys.path.insert(0,str(d/'tests/mono'))
import run as daily
del sys.modules["run"]
sys.path.pop(0)
sys.path.insert(0,str(d/'tests/release16/field'))
import controls as balanced_controls
build=json.loads((b/'build.json').read_text())
def compare_controls(items,prefix):
 table=[];changes=[]
 for tag,unit in items:
  folder=w/('check-'+tag)
  folder.mkdir(exist_ok=True)
  shutil.copyfile(b/'jobs.cpp',folder/'jobs.cpp')
  if not unit:shutil.copyfile(b/'core.a',folder/'core.a')
  else:
   files=[b/('core_'+str(i)+'.o')for i in range(len(build['core_files']))]
   index=build['core_files'].index(unit)
   obj=folder/('core_'+str(index)+'.o')
   subprocess.run(['g++','-O3','-std=c++17','-I'+str(c),'-c',b/(tag+'.cpp'),'-o',obj],check=True)
   files[index]=obj
   subprocess.run(['ar','rcs',folder/'core.a',*files],check=True)
  args=argparse.Namespace(tag=tag,work=folder,app=a,audio=Path(os.environ['R']),out=folder,jobs=2,balanced_only=True,cxx='g++',core_lib=folder/'core.a')
  balanced_controls.controls(args,folder)
  rows=read(folder/'balanced'/(tag+'.csv'))
  orig=read(v/'field/controls/balanced/v016.csv')
  diffs=[(u,z)for u,z in zip(orig,rows,strict=True)if u!=z]
  for u,z in diffs:
   assert all(u[k]==z[k]for k in ['mode','pcm_sha256','id'])
   changes.append(dict(probe=tag,suite='transition',case=z['id'],mode=z['mode'],old=u['track'],new=z['track']))
  dailyrows=daily.summarize(daily.build_and_run(args,c))
  base=read(v/'host/host/trials.csv')
  def line(r):return '/'.join(('' if r[k] is None else str(r[k]))for k in ('status','correct','missing','wrong','first_correct_ms','longest_correct'))
  n=0
  for u,z in zip(base,dailyrows,strict=True):
   assert (u['group'],u['case'],u['mode'])==(z['group'],z['case'],z['mode'])
   if line(u)!=line(z):
    n+=1
    changes.append(dict(probe=tag,suite='daily',case=z['group']+'/'+z['case'],mode=z['mode'],old=line(u),new=line(z)))
  if tag=='play':assert not diffs and n==0,(len(diffs),n,changes[:1])
  r=dict(probe=tag,daily_changed=n,daily_pass=sum(x['status']=='PASS' for x in dailyrows),missing=sum(x['missing']for x in dailyrows),wrong=sum(x['wrong']for x in dailyrows),transition_changed=len(diffs),hits=sum(int(x['acquired'])for x in rows),lost=sum(int(u['acquired'])>int(z['acquired'])for u,z in diffs),gained=sum(int(u['acquired'])<int(z['acquired'])for u,z in diffs),sustained_other=sum(int(x['sustained_other'])for x in rows),sustained_octave=sum(int(x['sustained_octave'])for x in rows))
  print(r,flush=True);table.append(r)
  write(results/f'{prefix}-controls.csv',table)
  if changes:write(results/f'{prefix}-changes.csv',changes)
if __name__=='__main__':
 compare_controls([('play',''),('four','mono/scoring.cpp'),('coast','mono/persistence.cpp'),('flux','dsp/spectrum.cpp'),('reentry','mono/tracker.cpp')],'probe')
