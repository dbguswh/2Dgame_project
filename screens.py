"""화면 상태에 맞춰 메뉴와 플레이 화면을 그린다."""

from math import ceil

import pico2d

from effects import blended
from physics import camera_offset
from window import SCREEN_WIDTH, SCREEN_HEIGHT, clear_frame
from visibility import draw_darkness, draw_navigation, enemy_is_visible
from item_art import draw_item
from supply_art import draw_supply_markers,draw_supply_prompt
from inventory import ITEM_NAMES, LIGHT_BOMB
from bomb_aim_view import draw_bomb_aim
from buff_visuals import draw_buffs, draw_buff_timers
from management_view import draw_city_map, draw_management
from sword_visuals import draw_sword_stroke
from heavy_view import draw_heavy
from title_view import draw_title
from halo_view import draw_halo_aim
from stage_notice_view import draw_exit_cut,draw_weapon_acquired,draw_stage_transition
from controls_view import draw_controls,fonts as control_fonts
from menu_ui import choice_overlay


def draw_choices(font, items, selection, start_y=270):
    for index, text in enumerate(items):
        color = (255, 218, 134) if index == selection else (164, 175, 192)
        if index == selection:
            font.draw(370, start_y - index * 44, '>', color)
        font.draw(410, start_y - index * 44, text, color)


def draw_game(game, font, show_hud=True, *, finish_camera=None):
    player, stage = game.player, game.stage
    dash = player.finisher_motion
    view_center = dash.origin_x if dash is not None else player.x
    camera_x = camera_offset(view_center, stage.width, SCREEN_WIDTH)
    if hasattr(stage,'camera_position'):camera_x=stage.camera_position(player,camera_x)
    shake = 0
    if game.settings.screen_shake:
        shake = sum(enemy.impact.shake_x for enemy in game.enemies if enemy.impact is not None)
    if game.settings.screen_shake and stage.stage_id in ('substation','tower'):
        from boss_devices_view import camera_shake
        shake+=camera_shake(stage)
        from guardian_attacks_view import camera_shake as boss_attack_shake
        shake+=boss_attack_shake(stage)
    camera_x = max(0, min(stage.width - SCREEN_WIDTH, camera_x + max(-3, min(3, shake))))
    reveal=game.bridge_reveal
    if reveal is not None and reveal.active:camera_x=reveal.camera_x
    finish = game.guardian_finish if finish_camera is not None else None
    if finish is not None:
        camera_x = finish_camera
    stage.draw(camera_x, SCREEN_WIDTH, SCREEN_HEIGHT)
    if stage.stage_id == 'residential':
        from residential_exit_view import draw_gate
        draw_gate(game, camera_x)
    from discovery_doors import draw_doors
    draw_doors(stage,camera_x)
    director = getattr(stage, 'respawns', None)
    if director is not None:
        director.draw_floor(camera_x, SCREEN_WIDTH)
    if player.light is not None:
        player.light.draw(camera_x)
    for enemy in game.enemies:
        if finish is None or enemy is not finish.guardian:
            enemy.draw(camera_x, signals=False)
    if finish is not None:
        from guardian_finish_view import draw_fall
        fall_x = draw_fall(finish,camera_x,stage.width)
    player.draw(camera_x)
    if hasattr(stage,'draw_foreground'):stage.draw_foreground(player,camera_x)
    draw_darkness(stage, player, camera_x, SCREEN_WIDTH, SCREEN_HEIGHT)
    if finish is not None:
        from core_ritual_view import draw_core_ritual
        from guardian_finish_view import draw_fall_effects
        from carbine_view import draw_shots
        draw_core_ritual(stage,player,camera_x)
        draw_shots(player,camera_x)
        player.draw_flash(camera_x)
        draw_sword_stroke(player,camera_x)
        if player.halo is not None and player.halo.active:player.halo.draw(camera_x)
        draw_fall_effects(finish,fall_x,camera_x)
        return
    if game.state != 'TRANSITION' and game.settings.direction_hint:
        draw_navigation(stage, player, camera_x, SCREEN_WIDTH)
    draw_doors(stage,camera_x,cues_only=True)
    for box in stage.supply_boxes:box.draw_pickup(camera_x,SCREEN_WIDTH)
    if show_hud:
        draw_supply_markers(stage,player,camera_x,SCREEN_WIDTH)
    if game.state != 'TRANSITION' and hasattr(stage,'draw_objective_signals'):
        stage.draw_objective_signals(player,camera_x)
    stage.draw_labels(font, camera_x)
    if stage.stage_id == 'residential':
        from residential_exit_view import draw_gate_sign
        draw_gate_sign(game, camera_x)
    from carbine_view import draw_shots
    draw_shots(player,camera_x)
    player.draw_flash(camera_x)
    player.draw_recovery(camera_x)
    draw_sword_stroke(player,camera_x)
    draw_heavy(player,camera_x)
    draw_buffs(player, camera_x)
    for bomb in player.bombs:
        bomb.draw(camera_x)
    if player.halo is not None and player.halo.active:player.halo.draw(camera_x)
    for enemy in game.enemies:
        enemy.draw_signals(camera_x, show_health=enemy_is_visible(stage, player, enemy))
        enemy.draw_effects(camera_x)
    if game.state != 'TRANSITION' and hasattr(stage,'draw_combat_targets'):
        stage.draw_combat_targets(game.enemies,camera_x)
    if director is not None:
        director.draw_signals(camera_x, font, SCREEN_WIDTH)
    draw_bomb_aim(player, stage.solids, font, camera_x, SCREEN_WIDTH, SCREEN_HEIGHT)
    draw_halo_aim(player,stage,font,camera_x)
    if reveal is not None and reveal.active:
        reveal.draw(font,SCREEN_WIDTH,SCREEN_HEIGHT)
        return
    if getattr(stage,'sealed',False):
        from ending_view import draw_seal
        draw_seal(stage,camera_x,font)
        return
    if game.show_debug:
        stage.draw_debug(camera_x)
        player.draw_debug(camera_x)
        for enemy in game.enemies:
            enemy.draw_debug(camera_x)
    if not show_hud:return
    from combat_rewards import draw_rewards
    small,_=control_fonts()
    draw_rewards(player,camera_x,small)
    with blended():
        for y in range(SCREEN_HEIGHT - 112, SCREEN_HEIGHT, 4):
            alpha = min(210, (y - SCREEN_HEIGHT + 112) * 3)
            pico2d.draw_rectangle(0, y, SCREEN_WIDTH - 1, y + 3,
                                  9, 14, 23, a=alpha, filled=True)
        pico2d.draw_rectangle(0, 0, SCREEN_WIDTH - 1, 96, 9, 16, 25, a=240, filled=True)
        pico2d.draw_line(0,96,SCREEN_WIDTH-1,96,57,72,83,a=210)
    hp_color = (160, 239, 183) if player.heal_effect > 0 else (235, 240, 245)
    font.draw(20, SCREEN_HEIGHT - 28, f'체력 {player.health} / 3', hp_color)
    battery_color = (255, 215, 126) if player.battery >= 50 else (238, 145, 118)
    font.draw(170, SCREEN_HEIGHT - 28,
              f'배터리 {player.battery} / {player.max_battery}', battery_color)
    if player.light is not None:
        seconds = ceil(player.light.remaining * 10) / 10
        font.draw(440, SCREEN_HEIGHT - 28, f'조명 {seconds:.1f}초', (255, 221, 146))
    minutes, seconds = divmod(int(game.play_time), 60)
    font.draw(840, SCREEN_HEIGHT - 28, f'{minutes:02}:{seconds:02}', (164, 175, 192))
    font.draw(20, SCREEN_HEIGHT - 58, stage.objective, (188, 200, 212))
    small.draw(840, SCREEN_HEIGHT-54, f'{player.money} G', (255, 213, 128))
    small.draw(840, SCREEN_HEIGHT-76, f'전력 조각 {player.fragments}', (170, 197, 211))
    if hasattr(stage, 'hud_status'):
        font.draw(635, SCREEN_HEIGHT - 28, stage.hud_status, (255, 223, 137))
    elif stage.fuse_state != 'ABSENT':
        if stage.stage_id=='residential' and stage.fuse_state=='CARRIED':
            from power_objectives import draw_fuse_art
            draw_fuse_art(621,SCREEN_HEIGHT-28,22)
        label = {'WORLD': '미획득', 'CARRIED': '보유', 'INSTALLED': '설치 완료'}[stage.fuse_state]
        font.draw(635, SCREEN_HEIGHT - 28, f'퓨즈 {label}', (255, 223, 137))
    from discovery_doors import room_prompt
    room_hint = room_prompt(stage,player)
    prompt = room_hint or stage.interaction_prompt(player)
    if prompt is not None:
        x, y, label = prompt
        supply = next((box for box in stage.supply_boxes
                       if not box.opened and (box.x,box.feet_y)==(x,y)),None)
        if room_hint is not None:
            if label.startswith('E: '):
                draw_local_interaction(x-camera_x-158,y+116,label[3:],151)
            elif stage.stage_id=='residential':
                draw_local_interaction(x-camera_x-155,y+106,label,103)
            else:
                prompt_x=max(14,min(SCREEN_WIDTH-182,x-camera_x-81))
                small,_=control_fonts()
                pico2d.draw_rectangle(prompt_x,y+170,prompt_x+168,y+195,19,31,37,filled=True)
                small.draw(prompt_x+9,y+183,label,(239,194,128))
        elif supply is not None and room_hint is None:
            draw_supply_prompt(supply,stage.supply_lock_reason(supply),camera_x,SCREEN_WIDTH)
        elif stage.stage_id=='residential' and (box:=stage.nearby_supply(player)) is not None and (x,y)==(box.x,box.feet_y):
            draw_local_interaction(x-camera_x+24,y+100,label.removeprefix('E: '),166)
        elif stage.stage_id == 'hospital' and (x,y) in (*stage.call_positions,(stage.lift.x,stage.lift.y)):
            from hospital_transfer_view import draw_transfer_prompt
            draw_transfer_prompt(x-camera_x,y,label)
        elif stage.stage_id == 'tower' and (x,y) in (stage.support_position, stage.emergency_position, stage.seal_position):
            # 핵실 설비는 자체 명판에 작동 상태와 입력 키를 표시한다.
            pass
        elif stage.stage_id != 'residential' or (x,y) != stage.exit_position:
            prompt_x = max(20, min(SCREEN_WIDTH - 220, x - camera_x - 55))
            font.draw(prompt_x, min(y + 132, 430), label, (255, 223, 137))
    if game.settings.key_hints:
        draw_controls(player,font)
    else:
        font.draw(20,82,{'sword':'광검','ring':'광륜','carbine':'축전총'}[player.weapon],(239,219,176))
    if stage.stage_id in ('substation','tower'):
        from guardian_view import draw_boss_hud
        draw_boss_hud(stage,font)
    small,_=control_fonts()
    for slot, label in enumerate(('치료제', '강화', '광탄', '보호막')):
        x = 616 + slot * 82
        selected = player.inventory.selected == slot
        pico2d.draw_rectangle(x, 6, x + 78, 60, 27, 33, 39, filled=True)
        pico2d.draw_rectangle(x, 6, x + 78, 60, *( (244, 206, 119) if selected else (68, 77, 88)))
        small.draw(x + 5, 47, f'{slot + 1} {label}' if game.settings.key_hints else label, (235, 223, 192))
        draw_item(slot, x + 23, 22, 28)
        small.draw(x + 43, 22, f'{player.inventory.counts[slot]}/2', (220, 228, 228))
    selected_name = ITEM_NAMES[player.inventory.selected]
    item_hint = f'1~4 선택   F {"유지·놓아 투척" if player.inventory.selected==LIGHT_BOMB else "사용"}  ·  {selected_name}'
    small.draw(616,81,item_hint if game.settings.key_hints else selected_name,(213,199,165))
    with blended():
        draw_buff_timers(font, player.item_effects)
    if player.notice_time > 0:
        font.draw(20, SCREEN_HEIGHT - 84, player.notice, (255, 195, 110))


def draw_local_interaction(left,y,label,width):
    from controls_view import keycap
    small,key_font=control_fonts()
    left=max(13,min(SCREEN_WIDTH-width-13,left))
    pico2d.draw_rectangle(left-7,y-14,left+width-7,y+14,19,23,27,filled=True)
    keycap('E',label,left,y,small,key_font,width=23)


def draw_session(game, font, menu_font, title_font):
    clear_frame()
    if game.state == 'TITLE':
        draw_title(game,font,menu_font,title_font,SCREEN_WIDTH,SCREEN_HEIGHT)
    elif game.state in ('SETTINGS','HELP'):
        from settings_view import draw_settings, draw_help
        (draw_settings if game.state=='SETTINGS' else draw_help)(game,menu_font)
    elif game.state == 'FIELD_GUIDE':
        from field_guide_view import draw_field_guide
        draw_field_guide(game.guide_page,font,menu_font)
    elif game.state=='ROOM' or game.state=='PAUSED' and game.side_room is not None:
        from side_room_view import draw_room
        draw_room(game,font,menu_font)
        if game.state=='PAUSED':choice_overlay(menu_font,'일시정지',game.PAUSE_ITEMS,game.selection,'선택 공간과 바깥 진행이 멈춰 있습니다.')
    elif game.state=='SIDE_ROOM_ENTER':
        from side_room_view import draw_room,draw_room_entry
        if game.side_room is None:draw_game(game,font,show_hud=False)
        else:draw_room(game,font,menu_font)
        draw_room_entry(game,menu_font)
    elif game.state == 'CITY_MAP':
        draw_city_map(game, font, menu_font)
    elif game.state == 'MANAGEMENT':
        if game.weapon_tip_open:draw_weapon_acquired(font,menu_font)
        else:draw_management(game, font, menu_font)
    elif game.state=='TRANSITION':
        draw_stage_transition(game,font,menu_font,lambda: draw_game(game,font,show_hud=False))
    elif game.state == 'STAGE_EXIT':
        draw_game(game, font, show_hud=False)
        draw_exit_cut(game.transition_elapsed, game.STAGE_EXIT_TIME)
    elif game.state=='ENDING':
        from ending_view import draw_ending
        draw_ending(game,font,menu_font)
    elif game.state in ('PLAY', 'PAUSED', 'STAGE_CLEAR'):
        if game.guardian_finish is not None:
            from guardian_finish_view import draw_cinematic
            draw_cinematic(game,lambda camera_x: draw_game(game,font,False,finish_camera=camera_x))
        else:
            draw_game(game, font, show_hud=game.state=='PLAY')
        if game.state == 'PAUSED':
            warning='구간 진행과 자원을 초기화합니다.' if game.PAUSE_ITEMS[game.selection]=='스테이지 재시작' else ''
            choice_overlay(menu_font,'일시정지',game.PAUSE_ITEMS,game.selection,
                           '플레이 시간과 모든 효과가 멈춰 있습니다.',warning)
        elif game.state == 'STAGE_CLEAR':
            choice_overlay(menu_font,f'{game.stage.name} 복구 완료',game.clear_items,
                           game.selection,'지도·관리소에서 다음 구역을 준비하세요.',escape_label='타이틀')
