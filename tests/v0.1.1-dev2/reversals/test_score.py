"""Small deterministic guards for the independently scored movement metrics."""
import unittest
import numpy as np
from compare import score, CURVES


class ScoreCase(unittest.TestCase):
    def setUp(self):
        self.t = np.arange(0, .965, .0238)
        self.ref = np.zeros_like(self.t)

    def run_score(self, label, amount, actual=None, guide=None):
        expected = amount*np.interp(self.t,*CURVES[label])
        return score(label, amount, self.t, expected if actual is None else actual, expected,
                     self.ref if guide is None else guide)

    def test_correct_signed_motion(self):
        for name in ('fast','slow','repeat','dip','late'):
            for amp in (-20,20):
                s = self.run_score(name,amp)
                self.assertEqual((s['first'],s['all_legs'],s['strict'],s['verified5']), (1,1,1,1))

    def test_center_does_not_verify_reversals(self):
        s = self.run_score('repeat',.5,self.ref)
        self.assertEqual((s['hold5'],s['all_legs'],s['verified5'],s['strict']), (1,0,0,0))

    def test_no_credit_for_late_blanks(self):
        shift = 20*np.interp(self.t,*CURVES['fast'])
        shift[-1] = np.nan
        s = self.run_score('fast',20,shift)
        self.assertEqual((s['arrival'],s['hold5'],s['blank'],s['final3']), (1,0,1,0))

    def test_absent_control_is_visible(self):
        s = self.run_score('slow',20,guide=np.full_like(self.t,np.nan))
        self.assertEqual((s['supported'],s['arrival'],s['pairs'],s['blank'],s['hold5']), (0,0,0,0,0))

    def test_no_cancellation_of_shared_octave_errors(self):
        shift = 20*np.interp(self.t,*CURVES['fast'])
        s = self.run_score('fast',20,shift+1200,self.ref+1200)
        self.assertEqual((s['supported'],s['arrival'],s['pairs'],s['wrong3']), (0,0,0,1))

    def test_improved_then_stale_is_visible_in_both_polarities(self):
        for amp in (-20,20):
            target = amp*np.interp(self.t,*CURVES['fast'])
            prior = target.copy()
            prior[-6:] -= np.sign(amp)*9
            changed = prior.copy()
            changed[-6:-3] = target[-6:-3]
            s = score('fast',amp,self.t,changed,target,self.ref,prior)
            self.assertEqual((s['back5'],s['back_steps'],s['max_back'],s['new_back5']), (1,1,9,1))

    def test_overshoot_and_recovery_are_distinct(self):
        shift = -20*np.interp(self.t,*CURVES['fast'])
        shift[-7:-4] -= 8
        s = self.run_score('fast',-20,shift)
        self.assertEqual((s['overshoot3'],s['lost'],s['arrival'],s['final3']), (1,1,1,1))
        self.assertGreater(s['settle_ms'],s['ms'])


if __name__=='__main__':
    unittest.main()
