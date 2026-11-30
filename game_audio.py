"""SDL 오디오 믹서, 구역 음악 전환과 효과음 레벨."""

from pathlib import Path

import pico2d
from pico2d import pico2d as canvas
from sdl2 import sdlmixer as mixer

from audio_catalog import BANK_SIZES, MOVEMENT_CUES, MUSIC_FILES, recording
from audio_events import AudioEvents
from game_settings import GameSettings
from guardian_finish import KNEEL_AT


ROOT = Path(__file__).resolve().parent / 'assets/audio'
MUSIC_LEVELS = {
    'title':.43, 'residential':.34, 'hospital':.31, 'substation':.36,
    'tower':.34, 'boss':.40, 'tower_clear':.33, 'workshop':.33, 'control':.30, 'ending':.42,
}
CUE_LEVELS = {
    'title_move': .13, 'guide_depart': .24, 'ui_move': .16, 'ui_ok': .23,
    'deny': .21, 'page': .19, 'currency': .23, 'equip': .27,
    'blade': .37, 'blade_second': .39, 'blade_spin': .42, 'blade_air': .38,
    'blade_upper': .40, 'blade_dash': .43, 'dash_return': .31, 'blade_heavy': .50,
    'hit': .51, 'guard': .52, 'player_hit': .58, 'shield_break': .50,
    'shade_warn': .41, 'shade_lunge_warn': .44, 'shade_shot_warn': .45,
    'shade_attack': .43, 'shade_shot': .47, 'brute_warn': .47,
    'ring_throw': .43, 'ring_return': .40, 'ring_catch': .34, 'ring_hit': .49,
    'carbine': .56, 'carbine_hit': .43, 'flash': .46, 'flash_hit': .39, 'armor_break': .53,
    'ring_ready': .24, 'bomb_ready': .29, 'brute_attack': .49, 'wraith_hit': .50,
    'chest': .37, 'portal': .34, 'arrival': .28, 'switch': .33,
    'door': .40, 'lift_start': .43, 'lift_stop': .39, 'bridge': .55,
    'residential_relay': .58, 'bridge_lock': .50, 'ward_relay': .46,
    'hospital_aux': .50, 'hospital_mains': .55, 'collect_part': .34,
    'breaker_aux': .50, 'breaker_grid': .57, 'control_solder': .37, 'control_link': .45,
    'seal': .52, 'core_collapse': .58, 'ending_power': .44, 'city_online': .39,
    'pickup_medkit': .30, 'pickup_boost': .32, 'pickup_bomb': .32, 'pickup_shield': .31,
    'fragment': .28, 'workshop_door': .36, 'control_door': .40,
}
MOVEMENT_LEVELS = dict(zip(MOVEMENT_CUES, (.18, .24, .23, .27, .42)))
PRIORITY_CUES = {
    'defeat', 'slam_warn', 'wave_warn', 'boss_awake', 'boss_phase', 'seal',
    'ending_power', 'core_collapse', 'clear', 'defense_hit', 'wraith_warn',
    'spawn_warning', 'shade_shot_warn', 'residential_relay', 'bridge', 'hospital_mains', 'breaker_grid',
}
MENU_STATES = {'CITY_MAP', 'MANAGEMENT', 'STAGE_CLEAR', 'PAUSED', 'SETTINGS', 'HELP'}


class GameAudio:
    def __init__(self, *, settings=None):
        self.available = canvas.audio_on
        self.settings = settings if settings is not None else GameSettings()
        self.events = AudioEvents(self.play)
        self.music = None
        self.track = None
        self.volume = 0.0
        self.sent_volume = -1
        self.duck = 0.0
        self.clock = 0.0
        self.focused = True
        self.chunks = {}
        self.tracks = {}
        self.last_cue = {}
        self.next_take = {}
        self.channel_levels = {}
        self.effects_percent = self.settings.effects
        if self.available:
            mixer.Mix_AllocateChannels(24)

    def play(self, name, distance=0.0, height=0.0):
        if not self.available or not self.focused or self.settings.effects==0 or abs(distance)>580:
            return
        minimum_gap = .075
        if name in ('spawn_warning','wraith_warn','shade_warn','shade_lunge_warn','shade_shot_warn','brute_warn'):
            minimum_gap = .21
        if self.clock-self.last_cue.get(name,-1)<minimum_gap:
            return
        channel = mixer.Mix_GroupAvailable(-1)
        if channel<0:
            return
        take = self.next_take.get(name, 0)
        sample = recording(name, take)
        if sample not in self.chunks:
            self.chunks[sample] = pico2d.load_wav(str(ROOT/'sfx'/(sample+'.wav')))
        chunk = self.chunks[sample]
        pan = max(-.62,min(.62,distance/560))
        mixer.Mix_SetPanning(channel,round(255*(1-max(0,pan))),round(255*(1+min(0,pan))))
        base = CUE_LEVELS.get(name, MOVEMENT_LEVELS.get(name.rpartition('_')[0],
                              .57 if name in PRIORITY_CUES else .40))
        headroom = max(.54,1-.045*mixer.Mix_Playing(-1))
        distance_gain = max(.075,1-abs(distance)/620)**1.45
        height_gain = .53 if abs(height)>85 else 1.
        level = 128*base*headroom*distance_gain*height_gain
        mixer.Mix_Volume(channel,round(level*self.settings.effects/100))
        if mixer.Mix_PlayChannel(channel,chunk.wav,0)<0:
            return
        self.next_take[name] = (take+1) % BANK_SIZES.get(name, 1)
        self.channel_levels[channel] = level
        self.last_cue[name] = self.clock
        if name in PRIORITY_CUES and distance_gain>.22:
            self.duck = max(self.duck,.58)

    def desired_music(self, game):
        state = game.state
        if state in ('TITLE','FIELD_GUIDE') or game.stage is None:
            return 'title'
        if state=='ENDING':
            return 'ending'
        if game.side_room is not None:
            return game.side_room.kind
        if game.stage.stage_id=='tower':
            finish = getattr(game,'guardian_finish',None)
            if finish is not None and finish.elapsed < KNEEL_AT:
                return 'boss'
            if game.stage.guard_complete('core'):
                return 'tower_clear'
            if game.stage.boss_started:
                return 'boss'
        return game.stage.stage_id if game.stage.stage_id in MUSIC_LEVELS else 'title'

    def sync(self, game, dt, focused=True):
        if not self.available:
            return
        if focused!=self.focused:
            self.focused = focused
            if focused:
                mixer.Mix_ResumeMusic()
                mixer.Mix_Resume(-1)
            else:
                mixer.Mix_PauseMusic()
                mixer.Mix_Pause(-1)
        if not focused:
            return
        if self.effects_percent!=self.settings.effects:
            self.effects_percent=self.settings.effects
            for channel,level in self.channel_levels.items():
                if mixer.Mix_Playing(channel):
                    mixer.Mix_Volume(channel,round(level*self.effects_percent/100))
        dt = max(0,dt)
        self.clock += dt
        self.duck = max(0.,self.duck-dt)
        self.events.sync(game)

        track = self.desired_music(game)
        target = MUSIC_LEVELS[track]
        if game.state in MENU_STATES:
            target *= .62
        elif getattr(game,'guardian_finish',None) is not None:
            target *= .68
        elif game.state in ('TRANSITION','STAGE_EXIT','SIDE_ROOM_ENTER'):
            target *= .69
        elif game.state=='ENDING' and game.ending is not None and game.ending.paused:
            target *= .28
        if game.side_room is not None and game.side_room.service_open:
            target *= .63
        if self.duck>0:
            target *= .76

        if self.track!=track and self.music is not None and self.volume>.005:
            target = 0
        elif self.track!=track:
            if track not in self.tracks:
                self.tracks[track] = pico2d.load_music(str(ROOT/'music'/MUSIC_FILES[track]))
            self.music = self.tracks[track]
            self.music.set_volume(0)
            self.music.repeat_play()
            self.track = track
            self.sent_volume = 0
            self.volume = 0
        step = dt*(1.5 if target<self.volume else .73)
        self.volume += max(-step,min(step,target-self.volume))
        value = round(128*self.volume*self.settings.music/100)
        if value!=self.sent_volume:
            self.music.set_volume(value)
            self.sent_volume = value

    def close(self):
        if self.available:
            mixer.Mix_HaltChannel(-1)
            mixer.Mix_HaltMusic()
        self.events.stage = self.events.player = self.events.room = None
        self.music = None
        self.tracks.clear()
        self.chunks.clear()
