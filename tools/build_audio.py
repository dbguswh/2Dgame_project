"""Render Blackout's original procedural music and Foley to PCM WAV using NumPy."""

from pathlib import Path
import wave

import numpy as np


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


def clang(mix, start, duration, root, gain):
    for i,ratio in enumerate((1,1.49,2.15,2.82)):
        mix.tone(start+i*.0018,duration,root*ratio,root*ratio*.994,
                 gain/(i+1.7),attack=.003,decay=7+i*5,partials=(1,))


def whoosh(mix, duration, high, low, gain):
    mix.noise(0,duration,310,high,gain,attack=duration*.38,decay=2.8)
    mix.tone(duration*.31,duration*.62,high*.34,low,gain*.39,attack=.009,decay=6)


def chord(mix, notes, *, delay=.075, gain=.30, start=0):
    for i,midi in enumerate(notes):
        mix.piano(midi,start+delay*i,.69,gain*(1-.13*i),(-1)**i*.25)


def cue(name):
    mix = Mix(2.2)
    if name == 'title_move':
        mix.tone(0, .057, 710, 660, .27, attack=.004, decay=37, partials=(1,))
        mix.tone(0, .025, 1370, 1140, .11, attack=.002, decay=63, partials=(1,))
    elif name == 'guide_depart':
        mix.tone(0, .36, frequency(69), gain=.31, attack=.042, decay=5.4, partials=(1,.13))
        mix.tone(.16, .43, frequency(74), gain=.29, attack=.035, decay=5.7, partials=(1,.10))
        mix.tone(.17, .31, frequency(86), gain=.030, attack=.046, decay=7, partials=(1,))
    elif name in ('ui_move','ui_ok','deny','page','foot','foot_run','jump','land'):
        if name=='page':
            mix.noise(0,.24,620,3600,.61,attack=.054,decay=6)
            mix.noise(.09,.11,1300,5200,.22,attack=.035,decay=9)
        elif name in ('foot','foot_run','land'):
            hard = name!='foot'
            mix.noise(0,.14,150,2200,.55 if hard else .41,attack=.005,decay=21)
            mix.tone(0,.14,135 if hard else 178,68,.35,decay=20)
        elif name=='jump':whoosh(mix,.18,1250,390,.57)
        else:
            hz = {'ui_move':440,'ui_ok':590,'deny':165}[name]
            mix.tone(0,.14,hz,hz*(.7 if name=='deny' else 1.17),.5,decay=13)
            if name=='ui_ok':mix.tone(.074,.19,840,890,.27,decay=12)
    elif name in ('blade','blade_second','blade_spin','blade_air','blade_dash','dash_return','blade_heavy'):
        settings = {'blade':(.23,4000,190,.83),'blade_second':(.30,3300,128,.94),
                    'blade_spin':(.38,4900,130,.96),'blade_air':(.24,4900,285,.80),
                    'blade_dash':(.28,2500,118,.93),'dash_return':(.2,3100,245,.72),
                    'blade_heavy':(.39,2750,64,1.)}
        duration,high,low,gain=settings[name]
        whoosh(mix,duration,high,low,gain)
        clang(mix,.044,.25,660 if name=='blade_air' else 505,.30)
        if name=='blade_spin':
            mix.noise(.18,.18,720,4600,.48,attack=.055,decay=8)
        if name in ('blade_dash','blade_heavy'):
            mix.tone(.058,.24,105,48,.54,decay=11)
    elif name in ('charge','ring_throw','ring_return','carbine','flash','lantern','bomb_throw','bomb_blast'):
        if name in ('charge','ring_throw','ring_return'):
            lo,hi=(166,720) if name=='charge' else (560,1040) if name=='ring_throw' else (920,430)
            mix.tone(0,.36,lo,hi,.57,attack=.053,decay=2.6)
            mix.tone(.022,.37,lo*1.51,hi*1.47,.34,attack=.026,decay=5.1)
            if name!='charge':clang(mix,.057,.40,752,.45)
        elif name=='carbine':
            mix.noise(0,.12,800,4900,.75,attack=.004,decay=23)
            mix.tone(0,.22,950,124,.76,attack=.004,decay=13,partials=(1,.5,.2))
            mix.tone(.08,.20,146,52,.37,decay=12)
        elif name=='flash':
            mix.noise(0,.16,840,4940,.57,attack=.004,decay=16)
            mix.tone(.015,.32,1310,447,.53,attack=.009,decay=7)
        elif name=='lantern':
            clang(mix,0,.38,375,.54)
            chord(mix,(62,69,74),gain=.32,start=.09)
        elif name=='bomb_throw':
            whoosh(mix,.18,2400,420,.60)
            clang(mix,0,.17,360,.56)
        else:
            mix.noise(0,.52,110,3900,.92,attack=.008,decay=9)
            mix.tone(0,.43,121,49,.9,attack=.007,decay=7)
            clang(mix,.05,.5,767,.46)
    elif name in ('hit','guard','player_hit','shield_break','defeat','enemy_down','enemy_fade'):
        if name in ('guard','shield_break'):
            clang(mix,0,.43,370 if name=='guard' else 700,.95)
            mix.noise(0,.24,1000,4500,.50,attack=.004,decay=12)
        else:
            high = 1900 if name in ('hit','player_hit') else 1150
            mix.noise(0,.47,90,high,.81,attack=.016 if name=='enemy_fade' else .004,decay=7)
            low = {'hit':69,'player_hit':54,'defeat':28,'enemy_down':52,'enemy_fade':69}[name]
            mix.tone(0,.39,low*2.6,low,.73,attack=.012,decay=7)
            if name=='defeat':chord(mix,(50,45,38),gain=.42,start=.13)
    elif name in ('spawn_warning','spawn','shade_warn','shade_attack','shade_shot',
                  'wraith_warn','wraith_dive','brute_warn','boss_awake','boss_phase',
                  'slam_warn','slam','wave_warn','wave'):
        if name in ('spawn_warning','shade_warn','wraith_warn','brute_warn','slam_warn','wave_warn'):
            hz={'spawn_warning':119,'shade_warn':266,'wraith_warn':552,
                'brute_warn':112,'slam_warn':74,'wave_warn':157}[name]
            mix.tone(0,.44,hz,hz*(1.7 if name=='wave_warn' else 1.25),.65,attack=.055,decay=2,
                     partials=(1,.37,.21,.10))
            mix.noise(.035,.38,240,2250,.46,attack=.14,decay=1)
            if name in ('slam_warn','wave_warn'):
                mix.tone(.22,.27,hz*1.7,hz*.91,.41,attack=.031,decay=4)
        elif name in ('spawn','shade_attack','shade_shot','wraith_dive','wave'):
            top={'spawn':1520,'shade_attack':2420,'shade_shot':1080,'wraith_dive':3920,'wave':1430}[name]
            whoosh(mix,.49 if name in ('spawn','wave') else .28,top,92 if name=='wave' else 180,.84)
            mix.tone(.09,.38,129,42,.61,decay=6)
        else:
            size=.86 if name!='slam' else .54
            mix.noise(0,size,50,2000,.87,attack=.012,decay=5)
            mix.tone(0,size,135,32,.85,decay=4)
            if name!='slam':clang(mix,.12,.92,153 if name=='boss_awake' else 216,.74)
    elif name in ('pickup','battery','currency','chest','heal','boost','shield','equip','mission'):
        if name=='chest':
            clang(mix,0,.25,212,.73)
            mix.noise(.08,.22,410,2100,.47,attack=.012,decay=10)
        else:
            notes={'pickup':(67,74),'battery':(59,66,73),'currency':(76,81),'heal':(60,64,67),
                   'boost':(58,65,70),'shield':(55,62,67),'equip':(55,62,71),'mission':(62,69,74)}[name]
            chord(mix,notes,gain=.61 if name!='currency' else .48)
            if name in ('boost','shield','equip'):clang(mix,0,.32,384,.28)
    elif name in ('door','portal','arrival','lift_start','lift_stop','switch','power','bridge',
                  'fault','defense','defense_hit','coil','overload','cut_core','seal','ending_power','clear'):
        if name in ('portal','arrival','door','lift_start','lift_stop','switch','bridge','fault','coil','defense_hit'):
            clang(mix,0,.54,135 if name in ('bridge','coil') else 287,.67)
            mix.noise(.05,.32,210,2200,.58,attack=.015,decay=5)
            if name in ('portal','arrival','fault'):
                mix.tone(.03,.7,145 if name!='fault' else 349,351 if name!='fault' else 57,.52,attack=.07,decay=2.8)
            if name in ('bridge','lift_start','coil','defense_hit'):
                mix.tone(.14,.48,96,46,.81,decay=5)
            if name=='bridge':clang(mix,.37,.42,200,.55)
        else:
            notes={'power':(50,57,62,66),'defense':(55,62,67),'overload':(45,52,63),
                   'cut_core':(52,64,71),'seal':(50,62,69,74),'ending_power':(50,57,66,74),
                   'clear':(62,66,69,74)}[name]
            chord(mix,notes,delay=.115,gain=.48,start=.055)
            mix.tone(0,.74,97,209,.54,attack=.09,decay=3.2)
            if name in ('overload','cut_core','seal'):clang(mix,.07,.61,405,.60)
    else:
        raise ValueError(name)
    # 정적 무음 뒤 꼬리를 잘라 Git과 믹서에서 불필요한 공간을 줄인다.
    audible = np.flatnonzero(np.max(np.abs(mix.samples),axis=1)>.001)
    mix.samples = mix.samples[:min(len(mix.samples),audible[-1]+round(.055*RATE))]
    peak = {'title_move': .42, 'guide_depart': .56}.get(name, .82)
    mix.save(f'sfx/{name}.wav',peak,mono=True)


CUES = """
title_move guide_depart ui_move ui_ok deny page foot foot_run jump land
blade blade_second blade_spin blade_air blade_dash dash_return blade_heavy
charge ring_throw ring_return carbine flash lantern bomb_throw bomb_blast
hit guard player_hit shield_break defeat enemy_down enemy_fade
spawn_warning spawn shade_warn shade_attack shade_shot wraith_warn wraith_dive brute_warn
boss_awake boss_phase slam_warn slam wave_warn wave pickup battery currency chest heal boost shield equip mission
door portal arrival lift_start lift_stop switch power bridge fault defense defense_hit coil overload cut_core seal ending_power clear
""".split()


if __name__ == '__main__':
    for track, (bpm,harmony) in SCORES.items():
        score(track,bpm,harmony)
    for name in CUES:
        cue(name)
    print(f'{len(SCORES)} music loops and {len(CUES)} sound effects rendered')
