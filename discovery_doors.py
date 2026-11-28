"""필수 길을 바꾸지 않는 두 고정 선택 공간의 입구."""
import pico2d
from effects import blended,glow,segment

DOORS={'residential':('workshop',1592,96),'hospital':('control',2080,96)}


def room_available(stage):
    return stage.stage_id!='hospital' or stage.parts['B']


def near_door(stage,player):
    door=DOORS.get(stage.stage_id)
    if door is None:return None
    kind,x,y=door
    if (abs(player.x-x)<=36 and abs(player.feet_y-y)<=8 and player.motion.on_ground
            and not player.is_attacking and player.light_cast<=0
            and player.bomb_aim is None and player.halo_aim is None and player.heavy_charge is None
            and not getattr(stage,'controls_locked',False)):
        return kind
    return None


def nearby_room(stage,player):
    return near_door(stage,player) if room_available(stage) else None


def room_prompt(stage,player):
    kind=near_door(stage,player)
    if kind is None:return None
    _,x,y=DOORS[stage.stage_id]
    if kind=='workshop':return x,y,'들어가기'
    if room_available(stage):return x,y,'E: 제어실 들어가기'
    if abs(player.x-x)<=30:return x,y,'B 모듈 회수 후 진입'
    return None


def draw_doors(stage,camera_x,cues_only=False):
    door=DOORS.get(stage.stage_id)
    if door is None:return
    kind,wx,y=door;x=wx-camera_x
    if not -75<x<1035:return
    if kind=='control':
        draw_control_entry(x,y,room_available(stage),cues_only)
        return
    if cues_only:
        draw_workshop_marker(x,y)
        return
    from carbine_view import draw_prop,art
    data,_=art('environments/workshop_entrance')
    _,_,width,height=data['rect']
    draw_prop(x,y+70,140*width/height,'environments/workshop_entrance')
    color=(241,184,96)
    with blended():
        glow(x+36,y+87,9,color,alpha=60)
        segment((x+30,y+95),(x+42,y+95),color,2)


def draw_control_entry(x,y,enabled,cues_only):
    from defense_view import draw_mark, LIVE, WARNING
    color=LIVE if enabled else WARNING
    if not cues_only:
        from hospital_access_view import draw_passage
        draw_passage(x,y,.33 if enabled else 0,148)
        segment((x-35,y+2),(x+35,y+2),(106,135,132),3)
        for dx in (-39,39):
            segment((x+dx,y+41),(x+dx,y+96),(44,65,71),6)
            segment((x+dx,y+64),(x+dx,y+88),color,2)
        if not enabled:
            segment((x-22,y+52),(x+22,y+52),(52,66,71),8)
            segment((x-21,y+54),(x+21,y+54),color,2)
        return
    from menu_ui import body_font
    with blended():
        glow(x,y+18,47,color,alpha=90 if enabled else 30,squash=.30)
        glow(x+39,y+78,23,color,alpha=80)
    pico2d.draw_rectangle(x-79,y+143,x+79,y+169,15,33,41,filled=True)
    pico2d.draw_rectangle(x-79,y+143,x+79,y+169,119,158,152)
    draw_mark(x-61,y+156,color)
    body_font().draw(x-44,y+156,'오래된 제어실',(222,240,227))


def draw_workshop_marker(x,y):
    from menu_ui import body_font
    with blended():
        glow(x+34,y+96,59,(244,173,76),alpha=91)
        glow(x+11,y+4,83,(247,174,76),alpha=85,squash=.18)
        glow(x+34,y+96,18,(255,206,116),alpha=120)
    # 문 위 간판은 옥상 전경 아래 간격에 고정한다.
    pico2d.draw_rectangle(x-61,y+139,x+61,y+165,62,42,24,filled=True)
    pico2d.draw_rectangle(x-58,y+142,x+58,y+162,19,21,24,filled=True)
    pico2d.draw_rectangle(x-61,y+139,x+61,y+165,177,131,76)
    for offset in (-54,54):pico2d.draw_circle(x+offset,y+152,2,210,163,96,filled=True)
    body_font().draw(x-44,y+152,'낡은 정비실',(252,222,166))
