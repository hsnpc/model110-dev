"""Synthetic checks of pairing, deadline handling, return and octave flags."""
import unittest
import numpy as np

import replay
import review


class ScoreChecks(unittest.TestCase):
    def setUp(self):
        self.sc = replay.recent
        self.i = next(i for i,r in enumerate(self.sc.LABELS)
                      if i and int(r['certain']) and not int(r['repeat'])
                      and float(r['next_s']) - float(r['onset_s']) > .6)
        self.goal = self.sc.GUIDE[self.i]
        self.prior = self.sc.GUIDE[self.i-1]
        self.t = self.sc.ONSET[self.i] + np.arange(-4,25)*1144/48000
        self.y = np.zeros((len(self.t),10))

    def test_strict_and_return(self):
        self.y[4:7,2] = self.goal
        self.y[7:10,2] = self.prior
        result = self.sc.strike(self.t,self.y,self.i)
        self.assertEqual((result['strict'],result['reverted'],result['previous']),(1,1,3))
        self.y[6,2] = 0
        result = self.sc.strike(self.t,self.y,self.i)
        self.assertEqual((result['strict'],result['reverted']),(0,0))

    def test_deadline(self):
        self.y[23:26,2] = self.goal
        self.assertEqual(self.sc.strike(self.t,self.y,self.i)['strict'],0)
        self.y[22,2] = self.goal
        self.assertEqual(self.sc.strike(self.t,self.y,self.i)['strict'],1)

    def test_previous_excluded(self):
        self.y[4:7,2] = self.prior
        self.assertFalse(any(self.sc.classify(self.t,self.y,self.i).values()))
        self.y[4:7,2] = self.goal*2
        self.assertTrue(self.sc.classify(self.t,self.y,self.i)['up'])
        self.y[4:7,2] = self.goal/3
        self.assertTrue(self.sc.classify(self.t,self.y,self.i)['third'])

    def test_gap_and_sign(self):
        self.y[4:7,2:4] = [442.,440.]
        self.y[4:7,6] = 438.
        r = self.sc.harmonic(self.y,1)
        self.assertEqual((r['present'],r['gap10'],r['opposite'],r['opposite_run']),(3,3,3,3))

    def test_turn_cutoff(self):
        t = np.arange(0.,1.6,.125)
        y = np.zeros((len(t),10))
        spec = dict(begin_s=0,end_s=1.6,from_hz=165.,to_hz=166.,cross_tick=24000)
        for i, expected in ((3,(1,0,0)),(4,(0,1,0)),(7,(0,1,0)),(8,(0,0,1))):
            y[:,2] = 165.
            y[i:,2] = 166.
            r = self.sc.timing(t,y,spec)
            self.assertEqual((r['early'],r['timely'],r['late']),expected)

    def test_continuity_and_boundaries(self):
        sample = np.array([240., 1400., 1710., 1709., 1800., 0., 230., 230., 230.])
        result = review.bands(sample)
        self.assertEqual(result, dict(high=3, high_run=0, blank=1, low=3, low_run=1))
        self.assertEqual(review.run_text(sample[2:]), '1709.5x2 1800.0x1 0.0x1 230.0x3')

    def test_grid(self):
        for name,n in [('full',126),('first3',42),('check',14),('stress',350),
                       ('smoke',14),('tines',12),('cuts',138),('stable',2)]:
            self.assertEqual(len({x.key for x in replay.cases(name)}),n)


if __name__ == '__main__':
    unittest.main()
