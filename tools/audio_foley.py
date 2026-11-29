"""Layer short contacts, resonance and moving air into Blackout's sound effects."""

import numpy as np

from audio_catalog import MOVEMENT_CUES


SINGLE_CUES = """
title_move guide_depart ui_move ui_ok deny page
blade blade_second blade_spin blade_air blade_upper blade_dash dash_return blade_heavy
charge ring_ready ring_throw ring_return ring_catch carbine flash lantern bomb_ready bomb_throw bomb_blast
hit guard player_hit wraith_hit shield_break defeat enemy_down enemy_fade ring_hit carbine_hit flash_hit armor_break
spawn_warning spawn shade_warn shade_lunge_warn shade_shot_warn shade_attack shade_shot wraith_warn wraith_dive brute_warn brute_attack
boss_awake boss_phase slam_warn slam wave_warn wave pickup_medkit pickup_boost pickup_bomb pickup_shield
battery currency chest fragment heal boost shield equip mission
door workshop_door control_door gate_release portal arrival lift_start lift_stop switch bridge bridge_lock collect_part defense defense_hit coil overload cut_core seal ending_power clear
residential_relay ward_relay hospital_aux hospital_mains breaker_aux breaker_grid control_solder control_link core_collapse city_online
""".split()

POWER_SOUNDS = {
    'residential_relay', 'bridge', 'bridge_lock', 'ward_relay', 'hospital_aux', 'hospital_mains',
    'breaker_aux', 'breaker_grid', 'control_solder', 'control_link', 'seal', 'core_collapse',
    'ending_power', 'city_online',
}
WEAPON_SOUNDS = {
    'charge', 'ring_ready', 'ring_throw', 'ring_return', 'ring_catch', 'ring_hit', 'carbine',
    'carbine_hit', 'flash', 'flash_hit', 'lantern', 'bomb_ready', 'bomb_throw', 'bomb_blast', 'armor_break',
}
ITEM_SOUNDS = {
    'pickup_medkit', 'pickup_boost', 'pickup_bomb', 'pickup_shield', 'battery',
    'currency', 'chest', 'fragment', 'heal', 'boost', 'shield', 'equip', 'mission',
}

SURFACE_DETAIL = {
    'stone': (105, 430, 1800, .048, .29),
    'tile': (180, 1100, 4500, .074, .17),
    'metal': (235, 820, 3800, .17, .41),
}

SWINGS = {
    'blade': ((0, .14, .82, 1.0),),
    'blade_second': ((0, .18, .93, .84),),
    'blade_spin': ((0, .19, 1.04, .72), (.115, .17, .83, 1.22)),
    'blade_air': ((0, .18, .92, 1.31),),
    'blade_upper': ((0, .22, 1.01, .91), (.093, .11, .59, 1.40)),
    'blade_dash': ((0, .12, 1.1, .65), (.052, .10, .7, 1.39)),
    'dash_return': ((0, .105, .57, .80),),
    'blade_heavy': ((0, .26, 1.18, .61), (.156, .12, .54, 1.29)),
}


class Foley:
    def __init__(self, mix, rng, rate):
        self.mix, self.rng, self.rate = mix, rng, rate

    def time(self, duration):
        return np.arange(round(duration * self.rate)) / self.rate

    def texture(self, at, duration, low, high, gain, *, rise=.006, decay=3, pulse=0):
        t = self.time(duration)
        freqs = np.fft.rfftfreq(len(t), 1 / self.rate)
        spectrum = np.fft.rfft(self.rng.standard_normal(len(t)))
        band = (freqs / (freqs + low))**4 / (1 + (freqs / high)**6)
        noise = np.fft.irfft(spectrum * band, len(t))
        shape = np.minimum(1, t / rise) * np.exp(-t / duration * decay)
        shape *= np.minimum(1, (duration - t) / min(duration * .35, .08))
        if pulse:
            shape *= .69 + .31 * np.sin(2 * np.pi * pulse * t + .8)**2
        self.mix.add(noise / max(.0001, np.std(noise)) * shape, at, gain)

    def modes(self, at, root, duration, gain, *, metal=False):
        t = self.time(duration)
        ratios = (1, 2.21, 3.73, 6.48) if metal else (1, 1.49, 2.37)
        pitch = root * self.rng.uniform(.95, 1.05)
        signal = sum(np.sin(2 * np.pi * pitch * ratio * t)
                     * np.exp(-t / duration * (4 + i * 2.6)) / (1 + i * 1.5)
                     for i, ratio in enumerate(ratios))
        edges = np.minimum(1, t / .002) * np.minimum(1, (duration - t) / .015)
        self.mix.add(signal * edges, at, gain)

    def strike(self, at, root, gain, *, metal=False, length=.14):
        self.modes(at, root, length, gain * .75, metal=metal)
        self.texture(at, length * .56, root * 2.8, 3400 if metal else 1700,
                     gain * .33, rise=.0015, decay=5)

    def air(self, at, duration, gain, color=1.0):
        # Lower air pressure leads the cut, then the edge passes the listener.
        skew = self.rng.uniform(.93, 1.08)
        self.texture(at, duration, 200 * color, 1050 * color, gain * .22,
                     rise=duration * .31, decay=1.7)
        self.texture(at + duration * .17, duration * .72, 780 * color, 4300 * color,
                     gain * .19, rise=duration * .18 * skew, decay=2.3)
        self.texture(at + duration * .46, duration * .47, 2600 * color, 7600 * color,
                     gain * .052, rise=duration * .035, decay=3.4)

    def spark(self, at, duration, gain, *, count=11):
        for offset in np.sort(self.rng.uniform(0, duration, count)):
            self.texture(at + offset, .023, 1150, 7200,
                         gain * self.rng.uniform(.22, .74), rise=.001, decay=4.2)

    def notes(self, at, notes, gain, *, step=.09, decay=9):
        for i, midi in enumerate(notes):
            hz = 440 * 2 ** ((midi - 69) / 12)
            self.mix.tone(at + i * step, .48, hz, gain=gain / (1 + i * .18),
                          attack=.018, decay=decay, partials=(1, .12, .027))

    def contact(self, at, gain, root=410):
        self.modes(at, root, .092, gain * .69, metal=True)
        self.texture(at, .045, 870, 6300, gain * .36, rise=.001, decay=4.6)

    def current(self, at, duration, gain, *, root=118, rise=.12):
        # Brief motor or transformer body. The mains frequency stays nearly constant.
        t = self.time(duration)
        phase = 2 * np.pi * root * t + .11 * np.sin(2 * np.pi * 7 * t)
        signal = np.sin(phase) + .32 * np.sin(2 * phase) + .15 * np.sin(3 * phase)
        shape = np.minimum(t/rise,1) * np.minimum((duration-t)/(.19*duration),1)
        self.mix.add(signal*shape, at, gain)
        self.texture(at, duration, 320, 1400, gain*.37, rise=rise, decay=1.2, pulse=17)

    def rotor(self, at, duration, start_hz, end_hz, rate, gain, *, approaching=False):
        t = self.time(duration)
        phase = 2 * np.pi * (start_hz*t + (end_hz-start_hz)*t*t/(2*duration))
        ratios = (1., 2.37, 3.19, 4.86)
        ringing = sum(np.sin(phase*ratio) / (1 + 1.5*i) for i,ratio in enumerate(ratios))
        angle = 2*np.pi*(rate*t - 3*t*t)
        spin = (.43+.57*np.sin(angle)**2) * (.78+.22*np.sin(angle*.49+.4)**2)
        shape = np.minimum(t/(.098 if approaching else .055),1)
        shape *= np.minimum((duration-t)/.050,1)
        shape *= (.36+.64*t/duration) if approaching else np.exp(-1.4*t/duration)
        self.mix.add(ringing*shape*spin,at,gain)

    def footstep(self, action, surface):
        running = action == 'foot_run'
        pressure = 1.0 if running else .76
        lift = self.rng.uniform(.026,.036) if running else self.rng.uniform(.040,.052)
        grit, top, flex = {
            'stone': (1350,4100,910), 'tile': (2020,5730,1480), 'metal': (1710,5200,1240),
        }[surface]
        # One compact contact with a quieter sole movement immediately behind it.
        self.texture(0,.056,340,1070,.23*pressure,rise=.0024,decay=5.4)
        self.texture(.003,.061,grit,top,.38*pressure,rise=.004,decay=4.3)
        self.texture(lift,.047,flex,top*.88,.14*pressure,rise=.008,decay=4.4)
        if surface=='metal':
            self.modes(.008,self.rng.uniform(660,730),.068,.085*pressure,metal=True)
        elif surface=='stone':
            self.texture(lift+.008,.030,2240,4750,.095*pressure,rise=.006,decay=3.5)

    def movement(self, action, surface):
        if action in ('foot','foot_run'):
            self.footstep(action,surface)
            return
        root, grit, ceiling, ring, detail = SURFACE_DETAIL[surface]
        rng = self.rng
        strength = {'jump': .43, 'land': .74, 'land_heavy': 1.0}[action]
        heavy = action == 'land_heavy'
        tilt = rng.uniform(.88, 1.15)
        heel = 0.0 if action != 'jump' else .026
        toe = heel + rng.uniform(.031, .056)
        self.modes(heel, root * tilt * (.76 if heavy else 1), .12, strength * .29)
        self.texture(heel, .092, grit * .57, ceiling, strength * .22,
                     rise=.0028, decay=4.2)
        self.texture(toe, .086, grit, ceiling * 1.12, strength * .16,
                     rise=.006, decay=3.7)
        self.modes(toe, root * 2.16, .15, ring * strength, metal=surface != 'stone')
        if action == 'jump' or heavy:
            # Cloth and sole flex; jump and falling carry no sustained pitch.
            self.texture(0, .15, 430, 2250, strength * .20, rise=.014, decay=2.2, pulse=16)
        if heavy:
            self.modes(.009, 63 * tilt, .21, .32)
            self.texture(.043, .16, grit, ceiling, detail * .28, rise=.015, decay=3)
        elif surface == 'stone':
            for offset in rng.uniform(.03, .097, 4):
                self.texture(offset, .017, 850, 4300, detail * .15, rise=.0013, decay=3)


def render_sound(mix, name, rng, rate):
    f = Foley(mix, rng, rate)
    action, _, surface = name.rpartition('_')
    if action in MOVEMENT_CUES:
        f.movement(action, surface)
    elif name in SWINGS:
        for at, duration, gain, color in SWINGS[name]:
            f.air(at, duration * rng.uniform(.93, 1.07), gain, color)
        f.texture(.009, .061, 1030, 5300, .085, rise=.009, decay=4.4)
    elif name in ('title_move', 'ui_move', 'ui_ok', 'deny', 'page', 'guide_depart'):
        if name == 'page':
            f.texture(0, .21, 1550, 5100, .23, rise=.038, decay=1.9, pulse=17)
            f.texture(.07, .13, 2400, 6700, .11, rise=.014, decay=3.6)
        elif name == 'guide_depart':
            f.texture(0, .39, 590, 3100, .096, rise=.11, decay=1.2)
            f.notes(.055, (57, 62), .18, step=.15, decay=6)
        else:
            root = {'title_move': 490, 'ui_move': 345, 'ui_ok': 575, 'deny': 237}[name]
            f.strike(0, root, .34, length=.075)
            if name in ('ui_ok', 'deny'):
                f.strike(.064, root * (.76 if name == 'deny' else 1.5), .20, length=.073)
    elif name in WEAPON_SOUNDS:
        weapon_sound(f, name)
    elif name in ('hit', 'guard', 'player_hit', 'wraith_hit', 'shield_break', 'defeat',
                  'enemy_down', 'enemy_fade'):
        if name == 'guard':
            f.strike(0, 610, .73, metal=True, length=.28)
            f.spark(.015, .10, .17)
        elif name == 'shield_break':
            f.texture(0, .16, 1950, 8000, .49, rise=.0015, decay=4)
            f.spark(.013, .27, .31, count=19)
            f.modes(.02, 741, .37, .38, metal=True)
        elif name in ('hit', 'player_hit'):
            low, body = (159, .52) if name == 'hit' else (94, .78)
            f.strike(0, low, body, length=.21)
            f.texture(.008, .12, 760, 3360 if name == 'hit' else 1950,
                      .35, rise=.003, decay=5)
        elif name == 'wraith_hit':
            f.strike(0, 210, .43, length=.14)
            f.texture(.016, .17, 1060, 5840, .43, rise=.005, decay=4.4, pulse=21)
        elif name == 'defeat':
            f.strike(0, 72, .49, length=.37)
            f.notes(.095, (52, 48, 45), .27, step=.15, decay=5.2)
        elif name == 'enemy_down':
            f.strike(0,93,.63,length=.28)
            f.texture(.014,.31,420,2420,.37,rise=.029,decay=2.8)
        else:
            f.texture(0,.42,950,4810,.27,rise=.14,decay=1.2,pulse=8)
            f.spark(.15,.23,.16,count=13)
    elif name in ENEMY_SOUNDS:
        enemy_sound(f, name)
    elif name in ITEM_SOUNDS:
        item_sound(f, name)
    elif name in POWER_SOUNDS:
        power_sound(f, name)
    else:
        device_sound(f, name)


def weapon_sound(f, name):
    if name == 'ring_ready':
        f.contact(0,.46,694)
        f.modes(.049,391,.20,.18,metal=True)
    elif name == 'ring_throw':
        f.contact(0,.56,605)
        tuning = f.rng.uniform(.95,1.06)
        f.rotor(.022,.393,391*tuning,312*tuning,12,.48)
    elif name == 'ring_return':
        f.rotor(0,.32,286,423,13,.52,approaching=True)
    elif name == 'ring_catch':
        f.contact(0,.55,428)
        f.strike(.039,252,.32,length=.105)
    elif name == 'ring_hit':
        f.modes(0,465,.24,.61,metal=True)
        f.modes(.026,731,.15,.37,metal=True)
        f.strike(.009,171,.22,length=.11)
    elif name == 'charge':
        f.strike(0,194,.31,length=.12)
        f.texture(.043,.37,335,1920,.22,rise=.22,decay=.72,pulse=8)
    elif name == 'armor_break':
        f.strike(0,116,.75,length=.26)
        for at, root in ((.012,507),(.044,399),(.071,618)):
            f.contact(at,.43,root)
        f.spark(.038,.18,.20,count=9)
    elif name == 'carbine':
        f.texture(0,.033,590,7880,.75,rise=.0007,decay=4.4)
        f.texture(.001,.12,70,1540,.80,rise=.0018,decay=5.8)
        f.modes(.003,78,.106,.46)
        f.texture(.036,.14,215,2100,.13,rise=.015,decay=3.5)
        f.contact(.070,.19,445)
    elif name == 'carbine_hit':
        f.texture(0,.061,370,4600,.51,rise=.0016,decay=4.9)
        f.modes(.003,172,.10,.44)
        f.texture(.022,.098,1440,5400,.14,rise=.004,decay=3.7)
    elif name == 'flash':
        f.texture(0,.175,2480,8500,.42,rise=.001,decay=5.0)
        f.spark(.012,.13,.29,count=9)
    elif name == 'flash_hit':
        f.spark(0,.17,.35,count=15)
        f.texture(.018,.13,1170,5150,.18,rise=.015,decay=2.8)
    elif name == 'lantern':
        f.strike(0,181,.51,metal=True,length=.19)
        f.contact(.066,.41,546)
        f.spark(.094,.21,.15,count=12)
        f.modes(.12,393,.52,.18,metal=True)
    elif name == 'bomb_ready':
        f.contact(0,.44,473)
        f.texture(.035,.085,1330,4600,.22,rise=.014,decay=2.2)
        f.contact(.086,.27,756)
    elif name == 'bomb_throw':
        f.contact(0,.40,527)
        f.texture(.025,.095,432,2340,.17,rise=.014,decay=3.4)
    elif name == 'bomb_blast':
        f.modes(0,67,.33,.98)
        f.texture(0,.39,367,3790,.56,rise=.002,decay=4.6)
        f.spark(.07,.41,.22,count=21)
    else:
        raise ValueError(name)


ENEMY_SOUNDS = """
spawn_warning spawn shade_warn shade_lunge_warn shade_shot_warn shade_attack shade_shot wraith_warn wraith_dive brute_warn brute_attack
boss_awake boss_phase slam_warn slam wave_warn wave
""".split()


def enemy_sound(f, name):
    if name in ('spawn_warning', 'spawn'):
        f.texture(0, .53, 370, 3300, .36, rise=.24, decay=.68, pulse=13)
        f.spark(.12, .36, .18 if name == 'spawn' else .095, count=14)
        if name == 'spawn':
            f.strike(.26, 97, .50, length=.25)
    elif name in ('shade_warn', 'shade_attack', 'shade_shot'):
        if name == 'shade_warn':
            f.texture(0, .27, 310, 1450, .44, rise=.048, decay=1.9, pulse=30)
            f.texture(.027, .34, 1070, 3390, .25, rise=.068, decay=2.4, pulse=10)
        elif name == 'shade_attack':
            f.air(0, .22, 1.0, .74)
            f.texture(.049, .14, 560, 3900, .32, rise=.007, decay=3.8)
        else:
            f.strike(0, 222, .43, length=.13)
            f.texture(.006, .20, 410, 2560, .31, rise=.012, decay=2.4, pulse=40)
    elif name == 'shade_lunge_warn':
        f.modes(0,129,.19,.37)
        f.texture(.016,.19,870,4480,.42,rise=.026,decay=2.6,pulse=16)
        f.texture(.142,.15,1420,5080,.31,rise=.011,decay=2.7)
    elif name == 'shade_shot_warn':
        f.contact(0,.32,486)
        f.current(.049,.49,.22,root=188,rise=.30)
        f.spark(.19,.32,.25,count=16)
    elif name in ('wraith_warn', 'wraith_dive'):
        if name == 'wraith_warn':
            f.texture(0, .36, 1090, 5340, .40, rise=.065, decay=1.6, pulse=8)
            f.modes(.065, 461, .32, .23, metal=True)
        else:
            for at,gain in ((0,.45),(.083,.37),(.156,.23)):
                f.texture(at,.13,470,2610,gain,rise=.013,decay=3.9)
            f.texture(.063,.27,1350,5850,.20,rise=.086,decay=1.1)
    elif name == 'brute_warn':
        f.strike(0, 159, .61, metal=True, length=.28)
        f.strike(.19, 119, .48, metal=True)
        f.texture(.041, .39, 200, 2000, .32, rise=.022, decay=2.3, pulse=23)
    elif name == 'brute_attack':
        f.air(0, .28, 1.28, .60)
        f.strike(.052, 183, .55, metal=True, length=.25)
        f.texture(.07, .19, 410, 2700, .45, rise=.017, decay=3.5)
    elif name in ('slam_warn', 'wave_warn'):
        slam = name == 'slam_warn'
        for i, at in enumerate((0, .205, .335) if slam else (0, .275)):
            f.strike(at, (110 if slam else 265) * (1 + i * .26), .59, metal=True, length=.22)
        f.texture(.05, .44, 460 if slam else 770, 3200, .26, rise=.19, decay=.8, pulse=21)
    elif name == 'wave':
        for at, gain in ((0, .65), (.10, .47), (.23, .25)):
            f.modes(at, 96, .30, gain)
            f.texture(at, .28, 410, 3500, gain * .62, rise=.024, decay=2.7)
    elif name == 'slam':
        f.modes(0, 63, .49, 1.2)
        f.texture(0, .47, 240, 4600, .64, rise=.003, decay=3.1)
        f.spark(.12, .42, .26, count=18)
    else:
        f.strike(0, 79, .81, metal=True, length=.62)
        f.texture(.047, .79, 240, 3380, .46, rise=.18, decay=1.9, pulse=18)
        f.notes(.07, (48, 53, 58) if name == 'boss_awake' else (53, 48, 45), .38, step=.16, decay=4)


def item_sound(f, name):
    if name == 'chest':
        f.strike(0, 526, .52, metal=True, length=.12)
        f.texture(.055, .16, 430, 2640, .34, rise=.013, decay=2.4, pulse=23)
        f.strike(.155, 185, .56, length=.21)
    elif name == 'currency':
        for at, hz in ((0, 1281), (.04, 1564), (.074, 1198)):
            f.modes(at, hz, .19, .29, metal=True)
    elif name in ('pickup_medkit','heal'):
        using = name == 'heal'
        f.texture(0,.16,1300,4100,.37,rise=.015,decay=2.7,pulse=31)
        f.texture(.065,.19 if using else .092,860,3750,.32,rise=.007,decay=3.1)
        f.modes(.11,294,.31,.23 if using else .13)
    elif name == 'pickup_boost':
        f.contact(0,.35,650)
        f.modes(.041,372,.17,.30)
    elif name == 'pickup_bomb':
        f.contact(0,.43,536)
        f.modes(.047,216,.16,.27,metal=True)
    elif name == 'pickup_shield':
        f.modes(0,595,.18,.35,metal=True)
        f.modes(.064,874,.18,.24,metal=True)
    elif name == 'battery':
        f.contact(0,.49,397)
        f.current(.082,.29,.19,root=224,rise=.094)
    elif name == 'fragment':
        f.strike(0,787,.46,length=.10)
        f.strike(.052,609,.27,length=.073)
    elif name == 'equip':
        f.strike(0, 319, .39, length=.13)
        f.strike(.091, 698, .38, metal=True)
    elif name == 'boost':
        for at,root in ((0,176),(.095,214),(.176,275)):
            f.strike(at,root,.38,length=.11)
        f.texture(.04,.27,710,3150,.24,rise=.086,decay=1.5,pulse=19)
    elif name == 'shield':
        f.modes(0,272,.43,.40,metal=True)
        f.modes(.074,407,.38,.25,metal=True)
        f.texture(.037,.35,1480,5700,.16,rise=.12,decay=1.6)
    else:  # Mission milestone.
        f.strike(0,348,.45,length=.14)
        f.notes(.055,(62,69),.27,step=.15,decay=6.8)


def power_sound(f, name):
    if name == 'residential_relay':
        f.contact(0,.69,338)
        f.contact(.107,.40,507)
        f.spark(.11,.23,.21,count=13)
        f.current(.14,.41,.19,root=127,rise=.14)
    elif name == 'bridge':
        f.strike(0,143,.74,metal=True,length=.29)
        f.current(.105,1.94,.20,root=83,rise=.36)
        f.texture(.29,1.64,425,1880,.16,rise=.22,decay=1.5,pulse=12)
        for i, at in enumerate((.34,.57,.76,.94,1.12,1.31,1.53,1.82)):
            f.contact(at,.21 if i%2 else .29,205 if i%2 else 286)
    elif name == 'bridge_lock':
        f.strike(0,79,.88,length=.28)
        f.contact(.035,.49,245)
        f.modes(.076,173,.32,.26,metal=True)
    elif name == 'ward_relay':
        f.contact(0,.56,512)
        f.texture(.044,.27,835,4040,.30,rise=.012,decay=2.2,pulse=28)
        f.contact(.24,.30,680)
    elif name == 'hospital_aux':
        f.strike(0,286,.45,length=.11)
        f.contact(.105,.58,731)
        f.current(.144,.53,.152,root=161,rise=.132)
        f.contact(.49,.30,410)
    elif name == 'hospital_mains':
        f.contact(0,.61,327)
        f.current(.08,.92,.17,root=154,rise=.18)
        for i, at in enumerate((.15,.30,.45,.60,.75)):
            f.spark(at,.052,.21-i*.018,count=3)
            f.modes(at+.028,1005-i*51,.10,.12,metal=True)
    elif name == 'breaker_aux':
        f.strike(0,137,.70,metal=True,length=.22)
        f.contact(.049,.36,310)
        f.current(.125,.43,.24,root=94,rise=.19)
    elif name == 'breaker_grid':
        f.strike(0,76,.83,length=.35)
        f.contact(.052,.48,233)
        for at, root in ((.146,375),(.302,285),(.438,219)):
            f.contact(at,.29,root)
            f.spark(at+.021,.094,.16,count=4)
        f.current(.133,.98,.30,root=105,rise=.42)
    elif name == 'control_solder':
        f.contact(0,.52,633)
        for at, gain in ((.09,.18),(.34,.24),(.68,.21)):
            f.spark(at,.15,gain,count=15)
        f.texture(.08,.78,1380,3950,.09,rise=.14,decay=.65,pulse=39)
    elif name == 'control_link':
        f.contact(0,.55,546)
        f.contact(.083,.28,773)
        f.current(.115,.35,.108,root=176,rise=.12)
    elif name == 'seal':
        f.strike(0,308,.46,metal=True,length=.18)
        t = f.time(1.27)
        flow = np.sin(2 * np.pi * (147*t + 46*t*t)) + .23 * np.sin(2 * np.pi * (306*t + 101*t*t))
        f.mix.add(flow * np.sin(np.pi*t/1.27)**1.42, .03, .19)
        f.texture(.18,1.05,645,2570,.17,rise=.44,decay=.58,pulse=13)
    elif name == 'core_collapse':
        f.strike(0,59,.74,length=.37)
        f.texture(.015,.48,670,4030,.29,rise=.004,decay=2.9)
        f.spark(.058,.33,.25,count=19)
        f.modes(.055,103,.49,.18)
    elif name == 'ending_power':
        f.current(0,1.27,.21,root=115,rise=.45)
        for at, root in ((.18,387),(.36,589),(.68,459)):
            f.contact(at,.23,root)
        # Longer light-up tail belongs to the wide city shot.
        f.texture(.13,1.42,530,2550,.11,rise=.39,decay=.95)
    elif name == 'city_online':
        f.modes(0,295,.51,.21)
        f.modes(.086,442,.72,.23)
        f.texture(.05,.71,1230,4400,.095,rise=.18,decay=1.7)
    else:
        raise ValueError(name)


def device_sound(f, name):
    if name == 'workshop_door':
        f.contact(0,.49,340)
        f.texture(.045,.29,530,2510,.36,rise=.076,decay=1.7,pulse=8)
        f.strike(.28,166,.28,length=.16)
    elif name == 'control_door':
        f.contact(0,.51,543)
        f.texture(.077,.36,990,3380,.29,rise=.11,decay=1.4,pulse=23)
        f.contact(.31,.31,258)
    elif name in ('door', 'gate_release', 'switch', 'lift_start', 'lift_stop', 'coil', 'collect_part'):
        # Latches, drive gears and the final frame contact read in that order.
        times, root, size = {
            'switch': ((0, .065), 404, .15), 'door': ((0, .16, .34), 238, .46),
            'lift_start': ((0, .16, .35), 136, .64), 'lift_stop': ((0, .109), 159, .35),
            'coil': ((0, .115, .21), 83, .59),
            'gate_release': ((0, .09, .23), 221, .36),
            'collect_part': ((0, .062), 313, .23),
        }[name]
        for index, at in enumerate(times):
            f.strike(at, root * (.69 + index * .29), .63 / (1 + index * .15),
                     metal=True, length=.16 + size * .33)
        if name != 'switch':
            f.texture(.03, size, 320, 3060, .32, rise=.024, decay=2.3, pulse=28)
        if name == 'coil':
            f.modes(.035, root * .59, .43, .58)
        if name == 'collect_part':
            f.notes(.10, (62, 66), .20, step=.11, decay=7.0)
    elif name in ('portal', 'arrival'):
        outgoing = name == 'portal'
        f.texture(0, .45 if outgoing else .32, 630, 3600, .22, rise=.13, decay=1.65)
        f.notes(.05, (57, 62, 69) if outgoing else (69, 62), .28, step=.115, decay=6.2)
        if not outgoing:
            f.strike(.027, 307, .30, length=.11)
    elif name in ('defense_hit', 'overload', 'cut_core'):
        colors = {'defense_hit': (290, .34),
                  'overload': (96, .58), 'cut_core': (462, .53)}
        root, size = colors[name]
        f.strike(0, root, .66, metal=True, length=size)
        f.spark(.015, size * .72, .28, count=18)
        f.texture(.028, size, 730, 5500, .27, rise=.041, decay=2.2, pulse=31)
    else:
        notes = {'defense': (57, 62, 67),
                 'clear': (62, 66, 69, 74)}[name]
        f.notes(.045, notes, .39, step=.16, decay=4.1)
        if name != 'clear':
            f.strike(0, 197, .39, metal=True, length=.31)
            f.texture(.034, .46, 420, 2880, .21, rise=.13, decay=1.7, pulse=17)
