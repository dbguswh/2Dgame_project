"""전용 조명탑 배경과 기존 핵/장치 스프라이트를 조립한다."""
import pico2d
from substation_scene import SubstationScene, ROOT
from effects import blended, glow, segment

_ascent_scene=None

def clear_resources():
    global _ascent_scene
    _ascent_scene=None


class TowerScene(SubstationScene):
    def __init__(self):
        super().__init__()
        self.background=pico2d.load_image(str(ROOT/'illumination_tower.png'))

    def draw(self,stage,camera_x,width,height):
        self.background.draw((2880+stage.width)/2-camera_x,270,stage.width-2880,540)
        self.floor(camera_x,width)
        for wx in (3918,4115):
            x = wx-camera_x
            if -100<x<width+100:
                self.sprite('transformer',x,98,120,100,opacity=.8)
                for dx in (-16,16):
                    segment((x+dx,181),(x+dx,400),(58,71,91),7)
                segment((x-34,399),(x+34,399),(112,111,101),6)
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
        from defense_view import draw_station
        draw_station(self,stage,camera_x)


def draw_ascent(game,font,heading):
    """실제 승강기 원화와 탑의 수직 설비를 사용한 상승 장면."""
    global _ascent_scene
    from math import sin,pi
    if _ascent_scene is None:_ascent_scene=TowerScene()
    t=game.transition_elapsed/max(.01,game.transition_duration)
    pico2d.draw_rectangle(0,0,959,539,6,12,21,filled=True)
    image=_ascent_scene.background
    image.opacify(.48)
    try:image.draw(480,270+(1-t)*90,960,720)
    finally:image.opacify(1)
    with blended():pico2d.draw_rectangle(0,0,959,539,6,12,21,a=95,filled=True)
    for x in (255,345,615,705):
        segment((x,0),(x,540),(39,57,72),9)
        segment((x+3,0),(x+3,540),(112,126,126),2)
        for i in range(9):
            y=(i*100-game.transition_elapsed*210)%800-130
            segment((x-10,y),(x+10,y),(148,130,91),4)
    for x in (408,552):
        segment((x,360),(x,540),(49,60,66),5)
        segment((x+1,360),(x+1,540),(164,151,119),1)
    _ascent_scene.sprite('lift',480,143,230,236)
    p=game.player;old_y=p.feet_y
    try:
        p.feet_y=169;p.draw(p.x-480)
    finally:p.feet_y=old_y
    segment((374,169),(586,169),(235,202,126),3)
    with blended():
        for x in (381,579):glow(x,334,12,(249,206,122),alpha=90)
        for y in range(415,540,4):
            pico2d.draw_rectangle(0,y,959,y+4,5,11,20,a=min(230,(y-410)*3),filled=True)
    heading.draw(120,474,'중앙 조명탑',(240,218,171))
    font.draw(120,435,'전용 승강기 상승 · 도시의 핵심부로 진입합니다',(179,200,215))
    segment((120,408),(840,408),(52,61,65),2)
    segment((120,408),(120+720*t,408),(221,188,122),2)
