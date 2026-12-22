"""Audit dev1 field and settling tables without WAV, MP4, or FLAC files."""
from pathlib import Path
import subprocess
import sys
import tempfile

from source import D, read

HERE = Path(__file__).resolve().parent
F = D/'validation/v0.1.1-dev1/field'


def audit():
    # All archives are checked by their decoded content, independent of ZIP metadata.
    with tempfile.TemporaryDirectory() as name:
        out = Path(name)
        for task in ('measure','plateau','sensitivity','controlled','stability'):
            subprocess.run([sys.executable,'-B',HERE/(task+'.py'),'--out',out],check=True,
                           stdout=subprocess.DEVNULL)
        files = sorted(x.name for x in out.glob('*.csv'))
        expected = {x.name for x in F.glob('*.csv')} - {
            'observations.csv','observations-shifted.csv','plateau-lines.csv','phase-input.csv'}
        assert set(files)==expected
        for fn in files:
            assert (out/fn).read_bytes()==(F/fn).read_bytes(),fn
        print('Matches across',len(files),'recomputed CSV tables')
    for fn in ('attacks.csv','piano.csv','tuning.csv','trajectory.csv','protections.csv',
               'endpoints.csv','harmonic.csv','strobe.csv'):
        assert read(F/'native'/fn)==read(D/'validation/v0.1.0/field'/fn),fn
    profiles = read(F/'profile.csv')
    scenarios = read(F/'shifts.csv')
    assert len(scenarios)==25*9
    for line in profiles:
        if line['group']=='turn':
            same = [x for x in scenarios if x['turn']==line['name'] and
                    x['start_shift_ms']==x['end_shift_ms']=='0']
            assert len(same)==1
            assert same[0]['median_error_c']==line['move_error_median_c']
            for metric in ('paired','within5'):
                assert same[0][metric]==line[metric]
    assert len(read(F/'plateau.csv'))==25*3
    total = [r for r in read(F/'phase.csv') if r['group']=='all']
    assert len(total)==8
    for row in total:
        assert 0<=int(row['gt90deg'])<=int(row['pairs'])<=int(row['active'])<=21*int(row['runs'])
        assert int(row['runs'])=={'recorded':1440,'generated':540}[row['source']]
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([sys.executable,'-B',HERE/'compare.py','--candidate',F,'--identical',
                        '--out',Path(tmp)/'self.csv'],check=True)
    print('All field and settling invariants passed')


if __name__=='__main__':
    audit()
