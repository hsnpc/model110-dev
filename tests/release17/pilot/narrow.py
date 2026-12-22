"""Conditional local probe, evaluated on a small control set only."""
from probes import run_probes
from guardrails import compare_controls
sig='(nonMultHits >= 2 && strongAdjCoprimePair >= 1)'
guard='''(nonMultHits >= 2 && strongAdjCoprimePair >= 1 &&
                         !(isActiveContinuation && divM == 4 && nonMultHits == 2 &&
                           hmm_.voicedHops_ >= 6 && lockIn_.isActive() && lockIn_.maxConfidence() >= 0.80 &&
                           !lockIn_.hasPartialSurge() && nsdf.valid && nsdf.clarity >= 0.90 &&
                           std::abs(cents(nsdf.hz, refinedHz)) <= 15.0 &&
                           std::abs(cents(prevHz, refinedHz)) <= 15.0))'''
if __name__=='__main__':
 run_probes([('narrow','mono/scoring.cpp',sig,guard)],'narrow.csv')
 compare_controls([('narrow','mono/scoring.cpp')],'narrow')
