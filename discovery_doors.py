"""필수 길을 바꾸지 않는 두 고정 선택 공간의 입구."""
from math import sin
import pico2d
from effects import blended,glow,segment

DOORS={'residential':('workshop',1728,96),'hospital':('control',2432,96)}


def room_available(stage):
    return stage.stage_id!='hospital' or stage.parts['B']


def nearby_room(stage,player):
    door=DOORS.get(stage.stage_id)
    if door is None or not room_available(stage):return None
    kind,x,y=door
    if (abs(player.x-x)<=36 and abs(player.feet_y-y)<=8 and player.motion.on_ground
            and not player.is_attacking and player.light_cast<=0
            and player.bomb_aim is None and player.halo_aim is None and player.heavy_charge is None
            and not getattr(stage,'controls_locked',False)):
        return kind
    return None


def room_prompt(stage,player):
    kind=nearby_room(stage,player)
    if kind is None:return None
    _,x,y=DOORS[stage.stage_id]
    return x,y,'E: 안쪽 정비실 살펴보기' if kind=='workshop' else 'E: 낡은 제어실 살펴보기'


def draw_doors(stage,camera_x,cues_only=False):
    door=DOORS.get(stage.stage_id)
    if door is None:return
    kind,wx,y=door;x=wx-camera_x
    if not -75<x<1035:return
    enabled=room_available(stage)
    color=(241,184,96) if kind=='workshop' else (116,199,207) if enabled else (117,123,119)
    if cues_only:
        with blended():
            glow(x+36,y+87,12,color,alpha=75)
            segment((x+30,y+95),(x+42,y+95),color,2)
        return
    pico2d.draw_rectangle(x-33,y,x+33,y+122,19,29,36,filled=True)
    for dx in (-34,34):segment((x+dx,y),(x+dx,y+126),(103,112,112),5)
    segment((x-36,y+125),(x+36,y+125),(152,139,109),6)
    pico2d.draw_rectangle(x-26,y+3,x+12,y+116,42,51,53,filled=True)
    for yy in (30,70,108):segment((x-24,y+yy),(x+10,y+yy),(84,91,87),2)
    segment((x+12,y+4),(x+12,y+116),color,2)
    if enabled:
        pico2d.draw_rectangle(x+14,y+4,x+27,y+114,28,23,20 if kind=='workshop' else 34,filled=True)
        segment((x+24,y+8),(x+24,y+110),color,2)
    pico2d.draw_circle(x+4,y+58,3,185,155,103,filled=True)
    if kind=='control':
        segment((x-79,y+105),(x-42,y+105),(98,100,79),4)
        segment((x-42,y+105),(x-42,y+68),(98,100,79),4)
        for yy in (78,90,102):pico2d.draw_circle(x-42,y+yy,2,*color,filled=True)
