"""병원 통로·층·회수 지점을 실제 지형에 맞춰 읽히게 하는 환경 표현."""
import pico2d
from effects import blended,glow,segment
import hospital_equipment as equipment

AMBER=(240,194,112)
GREEN=(146,222,177)
DIM=(67,99,109)


def route(stage,key):
    """계단 착지점과 연결된 복도. 위치는 충돌 지형에서 가져온다."""
    if key=='B':
        return [stage.fixture_position,stage.call_positions[0],(stage.lift.x,96),
                (stage.lift.x,288),(1936,288),(2112,288),(2192,240),(2288,288),(2480,288),
                (stage.part_positions['B'][0],288)]
    ledges=stage.ascent_ledges if key=='A' else stage.maintenance_ledges
    gallery=stage.archive_gallery if key=='A' else stage.maintenance_gallery
    end=stage.part_positions[key]
    near=ledges[0].right+40 if key=='A' else ledges[0].left-40
    start=stage.doors[key].x
    if key=='A' and not stage.ward.activated:
        return [stage.fixture_position,(start,96),(704,96),(448,96),(384,128),(304,96),stage.ward.power_position]
    far=gallery.right-24 if key=='A' else gallery.left+24
    approach=[stage.ward.power_position,(304,96),(384,128),(448,96),(704,96)] if key=='A' else [(stage.fixture_position[0],96),(start,96),(near,96)]
    return [*approach,*[( (s.left+s.right)/2,s.top) for s in ledges],
            (far,gallery.top),(end[0],end[1]-16)]


def path_active(stage,key):
    return not stage.fixture_powered and stage.carried_key is None and stage.circuit==key


def draw_structure(stage,camera_x,width):
    # 상층의 병실 기둥은 뒤쪽 장식이고 실제 발판 상판은 기존 충돌선과 일치한다.
    for key,gallery in (('A',stage.archive_gallery),('B',stage.maintenance_gallery)):
        a,b,y=gallery.left-camera_x,gallery.right-camera_x,gallery.top
        if b<0 or a>width:continue
        for wx in range(int(gallery.left)+32,int(gallery.right),128):
            x=wx-camera_x
            if not -20<x<width+20:continue
            segment((x,98),(x,y-16),(32,48,56),12)
            segment((x-3,98),(x-3,y-16),(81,109,113),2)
            segment((x-14,y-16),(x+14,y-16),(119,136,130),4)
        # 상승 구간의 받침은 아래쪽에서 이어지고 점프해야 하는 틈은 비워 둔다.
        ledges=stage.ascent_ledges if key=='A' else stage.maintenance_ledges
        direction=-1 if key=='A' else 1
        for solid in ledges[1:]:
            x=(solid.left+solid.right)/2-camera_x
            segment((x-direction*22,solid.top-14),(x-direction*54,solid.top-53),(37,56,65),8)
            segment((x-direction*22,solid.top-14),(x-direction*54,solid.top-53),(105,129,130),2)
    # 중앙의 의료 표식과 두 갈래 배전선. 큰 불투명 안내판을 사용하지 않는다.
    fx,fy=stage.fixture_position;x=fx-camera_x
    if -180<x<width+180:
        equipment.draw_sprite('door_frame',x,fy-1,195,138)
        cross(x,fy+167,9,GREEN if stage.fixture_powered else (139,181,177))
        for direction,key in ((-1,'A'),(1,'B')):
            color=GREEN if stage.installed[key] else AMBER if path_active(stage,key) else DIM
            segment((x+direction*22,fy+135),(x+direction*116,fy+135),(28,43,51),7)
            segment((x+direction*22,fy+135),(x+direction*116,fy+135),color,2)
            arrow(x+direction*116,fy+135,direction,color,5)


def cross(x,y,size,color):
    pico2d.draw_rectangle(x-size/3,y-size,x+size/3,y+size,*color,filled=True)
    pico2d.draw_rectangle(x-size,y-size/3,x+size,y+size/3,*color,filled=True)


def arrow(x,y,direction,color,size=5,alpha=220):
    pico2d.draw_line(x-direction*size,y-size,x,y,*color,a=alpha)
    pico2d.draw_line(x-direction*size,y+size,x,y,*color,a=alpha)


def draw_part_station(stage,key,camera_x,signals=False,player=None):
    wx,py=stage.part_positions[key];x=wx-camera_x;floor=py-16
    if not -100<x<1060:return
    present=not stage.parts[key]
    available=stage.room_cleared[key] and stage.powered_circuit==key and stage.carried_key is None
    color=AMBER if available else (132,172,178) if present else DIM
    if signals:
        #  목표의 작은 자체 발광만 마스크 위에 그린다. 실제 전투 조명은 만들지 않는다.
        if not present:return
        with blended():
            glow(x,floor+68,47,color,alpha=90 if available else 34,squash=1.2)
        overlap_player=player is not None and abs(player.x-wx)<64 and abs(player.feet_y-floor)<112
        if not overlap_player:draw_part(key,x,floor,1 if available else .7)
        if not stage.room_cleared[key]:
            # 보호 유리의 잠금 가로대가 실제 처치 조건을 나타낸다.
            segment((x-28,floor+35),(x+28,floor+35),(160,103,169),3)
            pico2d.draw_rectangle(x-5,floor+28,x+5,floor+40,38,34,49,filled=True)
            pico2d.draw_rectangle(x-5,floor+28,x+5,floor+40,160,103,169)
        return
    equipment.draw_sprite('door_frame',x,floor,136,134)
    equipment.draw_sprite('repair',x,floor,58,70)
    for dx in (-48,48):
        segment((x+dx,floor+8),(x+dx,floor+115),(50,74,81),6)
        segment((x+dx,floor+8),(x+dx,floor+115),(125,153,151),1)
    cross(x,floor+117,7,(139,174,170))
    segment((x-46,floor),(x+46,floor),(146,159,145),4)
    for dx in (-38,38):
        pico2d.draw_rectangle(x+dx-3,floor+7,x+dx+3,floor+13,*color,filled=True)
    if present:draw_part(key,x,floor,1 if available else .7)


def draw_part(key,x,floor,opacity=1):
    if key=='A':
        from power_objectives import draw_fuse_art
        draw_fuse_art(x,floor+70,62,opacity)
    else:
        equipment.draw_sprite('selector',x,floor+43,54,39)


def draw_path_signals(stage,player,camera_x,width=960):
    carrying=stage.carried_key
    for key in ('A','B'):
        points=route(stage,key)
        active=path_active(stage,key)
        repaired=stage.installed[key]
        if carrying==key:
            # 귀환은 올라온 상층 대신 아래 복도로 중앙을 향한다.
            points=[(496,96),(704,96),(816,144),(920,96),stage.fixture_position] if key=='A' else [(stage.part_positions[key][0],96),stage.fixture_position]
            active=True
        color=GREEN if repaired else AMBER if active else DIM
        alpha=205 if active else 85 if repaired else 48
        with blended():
            for (ax,ay),(bx,by) in zip(points,points[1:]):
                # 수평 바닥 가장자리에 삽입한 유도등. 높이가 바뀌는 틈은 계단 끝점으로 표시한다.
                if ay==by:
                    left,right=sorted((ax,bx))
                    for wx in range(int(left)+16,int(right),44):
                        sx=wx-camera_x
                        if not 8<sx<width-8:continue
                        direction=1 if bx>ax else -1
                        if carrying:direction=1 if stage.fixture_position[0]>wx else -1
                        arrow(sx,ay+7,direction,color,4,alpha)
                elif active:
                    for wx,wy in ((ax,ay),(bx,by)):
                        sx=wx-camera_x
                        if 0<sx<width:
                            pico2d.draw_line(sx-12,wy+2,sx+12,wy+2,*color,a=alpha)
                            glow(sx,wy+3,13,color,alpha=38,squash=.35)
            # 현재 탐색 구역의 상판을 밝게 구분하여 오를 발판을 배경에서 분리한다.
            if active and not carrying and (key!='A' or stage.ward.activated):
                ledges=stage.ascent_ledges if key=='A' else stage.maintenance_ledges
                galleries=stage.archive_pieces if key=='A' else (*stage.transfer_pieces,stage.maintenance_gallery)
                if key=='A' and not stage.ward.hatch_open:galleries=(*galleries,stage.ward.hatch_solid)
                for solid in (*ledges,*galleries):
                    a,b=max(0,solid.left-camera_x),min(width,solid.right-camera_x)
                    if a<b:pico2d.draw_line(a,solid.top,b,solid.top,*color,a=160)
    # 복구 시 두 소켓에 불이 들어온 뒤 출구까지 짧은 녹색 동선이 이어진다.
    if stage.fixture_powered:
        fx,fy=stage.fixture_position;ex,ey=stage.exit_position
        with blended():
            for wx in range(int(fx)+20,int(ex),28):arrow(wx-camera_x,ey+7,1,GREEN,5)
            glow(ex-camera_x,ey+74,46,GREEN,alpha=65,squash=1.7)
