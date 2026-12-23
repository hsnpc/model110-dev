from render import *
def trace(i):
    r=roster[i];out={}
    ref=np.load(dest('15','hist',i))
    for k,b,*_ in cases(r,'hist'):
        for m in p.MODES:
            j=k+'_'+m
            pr=subprocess.run([W/'devtrace/probe',str(r['rate']),str(r['ref']),m,'mic'],input=b,capture_output=True,check=True)
            assert sha(pr.stdout)==ref[j+'_hash']
            a=np.loadtxt(io.BytesIO(pr.stdout),delimiter=',')
            data=np.frombuffer(pr.stderr,dtype='d').reshape(-1,54)
            x=np.full((len(a),54),np.nan)
            ii=np.searchsorted(a[:,0],data[:,0])
            np.testing.assert_array_equal(a[ii,0],data[:,0])
            x[ii]=data
            out[j]=x
    np.savez(dest('trace','hist',i),**out)
if __name__=='__main__':
    dest('trace','hist',0).parent.mkdir(exist_ok=True)
    with Pool(int(os.environ['JOBS']))as pool:
        for i,_ in enumerate(pool.imap(trace,range(96))):print(i,flush=True)
