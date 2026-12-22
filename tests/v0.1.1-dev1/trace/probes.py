"""Offline, source-anchored measurements only. Never compile these into Android."""
from pathlib import Path

# Each record is owned by exactly one synchronous host callback. Missing probes
# stay empty, including during silence, reacquisition and early return paths.
class Probes:
    def __init__(self, directory):
        self.cpp = directory
        self.columns = []
        self.files = {}

    def values(self, **columns):
        for name in columns:
            if name not in self.columns:
                self.columns.append(name)
        return '\n'.join(f'    monoProbe.{k} = ({v});' for k,v in columns.items())

    def inject(self, file, key, body, *, before=False):
        path = self.cpp / 'mono' / (file+'.cpp')
        source = self.files.setdefault(path,path.read_text())
        if source.count(key) != 1:
            raise RuntimeError(f'Check the dev trace anchor in {file}: {key}')
        self.files[path] = source.replace(key,(body+'\n'+key if before else key+'\n'+body))

    def finish(self):
        for path, content in self.files.items():
            path.write_text('#include "dev_probe.hpp"\n'+content)
        lines = ['#pragma once','#include <cstdio>','#include <optional>','struct MonoProbe {']
        lines += [f'    std::optional<double> {k};' for k in self.columns]
        lines += ['    void flush() const {']
        for k in self.columns:
            lines += [f'        if ({k}) std::fprintf(stderr,",%.17g", *{k});',
                      "        else std::fputc(',',stderr);"]
        lines += ['    }','};','inline thread_local MonoProbe monoProbe;']
        (self.cpp/'dev_probe.hpp').write_text('\n'.join(lines)+'\n')
        return self.columns

def instrument(cpp):
    p=Probes(cpp)
    add,vals=p.inject,p.values
    add('mono_engine','    HopEvidence hop{peaks, freeze, size, lowerHz, upperHz, baseGate,',
        vals(analysis_sample='result.inputSamples',onset='onsetActive',hard_pluck='hardPluckOnset',
             attack_blank='inAttackBlank',base_gate='baseGate',effective_gate='effectiveGate',
             nsdf_valid='nsdf.valid',nsdf_hz='nsdf.hz',nsdf_clarity='nsdf.clarity',
             prev_hz='lastMonoHz_',prev_target='lastTargetHz_',prev_hops='noteTrackHops_',
             prev_motion_hz='motionOutputHz_',prev_postdip_hz='postDipHz_'),before=True)
    add('mono_engine','    Frame published = selectAndPublish(hop, result, hmmEnvRms);',
        vals(publish_hz='published.mono.hz',established_hz='establishedHz',
             live_octave_hz='hop.liveOctaveUpHz',restrike='hop.confirmedTrebleRestrike'))
    add('mono_engine','    recoverPartialSeries(published, hop, nsdf, establishedHz);',
        vals(recovered_hz='published.mono.hz'))
    add('mono_engine','    measureDecay(published, hop);',vals(decay_hz='published.mono.hz'))
    add('selection','    const SwipeCandidate win = hmm_.step(hop.stateObs, hop.nActiveVoices, effOnsetForHmm, hop.hardPluckOnset, effAttackBlank,',
        '''    int probeCount = 0;
    const SwipeCandidate* highest = nullptr;
    for (int i=1; i<=hop.nActiveVoices; ++i) {
        const auto& candidate = hop.stateObs[static_cast<std::size_t>(i)];
        if (!candidate.valid) continue;
        ++probeCount;
        if (!highest || candidate.score > highest->score) highest = &candidate;
    }
''' + vals(candidates='probeCount',highest_hz='highest ? highest->hz : 0.0',
           highest_score='highest ? highest->score : 0.0',hmm_onset='effOnsetForHmm',
           hmm_blank='effAttackBlank',prev_hmm_hz='hmm_.activeHz_',pll_hz='hop.prePllF0',
           pll_count='hop.prePllTracks',pll_conf='hop.prePllConf'),before=True)
    add('selection','    if (!win.valid) {',
        vals(win_valid='win.valid',candidate_hz='win.hz',cand_clarity='win.clarity',
             cand_snr='win.snrProm',cand_score='win.score'),before=True)
    add('selection','    double resolvedTarget = prelimTarget;',
        vals(loop_target='prelimTarget',same_note='sameNoteTrack',filtered_hz='filteredHz',
             kal_after_c='monoKalman_.x',vel_after='monoKalman_.vel',slow_votes='slowPegVotes_',
             clamp_after='repluckClampHops_',catchup_after='pegCatchupHops_',
             overlap='semitoneOverlapHops_',stretch='fletcher_.alphaB'))
    add('selection','    followContinuingOutput(result, win, *hop.activeMonoPeaks, hop.baseGate,\n                           sameNoteTrack, hop.onsetActive);',
        vals(motion_hz='motionOutputHz_',motion_age='motionOutputAge_',postdip_hz='postDipHz_',
             postdip_age='postDipAge_',follow_hz='result.mono.hz'))
    add('octave_decision','        const double measured = measuredLower(input_, hop, nsdf, publishedHz, prior, frame.rms);',
        vals(lower_prior_hz='prior',lower_measured_hz='measured'))
    add('octave_decision','        if (order == 2 && (!known || !period || nsdf.clarity < 0.94)) continue;',
        '        if (order==2) {\n'+vals(second_prior='known',second_period='period',second_clarity='nsdf.clarity >= 0.94')+
        '\n        } else {\n'+vals(third_prior='known',third_period='period')+'\n        }',before=True)
    add('strobe','    const double spectralRms = activePeaks.spectralRms;',
        vals(spectral_rms='spectralRms',dt_s='dt',clamp_before='repluckClampHops_',
             catchup_before='pegCatchupHops_',reset_seed='!sameNoteTrack || lastMonoHz_ <= 0.0 || !monoKalman_.initialized'))
    add('strobe','    const bool phaseAgrees = cleanTreble || phase.inliers >= 3;',
        vals(kal_before_c='monoKalman_.x',vel_before='monoKalman_.vel',raw_hz='rawHz',
             phase_c='phase.cents',inliers='phase.inliers',crests='phase.crests',
             clean_treble='cleanTreble',treble_hz='trebleHz',phase_agrees='phaseAgrees',
             rearm='!phaseAgrees && onsetActive && noteTrackHops_ > 14'))
    add('strobe','    const double pllPegSlew = commonNull ? 0.0 : lockIn_.pegSlewStrength();',
        vals(common_null='commonNull',slew='pllPegSlew',prelock_c='preLockCents',prelock_valid='preValidLock'))
    add('strobe','            if (!againstMotion && std::abs(shift) < 25.0 && std::abs(shift) >= 1.2) {',
        vals(settle_shift_c='shift',against_motion='againstMotion',settle_delta_c='delta'),before=True)
    add('strobe','    double detCents = cents(rawHz, prelimTarget);',
        vals(landing_c='landing',catchup='pegActiveOrCatchingUp',raw_c='detCents',clamp_enter='repluckClampHops_'))
    add('strobe','    pitchHist_[pitchHistHead_] = detCents;',vals(limited_c='detCents'),before=True)
    add('strobe','    if (landing != 0.0) fusedCents = monoKalman_.x + landing;',
        vals(median_c='medCents',lock_c='lockCents',lock_valid='hasValidLock',
             fused_c='fusedCents',power_weight='gammaSnr',active_pll='activePllCnt'),before=True)
    add('strobe','    const double prevKalX = monoKalman_.x;', vals(kal_input_c='fusedCents'))
    add('strobe','            frame.mono = tracked(corrected, target);',vals(dip_applied_hz='corrected'))
    add('strobe','        frame.mono = tracked(motionOutputHz_, newTarget);',vals(motion_applied_hz='motionOutputHz_'))
    # A probe before the next condition uniquely identifies the last test reached.
    add('strobe','double settledCarrier(const FrontEnd& in, double base, double gate, double delta) noexcept {',
        vals(carrier_stage='1',carrier_base_hz='base'))
    add('strobe','    const auto root = localSlope(in, in.end_, base);',
        vals(carrier_stage='2',carrier_level='root.level',carrier_spread='root.spread',carrier_offset_c='root.offset'))
    add('strobe','    const auto recent = localSlope(in, in.end_ - n, base);',
        vals(carrier_stage='3',recent_offset_c='recent.offset'))
    add('strobe','    const double move = root.offset - early.offset;',vals(carrier_stage='4',move_c='move'))
    add('strobe','    if (latest < 0.42 * high || low < 0.045 * high || low < n * gate * gate) return 0.0;',
        vals(carrier_stage='5'),before=True)
    add('strobe','    if (std::min(root.level, early.level) < 0.15 * std::sqrt(high / n)) return 0.0;',
        vals(carrier_stage='6'),before=True)
    add('strobe','    const bool supported = (agree > 0 && agree >= other) || (other == 0 && isolated);',
        vals(carrier_stage='supported ? 8 : 7',partial_agree='agree',partial_other='other',isolated='isolated'))
    return p.finish()
