"""Guard unsupported samples, late arrival and motion outside the grading band."""
import numpy as np
from pair import measure, guide
from trials import bend
import release


def test():
    t = .101+np.arange(20)*.020
    y = np.zeros_like(t)
    def evaluate(x, a=.25):
        return measure(t,x,y,.0,.5,a)
    z = evaluate(y)
    assert z['strict'] and z['eligible'] and np.isclose(z['arrival_ms'],141.)
    x = y.copy()
    x[5:8] = .0625
    assert evaluate(x)['strict']
    x[5:8] += 1e-9
    q = evaluate(x)
    assert not q['strict'] and q['departed'] and q['hold1'] and q['final3']
    x[5:8] = 6
    q = evaluate(x)
    assert q['departure1'] and q['departure5'] and not q['hold5']
    x[6] = np.nan
    assert not evaluate(x)['departed'] and evaluate(x)['missing']==1
    x[6] = 1200
    assert not evaluate(x)['departed'] and evaluate(x)['off']==1
    x = y.copy()
    x[:17] = 10
    q = evaluate(x)
    assert q['arrival'] and not q['eligible'] and not q['strict'] and q['final3']
    q = measure(t,y,x*np.nan,0,.5,1)
    assert not q['eligible'] and not q['strict'] and q['unsupported']==len(t)
    a = np.zeros((7,20))
    a[3] = t
    a[1,1] = np.nan
    m = guide(a,t+.01)
    assert np.isnan(m[0]) and np.isnan(m[1]) and m[2]==0
    assert np.allclose(bend(np.array([0,.1,.2,.3,.4]),.1,.3),[0.,0.,.5,1.,1.])
    path = -2*bend(t,.10,.30)
    assert release.inspect(t,path,y,path,.10,.30,-2)['half']
    assert not release.inspect(t,y,y,path,.10,.30,-2)['half']
    assert not release.inspect(t,-path,y,path,.10,.30,-2)['half']
    print('Scoring controls passed.')


if __name__=='__main__':
    test()
