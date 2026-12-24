import csv,os,sys,hashlib,time,subprocess,io
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np,soundfile as sf
bank=Path(os.environ['AUDIO'])
def pcm(row):
 path=bank/row['clip']
 assert hashlib.sha256(path.read_bytes()).hexdigest()==row['clip_sha256']
 a,sr=sf.read(path)
 assert sr==int(row['sr'])
 return a.astype('<f4').tobytes()
def job(row):
 dst=root/(row['id']+'.npy')
 if dst.exists():return
 r=subprocess.run([str(exe),row['sr'],'440','standard','mic'],input=pcm(row),stdout=subprocess.PIPE,check=True)
 x=np.loadtxt(io.BytesIO(r.stdout),delimiter=',')
 np.save(dst,x)
if __name__=='__main__':
 root=Path(sys.argv[1])/'real';root.mkdir(exist_ok=True)
 exe=Path(sys.argv[1])/'probe'
 cat=list(csv.DictReader(open(bank/'catalog.csv')))
 t=time.time()
 with ThreadPoolExecutor(int(os.environ.get('JOBS','6'))) as pool:
  for i,w in enumerate(pool.map(job,cat)):
   if i%400==399:print(i+1,round(time.time()-t,1),flush=True)
