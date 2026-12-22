"""Validate the actual deliverable files without an image editor."""
import sys, struct, hashlib
from pathlib import Path
root=Path(sys.argv[1])
def check(path,w,h,t):
    b=path.read_bytes()
    assert b[:8]==b'\x89PNG\r\n\x1a\n' and b[12:16]==b'IHDR'
    assert struct.unpack('>IIBB',b[16:26])==(w,h,8,t)
    assert len(b)<= (1024*1024 if t==6 else 8*1024*1024)
    print(path.relative_to(root),w,h,'RGBA' if t==6 else 'RGB',len(b))
assert hashlib.sha256((root/'source/Model110.svg').read_bytes()).hexdigest()=='78ff004efb61daad3c630352c3f76987213f5826f6de680ff29d1bfee0656783'
check(root/'icon-512.png',512,512,6)
for lang in ('en-US','ko-KR'):
    folder=root/lang
    check(folder/'feature-1024x500.png',1024,500,2)
    phone=sorted((folder/'phone').glob('*.png'))
    assert len(phone)==4
    for f in phone:check(f,1080,1920,2)
    for field,limit in zip(['title','short','full','release','alt'],[30,80,4000,500,140]):
        v=(folder/(field+'.txt')).read_text().strip()
        assert 0<len(v)<=limit
    markup=(root/'source'/('feature-'+lang+'.svg')).read_text()
    assert ('Optical Strobe · Polyphonic · Ad-Free' if lang=='en-US' else '광학 스트로브 · 폴리포닉 · 광고 없음') in markup
    assert (folder/'title.txt').read_text().strip() in markup
    assert 'C0' not in (folder/'full.txt').read_text()
