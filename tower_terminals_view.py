"""조명탑 설비의 외형과 상태 안내."""

import pico2d

from controls_view import fonts
from defense_view import LIVE, WARNING, draw_mark
from effects import blended, glow, segment
from halo import HALO_COST
from tower import DEFENSE_HOLD, DEFENSE_X
from window import SCREEN_WIDTH


AMBER = (244, 181, 98)
VIOLET = (205, 167, 241)
READY = (172, 237, 172)
TEXT = (217, 227, 230)
DIM = (124, 140, 151)


def draw_defense(scene, x, y, wall_x):
    scene.sprite('transformer', x, y, 35, 67)
    for side in (-1, 1):
        base = x + side * 27
        tip = x + side * 17
        segment((base, y+19), (tip, y+60), (49, 65, 73), 13)
        segment((base+side*2, y+23), (tip+side*2, y+60), (136, 172, 166), 3)
        segment((tip-5, y+59), (tip+5, y+59), (134, 180, 168), 4)
    pico2d.draw_circle(round(x), y+51, 16, 16, 33, 42, filled=True)
    pico2d.draw_circle(round(x), y+51, 16, 94, 138, 138)
    segment((x+27, y+7), (wall_x, y+7), (86, 146, 137), 3)
    pico2d.draw_rectangle(wall_x-16, y+1, wall_x+16, y+8, 55, 75, 78, filled=True)
    for dx in (-12, -4, 4):
        segment((wall_x+dx, y+2), (wall_x+dx+4, y+7), (168, 139, 89), 2)


def draw_reserve(x, y):
    # 낮고 넓은 비상전원함. 바닥의 용접 받침과 주황색 덮개가 본체를 구분한다.
    pico2d.draw_rectangle(x-30, y, x+30, y+8, 39, 49, 56, filled=True)
    pico2d.draw_rectangle(x-26, y+6, x+26, y+36, 78, 49, 31, filled=True)
    pico2d.draw_rectangle(x-26, y+6, x+26, y+36, 151, 106, 69)
    pico2d.draw_rectangle(x-29, y+34, x+29, y+43, 189, 124, 62, filled=True)
    segment((x-24, y+42), (x+24, y+42), (226, 173, 100), 2)
    pico2d.draw_rectangle(x-11, y+9, x+11, y+32, 31, 27, 25, filled=True)
    for dx in (-23, 17):
        pico2d.draw_rectangle(x+dx, y+13, x+dx+6, y+30, 125, 102, 83, filled=True)
        pico2d.draw_line(x+dx+1, y+15, x+dx+1, y+28, 175, 154, 117)


def draw_seal_console(scene, x, y):
    # 계기판과 레버가 달린 높은 조작반. 측면 배선은 그림자 핵을 향한다.
    segment((x-21, y+11), (x-36, y+14), (108, 84, 124), 4)
    segment((x-36, y+14), (x-50, y+29), (108, 84, 124), 4)
    scene.sprite('breaker', x, y, 107, 72)
    pico2d.draw_rectangle(x-16, y+40, x+12, y+61, 27, 21, 39, filled=True)
    pico2d.draw_rectangle(x-16, y+40, x+12, y+61, 117, 92, 138)


def draw_hardware(scene, stage, camera_x):
    x, y = stage.charger_position
    scene.sprite('charger', x-camera_x, y, 78, 51,
                 opacity=.55 if stage.boss_active else 1)
    x, y = stage.support_position
    draw_defense(scene, x-camera_x, y, DEFENSE_X-camera_x)
    x, y = stage.emergency_position
    draw_reserve(x-camera_x, y)
    x, y = stage.seal_position
    draw_seal_console(scene, x-camera_x, y)


def draw_bolt(x, y, color):
    points = ((x+3, y+8), (x-4, y), (x+2, y), (x-2, y-8))
    for a, b in zip(points, points[1:]):
        segment(a, b, color, 2)


def draw_seal_mark(x, y, color):
    points = ((x, y+8), (x+7, y), (x, y-8), (x-7, y), (x, y+8))
    for a, b in zip(points, points[1:]):
        segment(a, b, color, 2)
    pico2d.draw_circle(round(x), round(y), 2, *color, filled=True)


def draw_plate(x, y, title, detail, color, mark):
    small, compact = fonts()
    width = max(small.measure(title)[0]+40, compact.measure(detail)[0]+24, 104)
    left = max(8, min(SCREEN_WIDTH-width-8, round(x-width/2)))
    with blended():
        pico2d.draw_rectangle(left, y, left+width, y+44, 11, 20, 30, a=237, filled=True)
    pico2d.draw_rectangle(left, y, left+width, y+44, 64, 80, 92)
    segment((left, y+44), (left+width, y+44), color, 2)
    mark(left+16, y+30, color)
    small.draw(left+31, y+30, title, color)
    compact.draw(left+10, y+12, detail, TEXT)


def defense_detail(stage, actionable):
    if stage.guard_complete('core'):
        return '교전 종료'
    if not stage.support_enabled:
        return '병원 회로 미연결'
    if stage.support_used:
        return '사용 완료' if stage.defense_height <= 0 else '방호벽 작동 중'
    if not stage.boss_active:
        return '병원 연결 완료 · 교전 대기'
    return f'파동 {DEFENSE_HOLD:g}초 차단' + (' · E' if actionable else '')


def reserve_detail(stage, player, actionable):
    if stage.emergency_used:
        return '1회 보충 완료'
    if not stage.guard_complete('core'):
        return '수호자 처치 후 사용'
    if stage.core_cut:
        return '봉인 고리 절단 완료'
    if player.battery >= HALO_COST:
        return '광륜 배터리 확보 완료'
    return f'배터리 {HALO_COST}까지 보충' + (' · E' if actionable else '')


def seal_detail(stage, ready, actionable):
    if ready:
        return '빛 주입 · E' if actionable else '빛 주입 가능'
    if stage.core_cut:
        return '고리 해체 중'
    return '봉인 고리 절단 필요' if stage.guard_complete('core') else '수호자 처치 필요'


def draw_signs(stage, player, camera_x):
    if stage.sealed or stage.backflow is not None:
        return
    prompt = stage.interaction_prompt(player)
    target = prompt[:2] if prompt is not None else None
    boss = stage.boss_actor
    wave_warning = (stage.boss_active and stage.support_enabled and not stage.support_used
                    and boss is not None and boss.state == 'WAVE_WINDUP')
    defense_color = WARNING if wave_warning else LIVE
    seal_ready = stage.core_cut and stage.core_cut_elapsed >= .8
    signs = (
        (stage.support_position, 94, 51, '방호벽', defense_detail(stage, target == stage.support_position),
         defense_color, LIVE if stage.support_enabled and not stage.support_used and not stage.guard_complete('core') else DIM, draw_mark),
        (stage.emergency_position, 60, 20, '비상전원', reserve_detail(stage, player, target == stage.emergency_position),
         AMBER, AMBER if stage.core_state == 'EXPOSED' and not stage.emergency_used and player.battery < HALO_COST else DIM, draw_bolt),
        (stage.seal_position, 119, 51, '봉쇄 단말기', seal_detail(stage, seal_ready, target == stage.seal_position), READY if seal_ready else VIOLET,
         READY if seal_ready else VIOLET if stage.core_state == 'EXPOSED' else DIM, draw_seal_mark),
    )
    for position, offset, face, title, detail, accent, indicator, mark in signs:
        world_x, y = position
        x = world_x-camera_x
        if 18 <= x <= SCREEN_WIDTH-18:
            if indicator != DIM:
                with blended():
                    glow(x, y+face, 21, indicator, alpha=85)
            mark(x, y+face, indicator)
            if position == stage.support_position and stage.support_elapsed is not None:
                continue
            # 교전 중에는 바로 쓸 수 있는 방호벽과 가까운 설비만 읽을 수 있게 한다.
            if not stage.boss_active or position == stage.support_position or abs(world_x-player.x) <= 72:
                draw_plate(x, y+offset, title, detail, accent, mark)
