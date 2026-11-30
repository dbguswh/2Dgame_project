"""Runtime recording banks and movement surface names."""

MUSIC_FILES = {
    'title': 'after_the_blackout.wav',
    'residential': 'lanterns_on_the_canal.wav',
    'hospital': 'empty_ward.wav',
    'substation': 'the_grid_below.wav',
    'tower': 'room_above_the_city.wav',
    'boss': 'heart_of_the_shadow.wav',
    'tower_clear': 'light_after_the_guardian.wav',
    'workshop': 'the_old_restoration_team.wav',
    'control': 'emergency_circuit.wav',
    'ending': 'lights_return.wav',
}

SURFACES = ('stone', 'tile', 'metal')
MOVEMENT_CUES = ('foot', 'foot_run', 'jump', 'land', 'land_heavy')
BANK_SIZES = {
    **{f'{cue}_{surface}': 4 for cue in MOVEMENT_CUES for surface in SURFACES},
    **dict.fromkeys(('blade', 'blade_second', 'blade_spin', 'blade_air', 'blade_upper', 'blade_dash',
                     'dash_return', 'blade_heavy', 'hit', 'guard', 'player_hit',
                     'ring_throw', 'ring_hit', 'shade_attack', 'shade_shot', 'carbine', 'brute_attack',
                     'wraith_hit'), 3),
}


def recording(cue, take=0):
    return cue if take == 0 else f'{cue}_{take + 1}'
