"""Render Blackout's original procedural music and Foley to PCM WAV using NumPy."""

import argparse
import hashlib
from pathlib import Path
import sys
import wave

import numpy as np


# Support both `python tools/build_audio.py` and running as a module.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audio_catalog import BANK_SIZES, MOVEMENT_CUES, MUSIC_FILES, SURFACES, recording
from tools.audio_foley import SINGLE_CUES, render_sound
from tools.finale_score import FINALE_SCORES, render_finale
from tools.stage_score import STAGE_SCORES, render_stage


RATE = 22050
ROOT = Path(__file__).resolve().parents[1] / 'assets/audio'
RNG = np.random.default_rng(240129)


def envelope(time, duration, attack=.012, release=.08, decay=0):
    return (np.minimum(time/attack,1) * np.minimum((duration-time)/release,1)
            * np.exp(-time*decay))


def frequency(midi):
    return 440*2**((midi-69)/12)


class Mix:
    def __init__(self, length, loop=False):
        self.samples = np.zeros((round(length*RATE),2),dtype=np.float32)
        self.loop = loop

    def add(self, signal, start=0, gain=1, pan=0):
        index = round(start*RATE)
        n = len(self.samples)
        if self.loop:
            index %= n
        count = min(len(signal), max(0,n-index))
        left,right = np.sqrt(1-pan),np.sqrt(1+pan)
        self.samples[index:index+count,0] += signal[:count]*gain*left
        self.samples[index:index+count,1] += signal[:count]*gain*right
        if self.loop and count < len(signal):
            rest = signal[count:]
            self.samples[:len(rest),0] += rest*gain*left
            self.samples[:len(rest),1] += rest*gain*right

    def tone(self, start, duration, start_hz, end_hz=None, gain=.35, *,
             pan=0, attack=.01, decay=5, partials=(1,.28,.08)):
        t = np.arange(round(duration*RATE))/RATE
        end_hz = start_hz if end_hz is None else end_hz
        phase = 2*np.pi*(start_hz*t + (end_hz-start_hz)*t*t/(duration*2))
        signal = sum(weight*np.sin(phase*(i+1)) for i,weight in enumerate(partials))
        self.add(signal*envelope(t,duration,attack,min(.12,duration*.45),decay),start,gain,pan)

    def piano(self, midi, start, duration, gain, pan=0, felt=.65):
        hz = frequency(midi)
        t = np.arange(round(duration*RATE))/RATE
        partials = ((1,1,1.13),(2.003,.48,2.7),(3.011,.22,5.5),(4.024,.15,8.7),(5.05,.09,12))
        signal = sum(weight * felt**i * np.exp(-t*damping)
                     * (np.sin(2*np.pi*hz*ratio*t) + .27*np.sin(2*np.pi*hz*ratio*1.0026*t))
                     for i,(ratio,weight,damping) in enumerate(partials))
        signal *= envelope(t,duration,.013,min(duration*.51,.72))
        self.add(signal,start,gain,pan)
        for delay, reflection, reflection_pan in ((.047,.10,-.41),(.13,.07,.44),(.237,.035,-.38)):
            self.add(signal,start+delay,gain*reflection,reflection_pan)

    def strings(self, midi, start, duration, gain, pan=0, *, attack=.63):
        hz = frequency(midi)
        t = np.arange(round(duration*RATE))/RATE
        carrier = 2*np.pi*hz*t + .29*np.sin(2*np.pi*4.1*t)
        signal = sum(weight * np.sin(i * carrier) for i,weight in enumerate((1,.43,.22,.095,.04),1))
        signal += .42*np.sin(2*np.pi*hz*1.0035*t)
        shape = envelope(t,duration,min(attack,duration*.31),min(.97,duration*.49))
        self.add(signal*shape*(.92+.08*np.sin(t*2.1)),start,gain,pan)

    def pluck(self, midi, start, duration, gain, pan=0):
        hz = frequency(midi)
        t = np.arange(round(duration*RATE))/RATE
        signal = sum(np.sin(2*np.pi*hz*t*i) * np.exp(-t * (2.8+i*2.5)) / i**1.7
                     for i in range(1,7))
        self.add(signal*envelope(t,duration,.012,min(.18,duration*.35)),start,gain,pan)

    def pulse_note(self, midi, start, duration, gain, pan=0, *, color=.24):
        t = np.arange(round(duration*RATE))/RATE
        phase = 2*np.pi*frequency(midi)*t
        signal = np.sin(phase) + color*np.sin(2*phase) + color*.26*np.sin(3*phase)
        ramp = envelope(t,duration,min(.064,duration*.32),min(.13,duration*.46))
        self.add(signal*ramp,start,gain,pan)

    def ambience(self, low, high, gain, rng=RNG):
        # FFT 위상으로 생성해 루프 경계에서 같은 바람이 계속 이어진다.
        n = len(self.samples)
        hz = np.fft.rfftfreq(n,1/RATE)
        shape = (hz/(hz+low))**2/(1+(hz/high)**4)
        t = np.arange(n) / n
        for channel in range(2):
            noise = np.fft.irfft(np.fft.rfft(rng.normal(size=n))*shape,n)
            self.samples[:,channel] += noise*(.71+.29*np.sin(4*np.pi*t+channel*.4)**2) * (
                gain / max(.01,np.std(noise)))

    def save(self, relative, peak, *, rmsgain=None, mono=False):
        y = self.samples.mean(axis=1) if mono else self.samples
        if rmsgain is not None:
            y = y*rmsgain/max(1e-6,float(np.sqrt(np.mean(y*y))))
        high = float(np.max(np.abs(y)))
        y = y*min(peak/max(1e-7,high), 1 if rmsgain is not None else 10)
        target = ROOT/relative
        target.parent.mkdir(parents=True,exist_ok=True)
        with wave.open(str(target),'wb') as f:
            f.setparams((1 if mono else 2,2,RATE,0,'NONE',''))
            f.writeframes((np.clip(y,-1,1)*32767).astype('<i2').tobytes())


# One descending phrase returns in the prologue and the restored city.
# Pairs are beat offsets and notes for alternate bars of each scene.
LEADS = {
    'title': ((.2, 69), (1.23, 65), (2.66, 64)),
    'workshop': ((0, 65), (.95, 69), (2.16, 74)),
    'control': ((.3, 64), (1.69, 66), (3.22, 57)),
    'ending': ((.2, 69), (1.23, 66), (2.66, 64)),
}

MINOR = ((38,(53,57,64)),(34,(53,57,62)),(41,(53,60,64)),(36,(55,60,62)),
         (43,(53,58,62)),(34,(53,60,65)),(40,(55,62,65)),(45,(55,61,65)))
TOWER = ((38,(52,57,62)),(38,(53,57,64)),(35,(54,57,62)),(35,(54,57,64)),
         (34,(53,57,62)),(34,(53,60,64)),(40,(55,59,65)),(45,(52,55,61)))
LIGHT = ((38,(54,57,64)),(35,(54,57,62)),(43,(55,59,62)),(45,(52,57,64)),
         (38,(54,57,61)),(42,(54,57,62)),(43,(55,59,64)),(45,(55,61,64)))
WORKSHOP = ((41,(53,57,60)),(36,(52,55,62)),(38,(53,57,64)),(34,(53,58,60)),
            (41,(53,57,64)),(43,(55,58,62)),(34,(53,57,62)),(36,(52,55,60)))

SCORES = {
    'title':(57, MINOR),
    'workshop':(68, WORKSHOP), 'control':(74, TOWER), 'ending':(70, LIGHT),
}


def lead_line(mix, name, bar, start, beat, harmony):
    theme = LEADS[name]
    if bar % 4 in (1, 3):
        theme = tuple((at + .12, harmony[-1-i] + 12) for i,(at,_) in enumerate(theme))
    for i, (at,note) in enumerate(theme):
        pan = (-.27,.21,-.13)[i]
        if name=='control':
            mix.pluck(note,start+at*beat,beat*1.68,.19 if i==0 else .13,pan)
        else:
            mix.piano(note,start+at*beat,beat*2.35,.198 if i==0 else .135,pan,
                      felt=.54 if name=='title' else .83)


def rhythm(mix, name, bar, start, beat, bass, chord):
    if name == 'control':
        mix.pluck(bass+12,start,.82,.14)
        mix.pulse_note(chord[0],start+2.5*beat,.55,.054,pan=-.17)
    elif name == 'workshop':
        for at,note in ((0,bass+12),(1.25,chord[0]),(2.52,chord[1])):
            mix.pluck(note,start+at*beat,.95,.132,pan=.20)
    elif name in ('title', 'ending'):
        mix.piano(bass+12,start+.016,beat*3.45,.16,pan=-.25,felt=.5)
        if name=='ending' or bar in (2,5):
            mix.piano(chord[0],start+1.80*beat,beat*2.44,.13,pan=.26)


def score(name, bpm, chords):
    beat = 60 / bpm
    mix = Mix(4 * len(chords) * beat, loop=True)
    mix.ambience(150,1550 if name=='control' else 1050,.007)
    for bar,(bass,chord) in enumerate(chords):
        start = bar * 4 * beat
        base = .052 if name in ('title','workshop') else .082
        mix.strings(bass,start,4.55*beat,base)
        for i,note in enumerate(chord):
            mix.strings(note,start+i*.17,(4.32-i*.09)*beat,base*(.37+i*.065),(-.65,.06,.62)[i])
        lead_line(mix,name,bar,start,beat,chord)
        rhythm(mix,name,bar,start,beat,bass,chord)
    mix.save(f'music/{MUSIC_FILES[name]}', .69, rmsgain=.092)


def render_music(tracks):
    for name in tracks:
        if name in FINALE_SCORES:
            render_finale(name, MUSIC_FILES[name], Mix, RATE)
        elif name in STAGE_SCORES:
            render_stage(name, MUSIC_FILES[name], Mix, RATE)
        else:
            score(name, *SCORES[name])
    print(f'{len(tracks)} music loops rendered')


def render_effects():
    cues = [*SINGLE_CUES, *(f'{action}_{surface}'
                            for action in MOVEMENT_CUES for surface in SURFACES)]
    for cue in cues:
        for take in range(BANK_SIZES.get(cue, 1)):
            name = recording(cue, take)
            seed = int.from_bytes(hashlib.blake2s(name.encode(), digest_size=8).digest(), 'little')
            mix = Mix(2.35 if cue == 'bridge' else 1.8)
            render_sound(mix, cue, np.random.default_rng(seed), RATE)
            audible = np.flatnonzero(np.max(np.abs(mix.samples), axis=1) > .001)
            mix.samples = mix.samples[:audible[-1] + round(.038 * RATE)]
            level = .65 if cue in ('slam', 'bomb_blast', 'coil', 'boss_awake', 'carbine') else .52
            mix.save(f'sfx/{name}.wav', level, mono=True)
    print(f'{sum(BANK_SIZES.get(cue, 1) for cue in cues)} sound effects rendered')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('group', nargs='?', default='all', choices=('all', 'sfx', 'music'))
    parser.add_argument('--track', action='append', choices=MUSIC_FILES)
    options = parser.parse_args()
    group = options.group
    if options.track and group != 'music':
        parser.error('--track requires the music group')
    if group in ('all', 'music'):
        render_music(options.track or tuple(MUSIC_FILES))
    if group in ('all', 'sfx'):
        render_effects()
