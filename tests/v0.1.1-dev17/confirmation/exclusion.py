"""Check that the source set is one of the reviewed builds before omitting negatives."""
from confirm_inputs import *

# Changes outside these two files require a fresh proof or full replay of negatives.
REVIEWED={
    'de17c9725361bb4ff311419353ca3b217db0c041edc01e4c3856b0eab799aac6':'initial',
    'd99e2cbe97e066ebd9ae189e02a50878a87542dc0ba86fdaf5a1bf48df368e51':'amended',
}


def proof():
    base=Path(os.environ['APP16'])/'app/src/main/cpp'
    new=Path(os.environ['APP17'])/'app/src/main/cpp'
    def digests(root):
        return {str(f.relative_to(root)):sha(f.read_bytes()) for f in root.rglob('*') if f.is_file()}
    old=digests(base)
    cur=digests(new)
    assert set(old)==set(cur)
    cpp='mono/settling.cpp'
    hpp='mono/mono_engine.hpp'
    assert {k for k in old if old[k]!=cur[k]}=={cpp,hpp}
    assert old[cpp]=='ba096aa7c5bfe5d325660c776a149a733d28a20e3db2d45b55b70bf0c96a59e4'
    assert cur[cpp] in REVIEWED
    def remove(text,start,stop):
        a=text.index(start)
        b=text.index(stop,a)
        return text[:a]+text[b:]
    for f,l,r in [(cpp,'void MonoEngine::reconcileRoot','void MonoEngine::refineTurn'),
                  (hpp,'    } sparseRun_','    void reconcileRoot')]:
        assert remove((base/f).read_text(),l,r)==remove((new/f).read_text(),l,r)
    engine=(new/'mono/mono_engine.cpp').read_text()
    assert engine.count('rootRun_')==engine.count('rootRun_ = {};')==1
    assert engine.count('reconcileRoot(published.mono, hop);')==1
    method=(new/cpp).read_text().split('void MonoEngine::reconcileRoot')[1].split('void MonoEngine::refineTurn')[0]
    assert method.count('rootRun_ =')==1
    assert 'const bool separated = extending &&' in method
    assert '(!extending && (std::abs(lag) >= 2.0 || monoKalman_.vel * lag >= 0' in method
    assert 'if (!split && !separated) return;' in method
    assert 'if (!separated || std::abs(root.offset - lag) >= 0.35) return;' in method
    assert 'if (std::abs(cents(original, pitch.targetHz)) > chromaticMarginCents ||' in method
    assert '!insideChromaticRange(original, ctx_.config_.referenceHz)) return;' in method
    return [dict(file=k,dev16=old[k],candidate=cur[k],changed=int(old[k]!=cur[k])) for k in sorted(cur)]


if __name__=='__main__':
    write_csv(OUT/'entry-files.csv',proof())
