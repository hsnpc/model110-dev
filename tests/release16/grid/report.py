"""Write a compact precision report from independently scored frame tables."""
from pathlib import Path
import sys
from score import load

MODES=('standard','prostrong','basic')
def generate(out):
    def by(name,field):
        return {(r['mode'],r[field]):r for r in load(out/name)}
    base=by('v015-summary.csv','group')
    new=by('v016-summary.csv','group')
    paired=by('paired.csv','group')
    line0=by('v015-line-summary.csv','kind')
    line1=by('v016-line-summary.csv','kind')
    pilot=by('pilot-hmm-summary.csv','group')
    def table(title):
        return ['| '+title+' | Pro Standard | Pro Strong | Basic Strong |','|---|---:|---:|---:|']
    def change(a,b,field):
        return a[field]+' → '+b[field]
    def row(label,key,metric,x=base,y=new):
        return '| '+label+' | '+' | '.join(change(x[m,key],y[m,key],metric) for m in MODES)+' |'
    def same(label,key,measure):
        return '| '+label+' | '+' | '.join(paired[m,key]['base_'+measure]+' → '+paired[m,key]['new_'+measure] for m in MODES)+' |'
    def result(label,key,fields):
        return '| '+label+' | '+' | '.join(' / '.join(paired[m,key][f] for f in fields) for m in MODES)+' |'
    lines=['# Tuning reference and off-grid sensitivity',
    '',
    'Changes run from v0.0.15 to v0.0.16. Each profile uses 1,548 grid conditions and 144 additional mains-line probes. The [method and commands](../../../tests/release16/grid/README.md) explain the input set and the conditional error metrics. Tests run on the Linux MONO host driver with a simulated microphone gain stage.',
    '',
    '## Acquisition',
    '',
    *table('Three correct frames in the first 500 ms'),
    row('Recorded renditions / 456','recorded','stable'),
    row('Fine shifts / 80','fine','stable'),
    row('Half-step boundary / 112','edge','stable'),
    row('Random offsets / 96','random','stable'),
    row('Synthetic controls / 172','synth','stable'),
    row('Synthetic boundary / 56','exact_edge','stable'),
    row('Recorded trials with three wrong readings / 456','recorded','three_wrong'),
    row('Recorded trials with no output / 456','recorded','blank_only'),
    '',
    *table('Paired changes'),
    result('Recorded gains / losses','recorded',('gains','losses')),
    result('Recorded earlier / later third readings','recorded',('earlier','later')),
    result('Recorded new / removed 3-frame error flags','recorded',('new_three_wrong','removed_three_wrong')),
    result('Synthetic gains / losses','synth',('gains','losses')),
    '',
    'The 456 recorded trials use 24 sources, three per instrument family. The fine, boundary and random panels overlap the recorded total. A label disagreement may describe actual registration or ringing. In particular, the two loud pipe-organ clips have physical energy at half the nominal frequency. The C6 clip has a component at half the nominal key only 0.7 dB below the strongest peak at 150–500 ms. Treat a lower octave on those clips as ambiguous. See [short-window spectra](partial-review.csv) and [by-source counts](by_source.csv).',
    '',
    '### Transpositions by family',
    '',
    *table('Recorded acquisitions / 57 per family'),
    *[row(f,'family/'+f,'stable') for f in sorted({r['family'] for r in load(out/'sources.csv')})],
    '',
    '## Matched pitch precision',
    '',
    *table('Conditional errors in cents'),
    row('Recorded trials with a late estimate / 456','recorded','measured'),
    row('Median absolute deviation from the guide','recorded','abs_c50'),
    row('90th percentile of absolute guide error','recorded','abs_c90'),
    row('Median shift error vs on-grid sibling','recorded','shift_abs_c50'),
    row('Synthetic trials with a late estimate / 172','synth','measured'),
    row('Synthetic median absolute error','synth','abs_c50'),
    row('Synthetic 90th percentile of absolute error','synth','abs_c90'),
    '',
    *table('Same measurable trials in both versions'),
    result('Common recorded estimates','recorded',('common_measured',)),
    same('Recorded absolute error p50','recorded','abs_c50'),
    same('Recorded absolute error p90','recorded','abs_c90'),
    result('Recorded improvements / regressions over 1 cent','recorded',('improved_1c','worsened_1c')),
    result('Common synthetic estimates','synth',('common_measured',)),
    same('Synthetic absolute error p50','synth','abs_c50'),
    same('Synthetic absolute error p90','synth','abs_c90'),
    '',
    'Each trial contributes its median signed error in the 200–500 ms interval, provided there are at least three matching frames. The shift error compares that quantity with its on-grid sibling. The measurable population can change between versions. Real instruments have pitch drift. In the [render audit](render-audit.csv) the median absolute difference between the remeasured first line and the intended guide was 0.207 cents for recordings and 0.000076 cents for synthetic signals.',
    '',
    '## Holding the audio fixed',
    '',
    *table('Compared with the same PCM at A4 = 440 Hz'),
    row('Changed correct / blank / wrong paths per 896 pairs','held_pair','path_changed'),
    row('Changed voiced status per 18,816 frames','held_pair','voice_changed'),
    row('Both voiced','held_pair','both_voiced'),
    row('Both voiced and over 1 cent apart','held_pair','over1c'),
    row('Both voiced and over 5 cents apart','held_pair','over5c'),
    row('Maximum difference in cents','held_pair','max_delta_c'),
    row('Both within 50 cents of the guide','held_pair','both_correct'),
    row('Both matched and over 1 cent apart','held_pair','correct_over1c'),
    row('Both matched and over 5 cents apart','held_pair','correct_over5c'),
    row('Largest difference on matched frames in cents','held_pair','max_match_delta_c'),
    '',
    'Only A4 changes. Every integer from 390 to 490 is tested for one source in each family, with seven settings for the other sources. The target label may change by design. The frequency and voicing comparisons only use measured outputs. Published frequency still depends on reference in some cases. One source can contribute 100 pairs.',
    '',
    'The only held-panel frequency changes from v0.0.15 are at one previously blank frame 238.095 ms into the E5 water-glass excerpt. That frame now matches under all 101 reference settings in every profile. Of the 100 extra pairs per profile, 22 differ by more than five cents from their 440 Hz run, with a maximum of 10.19 cents. Every measured frequency already present in the baseline held panel is unchanged. The largest discrepancies near 1,200 cents are from the two organ registrations and predate this release.',
    '',
    '## Line-related rejection',
    '',
    *table('Additional checks following five blank synthetic trials'),
    row('Harmonic acquisitions / 44','harmonic','acquired',line0,line1),
    row('Sine acquisitions / 44','sine','acquired',line0,line1),
    row('Resampled recording acquisitions / 32','recorded','acquired',line0,line1),
    row('Recordings with three wrong readings / 32','recorded','flagged',line0,line1),
    row('Interference with three voiced readings / 24','interference','flagged',line0,line1),
    '',
    'The three new interference flags per profile were 100 Hz at both sample rates and 120 Hz at 44.1 kHz, all in the richer rectified model. The original 50 or 60 Hz component was absent. Four of 44 pure sine cases remain undetected.',
    '',
    'These targeted models are exploratory. A rectified signal with strong 100 or 120 Hz energy and two or more harmonics can be indistinguishable from an intentional played note. See [path changes](line-path-changes.csv) for the exact interference and musical cases.',
    '',
    '## Isolated HMM pilot',
    '',
    'A host-only v0.0.15 variant used fixed chromatic state bins based on A4 = 440 Hz. It changed 505 of 4,644 measured Hz streams. It had no net or individual stable gains or losses, but three Standard synthetic acquisitions slowed by one hop. Its reductions in large differences did not eliminate reference-dependent tracking. The pilot was left out of the release.',
    '',
    *table('v0.0.15 → fixed-bin pilot'),
    row('Changed paths per 896 pairs','held_pair','path_changed',base,pilot),
    row('Both voiced and over 5 cents apart','held_pair','over5c',base,pilot),
    row('Median within-trial absolute deviation in cents','held_pair','mad_c50',base,pilot),
    '',
    '[Baseline](v015-summary.csv) · [Release](v016-summary.csv) · [Paired transitions](paired.csv) · [Fixed-bin pilot](pilot-hmm-paired.csv)',
    '']
    (out/'README.md').write_text('\n'.join(lines))

if __name__=='__main__':
    generate(Path(sys.argv[1]))
