"""Small deterministic checks for deadlines, held values and paired scoring."""

import unittest

import numpy as np

from score import GUIDE, LABELS, ONSET, WINDOWS, compare, event, partial, runs


class MetricsTests(unittest.TestCase):
    def test_run_lengths(self):
        longest, starts = runs([False, True, True, True, False, True, True, True, True])
        self.assertEqual(longest, 4)
        self.assertEqual(list(starts), [1, 5])
        self.assertEqual(runs([])[0], 0)

    def test_strict_and_grace(self):
        i = ONSET.index(78.401)
        t = ONSET[i + 1] + np.array([-.05, -.025, 0, .025, .05, .075, .1])
        guide = GUIDE[i]
        at_next = event(t, np.full(len(t), guide), i)
        self.assertEqual((at_next["hit"], at_next["strict"]), (1, 0))
        self.assertEqual(at_next["first_stable_ms"], 181)
        too_late = event(t, np.array([0, 0, 0, 0, guide, guide, guide]), i)
        self.assertEqual((too_late["state"], too_late["near_run"]), ("brief", 2))
        pair = compare(at_next, too_late)
        self.assertEqual((pair["lost"], pair["strict_lost"], pair["delta_ms"]), (1, 0, ""))

    def test_same_pitch_cuts_grace(self):
        i = ONSET.index(66.427)
        self.assertEqual(LABELS[i + 1]["repeat"], "1")
        t = ONSET[i + 1] + np.array([-.05, -.025, 0, .025, .05])
        y = np.full(len(t), GUIDE[i])
        self.assertEqual(event(t, y, i)["hit"], 0)
        self.assertEqual(event(t, y, i + 1)["hit"], 1)

    def test_prior_reversion_and_blanks(self):
        i = ONSET.index(70.401)
        t = ONSET[i] + np.arange(-3, 20) * .025
        x = np.full(len(t), GUIDE[i - 1])
        y = x.copy()
        y[:8] = GUIDE[i]
        before, after = event(t, x, i), event(t, y, i)
        self.assertEqual((before["hit"], before["prior_distance"]), (0, 1))
        self.assertEqual((after["hit_preexisting"], after["reverted"]), (1, 1))
        self.assertEqual(compare(before, after)["strict_gained"], 1)
        self.assertEqual(event(t, np.zeros_like(t), i)["state"], "blank_only")

    def test_lower_note_previous_high_and_other(self):
        a, b, f, high = WINDOWS[0]
        i = ONSET.index(a)
        t = np.array([a, a + .05, a + .1, a + .15, a + .2, a + .25, a + .3, b])
        y = np.array([GUIDE[i - 1], high, high, high, 0, 400, f, f])
        w = partial(t, y, WINDOWS[0])
        self.assertEqual([w[k] for k in ("previous", "suspect", "blank", "other", "near")],
                         [1, 3, 1, 1, 1])
        self.assertEqual((w["suspect_run"], w["flagged"], w["wrong_run"]), (3, 1, 4))


if __name__ == "__main__":
    unittest.main()
