"""Music beds built from voiced harmonies and a shared pulse per stage."""

from itertools import groupby

import numpy as np


# Each bar is a complete voicing, from bass to inner/upper voices.
CANAL = (
    (40,47,55,59), (40,47,54,59), (36,43,55,59), (38,45,54,57),
    (40,47,55,59), (40,47,55,62), (33,45,52,60), (35,47,54,57),
    (40,47,55,59), (43,50,55,59), (36,43,52,60), (38,45,54,57),
    (33,45,55,60), (36,43,55,59), (35,47,54,57), (40,47,55,59),
)
WARD = (
    (37,44,52,56), (37,44,51,56), (38,45,54,57), (37,44,52,56),
    (33,45,52,59), (42,49,52,57), (40,47,54,56), (44,47,51,56),
    (37,44,52,56), (38,45,54,57), (44,47,51,56), (37,44,52,56),
)
GRID = (
    (41,48,53,56), (41,48,53,58), (42,49,54,57), (39,46,55,58),
    (41,48,53,56), (44,51,56,60), (37,49,53,56), (36,48,52,55),
    (41,48,53,56), (39,46,55,58), (42,49,54,57), (41,48,53,56),
    (37,49,53,56), (34,46,53,58), (36,48,52,55), (41,48,53,56),
)
ASCENT = (
    (38,45,53,57), (38,45,55,60), (34,46,53,57), (36,48,55,60),
    (38,45,53,57), (41,48,57,60), (43,50,55,62), (45,52,57,61),
    (38,45,53,57), (34,46,53,62), (43,50,58,62), (45,52,57,61),
    (38,45,53,57), (34,46,53,58), (45,52,57,61), (38,45,53,57),
)
BATTLE = (
    (38,45,53,57), (38,45,55,60), (39,46,55,58), (38,45,53,57),
    (34,46,53,57), (43,50,55,62), (45,52,57,61), (38,45,53,57),
    (38,45,57,62), (41,48,57,60), (39,46,55,58), (38,45,53,62),
    (34,46,58,62), (43,50,55,62), (45,52,57,61), (38,45,53,57),
)

# The weighted accents shape the entire harmony, so rhythm and pitch move together.
STAGE_SCORES = {
    'residential': (104, 4, CANAL),
    'hospital': (101, 5, WARD),
    'substation': (122, 3.5, GRID),
    'tower': (99, 3, ASCENT),
    'boss': (132, 4, BATTLE),
}
PULSES = {
    # Beat positions and weights, sustained floor, depth and width in beats.
    'residential': (((0,1), (1.50,.78), (2.75,.83)), .57, .47, .23),
    'hospital': (((0,1), (1.75,.58), (3.60,.79)), .62, .38, .39),
    'substation': (((0,1), (.50,.51), (1.35,.84), (2,.64), (2.65,.88), (3.12,.41)), .37,.66,.17),
    'tower': (((0,1), (1.45,.71), (2.25,.43)), .68,.34,.31),
    'boss': (((0,1), (.75,.62), (1.50,.85), (2.25,.65), (3,.97)), .37,.69,.19),
}
TIMBRES = {
    # Harmonic levels, slight beating, and how gently the notes enter and leave.
    'residential': ((1,.34,.12,.06), .0012, .13, .15),
    'hospital': ((1,.09,.28,.04), .0025, .24, .22),
    'substation': ((1,.46,.24,.13), .0009, .075, .09),
    'tower': ((1,.25,.21,.05), .0019, .21, .19),
    'boss': ((1,.37,.18,.09), .0014, .110, .13),
}


def color_voice(rate, frames, pitch, timbre):
    partials, detune, attack, release = timbre
    t = np.arange(frames) / rate
    fundamental = 440 * 2 ** ((pitch - 69) / 12)
    phase = 2 * np.pi * fundamental * t
    harmonics = sum(
        weight * np.sin(phase * i) / np.sqrt(1 + (fundamental * i / 820) ** 8)
        for i, weight in enumerate(partials, 1)
    )
    signal = harmonics + .24 * np.sin(phase * (1 + detune))
    length = frames / rate
    rise = np.minimum(t / min(attack, length * .32), 1)
    fall = np.minimum((length-t) / min(release, length * .42), 1)
    return signal * np.sin(rise*np.pi/2)**2 * np.sin(fall*np.pi/2)**2


def pulse_envelope(name, beats, meter, bars):
    accents, floor, depth, width = PULSES[name]
    within = np.remainder(beats, meter)
    phase = np.zeros_like(beats)
    for onset, accent in accents:
        distance = np.remainder(within-onset+meter*.5, meter)-meter*.5
        wave = np.exp(-.5*(distance/width)**2)
        phase = np.maximum(phase, wave*accent)
    # Let the second half of the phrase grow, then release into the loop.
    arc = .88 + .12 * np.sin(np.pi * beats/(meter*bars))**2
    return (floor + depth*phase) * arc


def render_stage(name, filename, mix_type, rate):
    bpm, meter, chart = STAGE_SCORES[name]
    beat = 60 / bpm
    bar_frames = meter * beat * rate
    mix = mix_type(len(chart) * meter * beat)
    voice_levels = (.41, .23, .15, .12)
    voice_pans = (0, -.14, .24, -.28)
    timbre = TIMBRES[name]
    for pitches, gain, pan in zip(zip(*chart), voice_levels, voice_pans):
        first = 0
        for pitch, run in groupby(pitches):
            last = first+sum(1 for _ in run)
            start, end = round(first*bar_frames), round(last*bar_frames)
            signal = color_voice(rate, end-start, pitch, timbre)
            mix.add(signal, start/rate, gain, pan)
            first = last
    beat_times = np.arange(len(mix.samples)) / (rate*beat)
    mix.samples *= pulse_envelope(name, beat_times, meter, len(chart))[:,None]
    # The same short fade on both edges prevents a click at the repeat point.
    edge = round(.108 * rate)
    window = np.sin(np.linspace(0, np.pi/2, edge))**2
    mix.samples[:edge] *= window[:,None]
    mix.samples[-edge:] *= window[::-1,None]
    mix.save(f'music/{filename}', .55, rmsgain=.09 if name!='boss' else .101)
