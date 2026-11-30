"""Original music for the four playable areas and the tower battle."""

import numpy as np


# (bass MIDI note, melody MIDI notes). Rests and note lengths belong to each arrangement.
CANAL = (
    (40,(64,67,71,67)), (36,(64,67,69,64)), (35,(62,67,71,74)), (38,(69,67,66,62)),
    (40,(64,67,71,76)), (33,(72,71,69,64)), (36,(67,64,62,60)), (35,(63,66,71,69)),
    (40,(64,71,74,71)), (36,(72,67,64,67)), (43,(67,71,74,76)), (42,(74,69,66,62)),
    (33,(64,69,72,71)), (36,(67,64,62,60)), (35,(63,66,69,71)), (40,(67,66,64)),
)
WARD = (
    (37,(61,64,63)), (37,(68,64,61)), (38,(62,66,64)), (37,(61,59,56)),
    (33,(57,61,64)), (42,(66,64,61)), (40,(59,64,68)), (44,(63,59,56)),
    (37,(61,64,68)), (38,(69,66,62)), (44,(63,59,60)), (37,(61,64)),
)
GRID = (
    (41,(53,60,63)), (41,(53,56,60)), (42,(54,61,65)), (39,(55,58,63)),
    (41,(60,63,65)), (44,(56,60,63)), (37,(56,61,65)), (36,(55,60,64)),
    (41,(53,56,60)), (39,(55,58,62)), (42,(54,61,66)), (41,(60,56,53)),
    (37,(53,56,61)), (34,(53,58,61)), (36,(55,60,64)), (41,(56,53)),
)
ASCENT = (
    (38,(62,65,69)), (38,(69,72,74)), (34,(65,69,70)), (36,(67,69,72)),
    (38,(62,65,69)), (41,(72,69,65)), (43,(67,70,74)), (45,(69,64,61)),
    (38,(74,72,69)), (34,(70,69,65)), (43,(67,70,74)), (45,(73,69,64)),
    (38,(62,65,69)), (34,(70,74,77)), (45,(76,73,69)), (38,(65,62)),
)
BATTLE = (
    (38,(62,65,69,72)), (38,(74,72,69,65)), (39,(63,67,70,67)), (38,(69,65,62,65)),
    (34,(70,69,65,62)), (43,(67,70,74,77)), (45,(76,73,69,67)), (38,(65,64,62,69)),
    (38,(74,77,81,84)), (41,(81,77,72,69)), (39,(75,70,67,63)), (38,(65,69,74,77)),
    (34,(77,74,70,65)), (43,(67,70,74,77)), (45,(76,73,69,67)), (38,(65,62)),
)


def play(mix, rate, voice, pitch, at, length, gain, pan=0):
    t = np.arange(round(length * rate)) / rate
    fundamental = 440 * 2 ** ((pitch - 69) / 12)
    phase = 2 * np.pi * fundamental * t
    if voice == 'nylon':
        # A muted bridge keeps the upper partials out of the foot-contact range.
        signal = sum(
            weight * np.exp(-t * decay) * np.sin(phase * i * (1 + .0007 * i))
            / np.sqrt(1 + (fundamental * i / 1110) ** 8)
            for i, (weight, decay) in enumerate(((1, 1.8), (.48, 3.3), (.22, 6.7),
                                                (.31, 7.4), (.11, 11.5)), 1)
        )
        attack, release = .020, .104
    elif voice == 'reed':
        air = phase + .088 * np.sin(2 * np.pi * 3.4 * t)
        signal = np.sin(air) + .24 * np.sin(air * 3) + .14 * np.sin(air * 2)
        signal *= .90 + .10 * np.sin(2 * np.pi * 1.9 * t)
        attack, release = .125, .245
    elif voice == 'coil':
        bite = .52 * np.exp(-t * 5) + .20
        signal = np.sin(phase + bite * np.sin(phase * 2)) + .19 * np.sin(phase * 2)
        attack, release = .039, .087
    elif voice == 'bow':
        bend = .075 * np.sin(2 * np.pi * 4.6 * t)
        signal = np.sin(phase + bend) + .23 * np.sin(phase * 2.005 + bend)
        signal += .16 * np.sin(phase * 1.0024) + .09 * np.sin(phase * 3)
        attack, release = .115, .176
    else:
        # The low pulse is pitched and rounded, leaving the hard attacks to game sounds.
        signal = np.sin(phase) + .24 * np.sin(phase * 2) + .072 * np.sin(phase * 3)
        attack, release = .066, .132
    fade_in = np.sin(np.minimum(t / min(attack, length * .33), 1) * np.pi / 2) ** 2
    fade_out = np.sin(np.minimum((length - t) / min(release, length * .44), 1) * np.pi / 2) ** 2
    mix.add(signal * fade_in * fade_out, at, gain, pan)


def line(mix, rate, voice, notes, pattern, start, beat, gain, pan=0):
    for note, (offset, width, accent) in zip(notes, pattern):
        play(mix, rate, voice, note, start + offset * beat, width * beat, gain * accent, pan)


def canal(mix, rate, bar, start, beat, root, figure):
    lead = ((.26,.59,1), (1.23,.69,.84), (2.36,.56,.90), (3.16,.65,.69))
    if bar % 4 == 3:
        lead = ((.15,.65,1), (1.03,.45,.78), (1.72,.85,.93), (3,.83,.74))
    line(mix, rate, 'nylon', figure, lead, start, beat, .17, -.22)
    bass_notes = (root, root+7, root+12, root)
    picking = ((0,.67,1), (.78,.56,.62), (1.68,.47,.71), (2.53,1.16,.87))
    line(mix, rate, 'bass', bass_notes, picking, start, beat, .20)
    if bar % 4 in (1,2):
        play(mix,rate,'nylon',figure[-1]-12,start+3.06*beat,.79*beat,.084,.28)


def ward(mix, rate, bar, start, beat, root, figure):
    cells = ((0,1.36,1),(2.16,.82,.75),(3.88,.82,.86))
    line(mix,rate,'bass',(root,root,root+12),cells,start,beat,.22)
    phrase = ((.64,1.13,1),(2.49,.73,.76),(3.63,1.12,.88))
    if bar%4==2:
        phrase = ((.38,1.05,1),(1.87,1.28,.81),(4.13,.71,.78))
    line(mix,rate,'reed',figure,phrase,start,beat,.146,.29 if bar%2 else -.29)
    if bar in (1,4,5,7,10):
        play(mix,rate,'bow',root+19,start+1.02*beat,2.72*beat,.067,-.21)


def grid(mix, rate, bar, start, beat, root, figure):
    group = ((0,.38,1),(.50,.45,.59),(1.17,.29,.73),(1.59,.48,.87),
             (2.32,.36,.74),(2.86,.47,.71))
    pitches = (root,root,root+12,root,root+7,root+12)
    line(mix,rate,'coil',pitches,group,start,beat,.245)
    if bar in (7,15):
        phrase = ((.48,.85,1),(1.74,1.44,.70))
    elif bar%2:
        phrase = ((.83,.61,.79),(1.88,.35,1),(2.55,.57,.77))
    else:
        phrase = ((.79,.41,.89),(1.92,.71,1),(2.78,.52,.71))
    line(mix,rate,'coil',figure,phrase,start,beat,.127,.26 if bar%2 else -.25)
    if bar in (3,6,10,13):
        play(mix,rate,'bass',root,start+2.02*beat,1.22*beat,.072)


def ascent(mix, rate, bar, start, beat, root, figure):
    # In 6/8 the three rising notes lead toward the tower chamber.
    foundation = ((0,1.23,1),(1.50,.63,.62),(2.25,.61,.83))
    line(mix,rate,'bass',(root,root+12,root),foundation,start,beat,.19)
    phrase = ((.17,.63,.88),(.97,.57,.92),(1.64,1.21,1))
    line(mix,rate,'bow',figure,phrase,start,beat,.18,-.19)
    if bar%4 in (1,2):
        play(mix,rate,'bow',root+19,start+.47*beat,1.48*beat,.063,.29)


def battle(mix, rate, bar, start, beat, root, figure):
    pulse = ((0,.36,1),(.50,.30,.69),(.93,.42,.73),(1.50,.31,.89),
             (2,.37,1),(2.50,.38,.63),(3,.33,.80),(3.50,.37,.69))
    if bar in (3,7,11,15):
        pulse = (*pulse[:6],(3, .77, .92))
    pitches = tuple(root+(12 if i%4==2 else 0) for i in range(len(pulse)))
    line(mix,rate,'coil',pitches,pulse,start,beat,.222)
    phrase = ((.12,.63,.94),(.94,.63,.86),(1.81,.68,1),(2.79,.92,.85))
    if bar%4==1:
        phrase = ((.33,.50,.86),(1.31,.52,1),(2.23,.52,.78),(3.10,.76,.9))
    line(mix,rate,'bow',figure,phrase,start,beat,.164,-.17)
    if bar in (5,6,8,9,12,13,14):
        line(mix,rate,'reed',(figure[0]-12,figure[1]-12),((.55,.44,.75),(2.61,.44,1)),
             start,beat,.060,.31)


STAGE_SCORES = {
    'residential': (106,4,CANAL,canal),
    'hospital': (108,5,WARD,ward),
    'substation': (124,3.5,GRID,grid),
    'tower': (100,3,ASCENT,ascent),
    'boss': (134,4,BATTLE,battle),
}


def render_stage(name, filename, mix_type, rate):
    bpm, meter, chart, arrange = STAGE_SCORES[name]
    beat = 60 / bpm
    mix = mix_type(len(chart) * meter * beat, loop=True)
    for bar, (root, figure) in enumerate(chart):
        arrange(mix, rate, bar, bar * meter * beat, beat, root, figure)
    mix.save(f'music/{filename}', .58, rmsgain=.101 if name!='boss' else .11)
