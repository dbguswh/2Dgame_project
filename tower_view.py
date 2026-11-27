"""전용 조명탑 배경과 기존 핵/장치 스프라이트를 조립한다."""
import pico2d
from substation_scene import SubstationScene, ROOT
from effects import blended, glow, segment


class TowerScene(SubstationScene):
    def __init__(self):
        super().__init__()
        self.background=pico2d.load_image(str(ROOT/'illumination_tower.png'))

    def draw(self,stage,camera_x,width,height):
        self.background.draw(480,270,960,540)
        self.floor(camera_x,width)
        from guardian_view import draw_arena
        from boss_devices_view import draw_devices
        draw_arena(stage,camera_x);draw_devices(stage,camera_x)
        x,y=stage.core_position
        self.sprite('containment',x-camera_x,y,176,180)
        x,y=stage.seal_position;x-=camera_x
        self.sprite('charger',x,y,84,58)
        color=(145,227,175) if stage.core_state=='WEAKENED' or stage.sealed else (122,83,142)
        pico2d.draw_rectangle(x-13,y+48,x+10,y+63,19,30,39,filled=True)
        for dy in (51,56,61):segment((x-10,y+dy),(x+7,y+dy),color,2)
        for position,enabled,used,scale in ((stage.charger_position,not stage.boss_started,False,78),
                                            (stage.support_position,stage.support_enabled,stage.support_used,72),
                                            (stage.emergency_position,stage.guard_complete('core'),stage.emergency_used,60)):
            x,y=position;x-=camera_x
            self.sprite('charger',x,y,scale,scale*.65,opacity=.5 if used or not enabled else 1)
            color=(125,220,232) if enabled and not used else (72,87,98)
            segment((x-22,y+scale+4),(x+22,y+scale+4),color,3)
            if enabled and not used:
                with blended():glow(x,y+scale*.72,17,color,alpha=65)
        for box in stage.supply_boxes:box.draw(camera_x)
        if not stage.arena_gate.is_open:
            x=stage.arena_gate.x-camera_x
            top=96+stage.arena_gate.height*(1-stage.arena_gate.progress)
            pico2d.draw_rectangle(x-18,96,x+18,top,37,47,59,filled=True)
            for dx in (-12,0,12):segment((x+dx,96),(x+dx,top),(130,112,91),3)
        # 고정된 청록 배선은 지원 연결 여부만 표시하며 전투용 광원은 아니다.
        if stage.support_enabled:
            x=stage.support_position[0]-camera_x
            segment((x,96),(x,196),(52,109,120),4)
            for y in (112,136,160,184):
                with blended():glow(x,y,4,(130,225,232),alpha=120 if not stage.support_used else 35)


def draw_ascent(game,font,heading):
    """배경 레일이 아래로 흐르는 동안 무기를 유지한 탑승 동작을 보여준다."""
    from math import sin,pi
    from context_motion import ContextMotion
    t=game.transition_elapsed/max(.01,game.transition_duration)
    pico2d.draw_rectangle(0,0,959,539,6,12,21,filled=True)
    for x in (220,345,615,740):
        segment((x,0),(x,540),(44,62,79),10)
        for i in range(9):
            y=(i*100+game.transition_elapsed*210)%800-130
            segment((x-15,y),(x+15,y),(108,108,97),4)
    for x in (378,582):segment((x,125),(x,392),(143,119,76),8)
    pico2d.draw_rectangle(385,155,575,169,58,72,82,filled=True)
    segment((385,169),(575,169),(234,205,135),4)
    for x in (408,552):segment((x,390),(x,540),(132,137,138),3)
    segment((378,392),(582,392),(189,154,93),9)
    p=game.player;old_y=p.feet_y
    try:
        p.feet_y=169;p.draw(p.x-480)
    finally:p.feet_y=old_y
    heading.draw(120,474,'중앙 조명탑', (240,218,171))
    font.draw(120,435,'전용 승강기 상승 · 도시의 핵심부로 진입합니다',(179,200,215))
    segment((120,408),(120+720*t,408),(221,188,122),2)
