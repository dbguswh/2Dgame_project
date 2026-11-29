"""Runtime recording banks and movement surface names."""

SURFACES = ('stone', 'tile', 'metal')
MOVEMENT_CUES = ('foot', 'foot_run', 'jump', 'land', 'land_heavy')
BANK_SIZES = {
    **{f'{cue}_{surface}': 4 for cue in MOVEMENT_CUES for surface in SURFACES},
    **dict.fromkeys(('blade', 'blade_second', 'blade_spin', 'blade_air', 'blade_upper', 'blade_dash',
                     'dash_return', 'blade_heavy', 'hit', 'guard', 'player_hit',
                     'ring_throw', 'shade_attack', 'shade_shot', 'carbine', 'brute_attack',
                     'wraith_hit'), 3),
}


def recording(cue, take=0):
    return cue if take == 0 else f'{cue}_{take + 1}'
