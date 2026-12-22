"""Align the two streams, keep only real observations, verify archived trial labels."""
from scan import catalog,w,out,matrix,v,os,math,csv,gzip,time,Path,pcm
results=Path(os.environ.get('RESULTS',str(w/'plan/results')))
results.mkdir(exist_ok=True,parents=True)
def read(p):
 with p.open() as f:return list(csv.DictReader(f))
def write(p,rows):
 assert rows
 tmp=p.with_suffix('.partial')
 with tmp.open('w',newline='')as f:
  wr=csv.DictWriter(f,fieldnames=list(rows[0]))
  wr.writeheader()
  wr.writerows(rows)
 tmp.rename(p)
def tracks(lines,rate,c):
 limit=rate//2+round(float(c['available_ms'])*rate/1000)
 aim=440*2**((int(c['midi'])-69)/12)
 beg=[];a=['','','']
 for raw in list(csv.reader(lines.splitlines()))[1:]:
  s=int(raw[0])
  if not rate//2<=s<limit: continue
  k=0 if s<rate else 1 if s<3*rate//2 else 2
  mark='-'
  if int(raw[1]):
   e=round(1200*math.log2(float(raw[2])/aim),4)
   mark='+' if abs(e)<50 else ('d' if e<0 else 'u') if abs(abs(e)-1200)<100 else ('D' if e<0 else 'U') if abs(abs(e)-2400)<100 else 'x'
  a[k]+=mark
  beg.append(s-rate//2)
 assert len(set(y-x for x,y in zip(beg,beg[1:])))==1
 return *a,beg[0],beg[1]-beg[0]
def name(rate,route,mode):return f'{rate}-{route}-{mode}'
def score():
 early=[{(r['id'],r['mode']):r['track']for r in read(d/'range/native/trials.csv')} for d in (w/'ref',v/'range')]
 late={(r['case'][4:],r['mode']):r for r in read(v/'host/late/extended-decay.csv')}
 for rate,route,mode in matrix:
  stem=name(rate,route,mode)
  rows=[];checks=[0,0]
  for i in range(0,len(catalog),10):
   blocks=[]
   for tag in (15,16):
    p=out/f'{stem}-{i:04}-{tag}.gz'
    while not p.is_file():time.sleep(2)
    with gzip.open(p,'rt') as f:blocks.append(f.read().rstrip().split('\n\n'))
   for c,l,h in zip(catalog[i:i+10],*blocks,strict=True):
    pair=[tracks(x,rate,c) for x in (l,h)]
    assert pair[0][3:]==pair[1][3:] and list(map(len,pair[0][:3]))==list(map(len,pair[1][:3]))
    key=(c['id'],mode)
    row={k:c[k] for k in 'id source family instrument note band review available_ms'.split()}
    row.update(rate=rate,route=route,mode=mode,first_sample=pair[0][3],step_samples=pair[0][4])
    for j,(a,b,t,_,_)in enumerate(pair):
     ver=str(j+15)
     if rate==48000 and route=='direct':
      if key in early[j]:
       assert early[j][key]==a,(key,early[j][key],a)
       checks[0]+=1
      if key in late:
       assert late[key]['late_0'+ver]==''.join(k if k in '+-' else 'x' for k in b)
       checks[1]+=1
     row.update({'early'+ver:a,'late'+ver:b,'end'+ver:t})
    rows.append(row)
  write(results/(stem+'.csv'),rows)
  print(stem,len(rows),checks,flush=True)
if __name__=='__main__':score()
