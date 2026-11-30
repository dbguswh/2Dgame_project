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
AFTERGLOW = (
    (38,45,54,62), (43,50,55,62), (47,54,57,62), (45,52,57,64),
    (38,45,54,64), (43,50,59,62), (40,47,55,59), (45,52,57,61),
    (38,45,54,62), (42,49,57,62), (43,50,55,59), (38,45,54,62),
)

# The weighted accents shape the entire harmony, so rhythm and pitch move together.
STAGE_SCORES = {
    'residential': (104, 4, CANAL),
    'hospital': (101, 5, WARD),
    'substation': (122, 3.5, GRID),
    'tower': (116, 3, ASCENT),
    'boss': (146, 4, BATTLE),
    'tower_clear': (88, 4, AFTERGLOW),
}
PULSES = {
    # Beat positions and weights, sustained floor, depth and width in beats.
    'residential': (((0,1), (1.50,.78), (2.75,.83)), .57, .47, .23),
    'hospital': (((0,1), (1.75,.58), (3.60,.79)), .62, .38, .39),
    'substation': (((0,1), (.50,.51), (1.35,.84), (2,.64), (2.65,.88), (3.12,.41)), .37,.66,.17),
    'tower': (((0,1), (.75,.49), (1.50,.84), (2.25,.62)), .47,.51,.24),
    'boss': (((0,1), (.5,.63), (1.25,.88), (2,.95), (2.75,.58), (3.5,.76)), .32,.71,.15),
    'tower_clear': (((0,1), (2,.6)), .83,.22,.52),
}
TIMBRES = {
    # Harmonic levels, slight beating, and how gently the notes enter and leave.
    'residential': ((1,.34,.12,.06), .0012, .13, .15),
    'hospital': ((1,.09,.28,.04), .0025, .24, .22),
    'substation': ((1,.46,.24,.13), .0009, .075, .09),
    'tower': ((1,.29,.24,.065), .0019, .15, .145),
    'boss': ((1,.38,.22,.12), .0014, .09, .103),
    'tower_clear': ((1,.42,.18,.035), .0020, .27, .30),
}
DRIVE_TIMBRE = ((1,.53,.21,.12), .0013, .044, .076)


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


def drum(rate, weight):
    time = np.arange(round(.28*rate)) / rate
    # Soft, pitched floor drum. Keep the upper register free for combat cues.
    phase = 2*np.pi*(52*time+34*.042*(1-np.exp(-time/.042)))
    body = np.sin(phase) + .24*np.sin(phase*2.02) + .08*np.sin(phase*2.93)
    attack = np.sin(np.minimum(time/.036,1)*np.pi/2)**2
    tail = np.minimum((.28-time)/.071,1)*np.exp(-time*13.5)
    return weight*body*attack*tail


def add_finale_drive(name, mix, rate, beat, meter, chart):
    for bar, (root, fifth, _, _) in enumerate(chart):
        start = bar*meter*beat
        if name=='tower':
            notes = ((.16,root,.57,.125), (.96,root,.42,.086),
                     (1.65,fifth,.46,.105), (2.39,root+12,.43,.077))
            hits = ((.07,.15), (1.56,.095)) if bar%4 in (2,3) else ((.07,.11),)
        else:
            notes = ((.11,root,.37,.22), (.61,root,.34,.146),
                     (1.12,fifth,.38,.151), (1.68,root,.26,.138),
                     (2.09,root,.40,.209), (2.64,root+12,.37,.15),
                     (3.15,fifth,.31,.162), (3.63,root,.30,.151))
            hits = ((.10,.46), (1.26,.19), (2.06,.38), (3.28,.19))
            if bar%4==3:
                hits = (*hits[:3], (2.78,.24), (3.36,.27))
        for offset,pitch,duration,level in notes:
            frames = round(duration*beat*rate)
            mix.add(color_voice(rate,frames,pitch,DRIVE_TIMBRE),start+offset*beat,level)
        for offset,weight in hits:
            mix.add(drum(rate,weight),start+offset*beat)


def render_stage(name, filename, mix_type, rate):
    bpm, meter, chart = STAGE_SCORES[name]
    beat = 60 / bpm
    bar_frames = meter * beat * rate
    mix = mix_type(len(chart) * meter * beat)
    voice_levels = (.41, .23, .15, .12)
    if name=='tower_clear':
        voice_levels = (.30, .23, .19, .20)
    elif name in ('tower','boss'):
        voice_levels = (.32, .18, .14, .103)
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
    if name in ('tower','boss'):
        add_finale_drive(name,mix,rate,beat,meter,chart)
    # The same short fade on both edges prevents a click at the repeat point.
    edge = round(.108 * rate)
    window = np.sin(np.linspace(0, np.pi/2, edge))**2
    mix.samples[:edge] *= window[:,None]
    mix.samples[-edge:] *= window[::-1,None]
    level = {'tower':.098, 'boss':.108, 'tower_clear':.084}.get(name,.09)
    mix.save(f'music/{filename}', .55, rmsgain=level)
