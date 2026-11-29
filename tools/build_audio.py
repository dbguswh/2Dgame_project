"""Render Blackout's original procedural music and Foley to PCM WAV using NumPy."""

import argparse
import hashlib
from pathlib import Path
import sys
import wave

import numpy as np


# Support both `python tools/build_audio.py` and running as a module.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audio_catalog import BANK_SIZES, MOVEMENT_CUES, SURFACES, recording
from tools.audio_foley import SINGLE_CUES, render_sound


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

    def noise(self, start, duration, low, high, gain, *, pan=0, attack=.012, decay=6):
        n = round(duration*RATE)
        t = np.arange(n)/RATE
        spectrum = np.fft.rfft(RNG.normal(0,1,n))
        hz = np.fft.rfftfreq(n,1/RATE)
        roll = (hz / (hz+max(1,low)))**3/(1+(hz/high)**5)
        sound = np.fft.irfft(spectrum*roll,n)
        sound /= max(.01,np.max(np.abs(sound)))
        self.add(sound*envelope(t,duration,attack,min(.14,duration*.44),decay),start,gain,pan)

    def piano(self, midi, start, duration, gain, pan=0):
        hz = frequency(midi)
        t = np.arange(round(duration*RATE))/RATE
        partials = ((1,1,.97),(2.004,.33,1.9),(3.018,.16,3.4),(4.048,.09,5.4),(5.105,.055,8))
        signal = sum(weight*np.exp(-t*damping)*np.sin(2*np.pi*hz*ratio*t)
                     for ratio,weight,damping in partials)
        signal *= envelope(t,duration,.009,min(duration*.28,.48))
        self.add(signal,start,gain,pan)
        self.add(signal,start+.109,gain*.19,-pan*.9)
        self.add(signal,start+.233,gain*.12,pan+.08)

    def pad(self, midi, start, duration, gain, pan=0):
        hz = frequency(midi)
        t = np.arange(round(duration*RATE))/RATE
        carrier = 2*np.pi*hz*t
        signal = np.sin(carrier+.28*np.sin(t*3.8)) + .52*np.sin(carrier*1.003)
        signal += .17*np.sin(2*carrier+.19*np.sin(t*2))
        self.add(signal*envelope(t,duration,min(.9,duration*.4),min(.95,duration*.4)),
                 start,gain,pan)

    def ambience(self, low, high, gain):
        # FFT 위상으로 생성해 루프 경계에서 같은 바람이 계속 이어진다.
        n = len(self.samples)
        hz = np.fft.rfftfreq(n,1/RATE)
        shape = (hz/(hz+low))**2/(1+(hz/high)**4)
        for channel in range(2):
            noise = np.fft.irfft(np.fft.rfft(RNG.normal(size=n))*shape,n)
            self.samples[:,channel] += noise * (gain / max(.01,np.std(noise)))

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


# Bass and upper harmony for each bar. The short falling motif in the menu
# reappears with different spacing and orchestration throughout the city.
MINOR = ((38,(53,57,62)),(34,(53,57,60)),(41,(53,57,60)),(36,(52,55,60)),
         (38,(53,57,62)),(34,(53,58,62)),(36,(55,60,64)),(33,(52,57,61)))
CLINICAL = ((42,(57,61,64)),(38,(54,57,64)),(40,(56,59,64)),(37,(56,61,64)),
            (42,(57,61,66)),(45,(57,61,64)),(38,(54,57,61)),(37,(56,59,64)))
MACHINE = ((40,(55,59,64)),(36,(55,60,64)),(38,(54,57,62)),(40,(55,59,64)),
          (40,(55,62,64)),(36,(55,60,64)),(35,(54,57,63)),(35,(54,59,63)))
LIGHT = ((38,(54,57,62)),(35,(54,59,62)),(43,(55,59,62)),(45,(57,61,64)),
         (38,(54,57,62)),(47,(54,59,62)),(43,(55,57,62)),(45,(57,61,66)))

SCORES = {
    'title':(58,MINOR), 'residential':(76,MINOR), 'hospital':(67,CLINICAL),
    'substation':(92,MACHINE), 'tower':(62,MACHINE), 'boss':(112,MINOR + CLINICAL),
    'workshop':(65,LIGHT), 'control':(69,CLINICAL), 'ending':(72,LIGHT),
}


def score(name, bpm, chords):
    beat = 60/bpm
    mix = Mix(4*len(chords)*beat,loop=True)
    mix.ambience(100,1300 if name in ('title','hospital','tower') else 950,.009)
    for bar,(bass,chord) in enumerate(chords):
        start = bar*4*beat
        weight = .068 if name in ('title','workshop','ending') else .095
        mix.pad(bass,start,4.64*beat,weight)
        for i,note in enumerate(chord):
            mix.pad(note,start+i*.12,4.45*beat,weight*.32,(-.6,0,.55)[i])

        if name in ('title','workshop','ending'):
            phrase = (0,.85,1.72,2.8) if bar%2==0 else (0,1.5,3.1)
            notes = (chord[2]+12,chord[1]+12,chord[0]+12,chord[2])
            for i,offset in enumerate(phrase):
                mix.piano(notes[i],start+offset*beat,2.45*beat,.12 if i==0 else .083,(-.28,.31,-.37,.37)[i])
            if bar in (0,2,4,6):
                mix.piano(bass+12,start+.04,3.7*beat,.092,-.21)
        elif name in ('residential','control'):
            for i,offset in enumerate((0,1.48,2.72)):
                mix.piano(chord[(i+bar)%3]+(12 if i==1 else 0),start+offset*beat,1.8*beat,.09,(-.4,.34,.11)[i])
            for offset in ((0,2.5) if bar%2 else (0,2)):
                mix.tone(start+offset*beat,.46,79,45,.089,decay=9)
        elif name in ('hospital','tower'):
            mix.piano(chord[2]+12,start+(.6 if bar%2 else 0)*beat,3.3*beat,.065,-.37)
            if bar%2:
                mix.tone(start+2.25*beat,.34,523,506,.035,pan=.56,decay=6,partials=(1,.09))
            mix.noise(start+1.7*beat,1.1*beat,390,1300,.067,pan=(-1)**bar*.55,attack=.22,decay=.32)
            if name=='tower':mix.tone(start,.65,89,46,.114,attack=.04,decay=4)
        else:
            offsets = (0,.75,1.5,2,2.75,3.5) if name=='boss' else (0,1.5,2.5,3.5)
            for i,offset in enumerate(offsets):
                kick = .155 if i in (0,3) else .081
                mix.tone(start+offset*beat,.27,96,42,kick,decay=13)
                mix.noise(start+offset*beat+.04,.17,500,2200,kick*.46,pan=(-1)**i*.4,decay=14)
                midi = bass if i%3!=2 else bass+7
                mix.tone(start+offset*beat,.38,frequency(midi),gain=.092,pan=(-1)**i*.12,decay=4)
            if bar%2==0:
                offset = 2.45 if bar>=8 else 1.25
                mix.piano(chord[2]+12,start+offset*beat,1.7*beat,.074,.35)
    mix.save(f'music/{name}.wav',.78,rmsgain=.115)


def render_effects():
    cues = [*SINGLE_CUES, *(f'{action}_{surface}'
                            for action in MOVEMENT_CUES for surface in SURFACES)]
    for cue in cues:
        for take in range(BANK_SIZES.get(cue, 1)):
            name = recording(cue, take)
            seed = int.from_bytes(hashlib.blake2s(name.encode(), digest_size=8).digest(), 'little')
            mix = Mix(1.8)
            render_sound(mix, cue, np.random.default_rng(seed), RATE)
            audible = np.flatnonzero(np.max(np.abs(mix.samples), axis=1) > .001)
            mix.samples = mix.samples[:audible[-1] + round(.038 * RATE)]
            level = .65 if cue in ('slam', 'bomb_blast', 'coil', 'boss_awake') else .52
            mix.save(f'sfx/{name}.wav', level, mono=True)
    print(f'{sum(BANK_SIZES.get(cue, 1) for cue in cues)} sound effects rendered')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('group', nargs='?', default='all', choices=('all', 'sfx', 'music'))
    group = parser.parse_args().group
    if group in ('all', 'music'):
        for track, (bpm, harmony) in SCORES.items():
            score(track, bpm, harmony)
        print(f'{len(SCORES)} music loops rendered')
    if group in ('all', 'sfx'):
        render_effects()
