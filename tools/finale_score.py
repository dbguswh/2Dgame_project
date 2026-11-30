"""Three separately composed pieces for entering, fighting and leaving the tower arena."""

import numpy as np


# Root, then an independent cello phrase for each two-bar group.
ASCENT = (
    (40,(52,53,55,57,55,53)),
    (41,(53,57,60,57,55,53)),
    (40,(52,55,59,60,59,55)),
    (38,(50,52,53,57,53,52)),
    (36,(48,52,55,60,55,52)),
    (41,(53,55,57,64,60,57)),
    (35,(47,53,56,59,56,53)),
    (40,(52,55,59,53,52)),
)

# Beat, MIDI note and held beats. Low C-minor riffs with a tritone in the attack phrase.
RIFFS = (
    ((0,36,.38),(.50,36,.31),(1.12,39,.28),(1.53,42,.27),(2,41,.40),
     (2.64,36,.23),(3.06,34,.31),(3.58,36,.28)),
    ((0,36,.57),(.77,36,.23),(1.25,43,.36),(1.78,42,.26),(2.26,39,.28),
     (2.75,41,.29),(3.23,36,.54)),
    ((0,32,.56),(.76,44,.31),(1.24,39,.30),(1.72,43,.32),(2.25,41,.44),
     (2.92,39,.31),(3.54,36,.32)),
    ((0,38,.40),(.61,38,.28),(1.09,41,.30),(1.62,44,.32),(2.09,43,.40),
     (2.75,42,.37),(3.33,35,.56)),
)
FIGHT_FORM = (0,1,0,3,2,2,1,3,0,0,1,3,2,1,3,0)

# Solo piano in G major. Bass, inner notes and a written treble phrase per bar.
RELIEF = (
    (43,(55,59,62),(59,62,67,69)), (47,(54,59,62),(71,69,67)),
    (48,(55,60,64),(64,67,72,71)), (50,(57,60,66),(69,66,64,62)),
    (43,(55,59,62),(62,67,71)), (40,(55,59,64),(76,74,71,67)),
    (48,(55,60,64),(67,64,60)), (50,(54,57,62),(62,66,69,74)),
    (43,(55,59,62),(71,74,79)), (45,(57,60,64),(76,72,69,67)),
    (48,(55,60,64),(64,67,72)), (50,(54,57,62),(71,69,66)),
    (43,(55,59,62),(67,62,59,55)),
)


def cello(rate, note, width, swell):
    time = np.arange(round(width*rate)) / rate
    frequency = 440 * 2**((note-69)/12)
    vibrato = .235*np.sin(2*np.pi*4.35*time)*np.minimum(time/.35,1)
    phase = 2*np.pi*frequency*time + vibrato - .08*(1-np.exp(-time/.071))
    body = sum(
        level*np.sin(phase*harmonic)
        for harmonic,level in enumerate((1,.31,.55,.14,.114,.07),1)
    )
    # The growl develops under the note and the bow releases before the next phrase.
    rise = np.minimum(time/min(width*.4,swell),1)
    fall = np.minimum((width-time)/min(width*.35,.19),1)
    return body*np.sin(rise*np.pi/2)**2*np.sin(fall*np.pi/2)**2*(.78+.22*rise)


def ascent(mix, rate, beat):
    lead_times = (0,.77,1.52,2.49,3.76,4.69)
    lengths = (.74,.72,.89,1.14,.83,1.06)
    for i,(root, notes) in enumerate(ASCENT):
        start = i*6*beat
        mix.add(cello(rate,root,5.85*beat,.49),start,.113)
        if i%2:
            mix.add(cello(rate,root+7,3*beat,.54),start+2.20*beat,.051,.32)
        for j,(at,width,note) in enumerate(zip(lead_times,lengths,notes)):
            level = (.15,.114,.125,.17,.13,.111)[j]
            mix.add(cello(rate,note,width*beat,.137),start+at*beat,level,-.21)


def drum(rate, rng, kind):
    duration, base, bend, damping, color = {
        'floor': (.36, 54, 46, 12, 265),
        'tom': (.24, 91, 54, 15, 406),
        'rim': (.14, 156, 36, 28, 680),
    }[kind]
    time = np.arange(round(duration*rate))/rate
    phase = 2*np.pi*(base*time+bend*.031*(1-np.exp(-time/.031)))
    skin = np.sin(phase)+.31*np.sin(phase*1.58)+.14*np.sin(phase*2.16)
    frequency = np.fft.rfftfreq(len(time),1/rate)
    noise = np.fft.rfft(rng.standard_normal(len(time)))
    band = (frequency/(frequency+85))**2 / (1+(frequency/color)**8)
    snap = np.fft.irfft(noise*band,len(time))
    snap /= max(np.std(snap), .001)
    attack = np.minimum(time/.012,1)**2
    fall = np.minimum((duration-time)/.052,1)*np.exp(-time*damping)
    return (skin + snap*(.08 if kind=='floor' else .32))*attack*fall


def distorted_bass(rate, note, width):
    time = np.arange(round(width*rate))/rate
    hz = 440 * 2**((note-69)/12)
    phase = 2*np.pi*hz*time
    raw = np.sin(phase) + .26*np.sin(phase*2) + .20*np.sin(phase*3)
    drive = np.tanh(1.15*raw)
    attack = np.minimum(time/.016,1)**2
    release = np.minimum((width-time)/min(.055,width*.37),1)**2
    return drive*attack*release*(.75+.25*np.exp(-time*12))


def fight(mix, rate, beat):
    rng = np.random.default_rng(73561)
    skins = {kind: [drum(rate,rng,kind) for _ in range(3)]
             for kind in ('floor','tom','rim')}
    for i,riff in enumerate(FIGHT_FORM):
        start = i*4*beat
        for j,(at,note,width) in enumerate(RIFFS[riff]):
            mix.add(distorted_bass(rate,note,width*beat),start+at*beat,.24 if j%4==0 else .185)
        hits = ((0,'floor',.47),(.78,'tom',.175),(1.5,'rim',.22),
                (2.02,'floor',.37),(2.74,'tom',.20),(3.25,'rim',.235))
        if i%4==3:
            hits = (*hits[:4],(2.75,'tom',.23),(3.25,'tom',.23),(3.58,'rim',.25))
        for j,(at,kind,weight) in enumerate(hits):
            pan = 0 if kind=='floor' else -.26 if j%2 else .23
            mix.add(skins[kind][(i+j)%3],start+at*beat,weight,pan)


def relief(mix, rate, beat):
    for i,(root,inner,melody) in enumerate(RELIEF):
        start = i*4*beat
        mix.piano(root,start,2.2*beat,.112,-.26,felt=.59)
        for j,note in enumerate(inner):
            mix.piano(note,start+(.10+j*.104)*beat,2.25*beat,.067,-.20,felt=.63)
        shape = ((.36,.99),(1.35,.82),(2.33,1.05),(3.25,.72)) if i%2==0 else (
            (.18,1.25),(1.61,.82),(2.72,1.24),(3.53,.45))
        for j,((at,width),note) in enumerate(zip(shape,melody)):
            level = (.176,.146,.167,.127)[j]
            mix.piano(note,start+at*beat,width*beat,level,.22,felt=.64)


FINALE_SCORES = {
    'tower': (112, len(ASCENT)*6, .093, ascent),
    'boss': (152, len(FIGHT_FORM)*4, .109, fight),
    'tower_clear': (85, len(RELIEF)*4, .080, relief),
}


def render_finale(name, filename, mix_type, rate):
    bpm, beats, level, arrange = FINALE_SCORES[name]
    beat = 60/bpm
    mix = mix_type(beats*beat)
    arrange(mix,rate,beat)
    width = round(.048*rate)
    fade = np.sin(np.linspace(0,np.pi/2,width))**2
    mix.samples[:width] *= fade[:,None]
    mix.samples[-width:] *= fade[::-1,None]
    mix.save(f'music/{filename}', .58, rmsgain=level)
