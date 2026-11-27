"""무기 획득과 구역 이동을 다른 화면 정보 없이 한 번에 전달한다."""

import pico2d
from effects import blended,glow
from enemy_art import draw_halo
from menu_ui import header,footer,body_font,TEXT,MUTED,GOLD
from controls_view import keycap,fonts as control_fonts
from stage_preview import draw_preview
from title_view import draw_city_background
from window import SCREEN_HEIGHT, SCREEN_WIDTH


ROUTES = {
    'residential': ('01', '운하 주택가', '운하 도시 → 주택가 대피소',
                    '다리를 건너려면 주택가의 전력을 복구하세요.', GOLD),
    'hospital': ('02', '운하 병원', '주택가 출구 → 병원 중앙 로비',
                 '두 부품을 찾아 병원의 비상 전원을 복구하세요.', (146, 226, 202)),
    'substation': ('03', '중앙 변전소', '병원 연결 통로 → 변전소 입구',
                    '차단기를 복구해 조명탑 승강기에 전력을 연결하세요.', (246, 190, 109)),
}


def draw_weapon_acquired(font,heading):
    pico2d.draw_rectangle(0,0,959,539,7,13,23,filled=True)
    header(heading,'새 무기 획득','광륜 · 돌아오는 궤적으로 후방을 공격하는 무기')
    heading.draw(94,370,'광륜',GOLD)
    with blended():
        glow(749,247,106,(255,194,95),alpha=60)
        draw_halo(749,247,size=156)
    small,key_font=control_fonts()
    keycap('A','광검과 광륜 전환',94,303,small,key_font)
    keycap('W','유지하여 조준 · 놓아서 투척',94,260,small,key_font)
    keycap('← →','방향',94,217,small,key_font)
    keycap('↑ ↓','각도 조절',312,217,small,key_font)
    body_font().draw(94,156,'투척당 배터리 10 · 복귀 후 1초 대기',GOLD)
    body_font().draw(94,125,'조준 취소는 배터리를 쓰지 않습니다.',MUTED)
    footer(((94,'E','확인 후 장비 강화'),))


def draw_stage_transition(game, font, heading, draw_arrival):
    stage_id=game.stage.stage_id if game.transition_swapped else game.stage.next_stage_id
    if stage_id=='tower':
        from tower_view import draw_ascent
        draw_ascent(game,font,heading)
        return
    if stage_id in ROUTES:
        draw_route_transition(game, font, heading, stage_id, draw_arrival)


def draw_route_transition(game, font, heading, stage_id, draw_arrival):
    t = game.transition_elapsed / game.transition_duration
    if t >= .5:
        draw_arrival()
    else:
        draw_city_background(SCREEN_WIDTH, SCREEN_HEIGHT, 6 - 24*t)

    # 가장 어두운 순간에 도시 밖 장면을 실제 시작 위치로 바꾼다.
    with blended():
        dip = max(0, 1 - abs(t - .5) / .14)
        shade = max(88 if t < .5 else 0, round(235 * dip))
        if shade:
            pico2d.draw_rectangle(0, 0, SCREEN_WIDTH - 1, SCREEN_HEIGHT - 1,
                                  5, 11, 18, a=shade, filled=True)

    if stage_id != 'residential' and t < .42:
        draw_preview(stage_id, 508, 153, 394, 182)

    exit_fade = min(1, (1 - t) / .18)
    width = 442
    x = 57
    with blended():
        pico2d.draw_rectangle(x, 226, x + width, 401, 8, 20, 29,
                              a=round(221 * exit_fade), filled=True)
        pico2d.draw_line(x, 401, x + width, 401, 117, 151, 151,
                         a=round(170 * exit_fade))
        bar = round(34 * exit_fade)
        if bar:
            pico2d.draw_rectangle(0, 0, SCREEN_WIDTH - 1, bar, 6, 12, 19, filled=True)
            pico2d.draw_rectangle(0, SCREEN_HEIGHT - bar, SCREEN_WIDTH - 1, SCREEN_HEIGHT - 1,
                                  6, 12, 19, filled=True)
    if t >= .975:
        return

    prefix, destination, route, objective, color = ROUTES[stage_id]
    small = body_font()
    small.draw(x + 22, 377, f'{prefix}  /  {"구역 도착" if t >= .5 else "이동 중"}', color)
    heading.draw(x + 22, 339, destination, TEXT)
    font.draw(x + 22, 297, route, MUTED)
    pico2d.draw_line(x + 22, 268, x + width - 22, 268, 65, 92, 101)
    reached = x + 22 + round((width - 44) * t)
    pico2d.draw_line(x + 22, 268, reached, 268, *color)
    pico2d.draw_circle(reached, 268, 4, *color, filled=True)
    small.draw(x + 22, 245, objective, TEXT)


def draw_exit_cut(elapsed, duration):
    bars = min(34, round(elapsed * 140))
    if bars:
        pico2d.draw_rectangle(0, 0, SCREEN_WIDTH - 1, bars, 6, 12, 19, filled=True)
        pico2d.draw_rectangle(0, SCREEN_HEIGHT - bars, SCREEN_WIDTH - 1, SCREEN_HEIGHT - 1,
                              6, 12, 19, filled=True)
    fade = max(0, (elapsed - .84) / (duration - .84))
    if fade:
        with blended():
            pico2d.draw_rectangle(0, 0, SCREEN_WIDTH - 1, SCREEN_HEIGHT - 1,
                                  6, 12, 19, a=round(212 * fade), filled=True)
