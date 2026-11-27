"""변전소 전용 설비 이미지와 실제 발판에 맞춘 고압 배전 시설."""
import json
from pathlib import Path
from math import sin
import pico2d
from effects import blended,glow,segment
from supplies import draw_battery_pack

ROOT=Path(__file__).resolve().parent/'assets/images/environments'


class SubstationScene:
    def __init__(self):
        self.data=json.loads((ROOT/'substation_interiors.json').read_text(encoding='utf8'))
        self.image=pico2d.load_image(str(ROOT/self.data['image']))
        data=json.loads((ROOT/'substation_equipment.json').read_text(encoding='utf8'))
        self.equipment=pico2d.load_image(str(ROOT/data['image']))
        self.frames={f['name']:f['clip'] for f in data['frames']}
        data=json.loads((ROOT/'boss_devices.json').read_text(encoding='utf8'))
        self.device_image=pico2d.load_image(str(ROOT/data['image']));self.device_frames=data['frames']

    def sprite(self,name,x,bottom,height,width=None,opacity=1,crop=1):
        l,b,w,h=self.frames[name];h=int(h*crop)
        self.equipment.opacify(opacity)
        try:self.equipment.clip_draw(l,b,w,h,x,bottom+height/2,width or height*w/h,height)
        finally:self.equipment.opacify(1)

    def draw(self,stage,camera_x,width,height):
        pico2d.draw_rectangle(0,0,width,height,10,18,29,filled=True)
        for i,key in enumerate(('entry','machine','upper','containment')):
            x=i*960-camera_x
            if x+960>=0 and x<=width:self.image.clip_draw(*self.data['frames'][key],x+480,336,960,480)
        self.floor(camera_x,width)
        if not hasattr(stage,'tower_lift_position'):
            from guardian_view import draw_arena
            from boss_devices_view import draw_devices
            draw_arena(stage,camera_x);draw_devices(stage,camera_x)
        self.network(stage,camera_x)
        for solid in stage.base_solids[1:]:
            if solid.right<camera_x or solid.left>camera_x+width:continue
            if solid in stage.cover_solids:
                self.sprite('transformer',(solid.left+solid.right)/2-camera_x,solid.bottom,solid.top-solid.bottom,solid.right-solid.left,crop=.68)
                segment((solid.left-camera_x,solid.top),(solid.right-camera_x,solid.top),(193,171,107),2)
            else:self.gallery(solid,camera_x)
        self.draw_lift(stage,camera_x)
        self.gate(stage,camera_x)
        for i,(wx,y) in enumerate(stage.breaker_positions):
            x=wx-camera_x
            if -90<x<width+90:
                self.sprite('breaker',x,y,112,78)
                color=(146,228,177) if stage.breakers[i] else (239,197,110) if stage.guard_complete('lower' if i==0 else 'upper') else (190,102,99)
                pico2d.draw_line(x-13,y+60,x-5,y+60,*color)
                pico2d.draw_line(x+3,y+60,x+11,y+60,*color)
                with blended():glow(x,y+60,12,color,alpha=65)
        x,y=stage.charger_position
        if -75<x-camera_x<width+75:
            sx=x-camera_x
            # 승강기 프레임·호출 패널과 떨어진 아래층 정비 벽면이다.
            pico2d.draw_rectangle(sx-44,y,sx+44,y+103,24,41,53,filled=True)
            segment((sx-44,y+104),(sx+44,y+104),(111,133,139),3)
            self.sprite('charger',sx,y,88,66,opacity=1 if stage.breakers[0] else .55)
            color=(139,224,228) if stage.breakers[0] else (231,184,99)
            for dx in (-33,33):
                segment((sx+dx,y+88),(sx+dx,y+94),color,3)
            with blended():glow(sx,y+72,20,color,alpha=55)
        if not hasattr(stage,'tower_lift_position'):
            x,y=stage.emergency_position;x-=camera_x
            if -65<x<width+65:
                self.sprite('charger',x,y,68,44,opacity=.55 if stage.emergency_used else 1)
                color=(86,104,113) if stage.emergency_used else (138,214,226)
                pico2d.draw_line(x-11,y+47,x+7,y+47,*color)
        for box in stage.supply_boxes:
            if -60<box.x-camera_x<width+60:box.draw(camera_x)
        if not stage.battery_pack_collected:
            x,y=stage.battery_pack_position
            if -30<x-camera_x<width+30:draw_battery_pack(x-camera_x,y)
        if not hasattr(stage,'tower_lift_position'):
            x,y=stage.core_position;x-=camera_x
            if -150<x<width+150:
                self.sprite('containment',x,y,176,180)
            x,y=stage.seal_position;x-=camera_x
            if -70<x<width+70:
                self.sprite('charger',x,y,84,58)
                # 봉쇄 단말기의 화면은 충전기의 청색 배터리 그림과 구분한다.
                pico2d.draw_rectangle(x-13,y+48,x+10,y+63,19,30,39,filled=True)
                color=(145,227,175) if stage.core_state=='WEAKENED' or stage.sealed else (122,83,142)
                for dy in (51,56,61):pico2d.draw_line(x-10,y+dy,x+7,y+dy,*color)
        if hasattr(stage,'tower_lift_position'):
            x,y=stage.tower_lift_position;x-=camera_x
            for dx in (-53,53):segment((x+dx,y-8),(x+dx,540),(113,128,135),6)
            self.sprite('lift',x,y-16,144,112)
            segment((x-52,y),(x+52,y),(222,192,122),4)
            color=(145,227,175) if stage.both_breakers else (162,109,98)
            for dx in (-41,41):
                with blended():glow(x+dx,y+116,9,color,alpha=90)

    @staticmethod
    def floor(camera_x,width):
        pico2d.draw_rectangle(0,0,width,96,20,31,43,filled=True)
        for wx in range(int(camera_x//64)*64,int(camera_x+width)+64,64):
            x=wx-camera_x
            pico2d.draw_rectangle(x+1,75,x+63,95,47,62,72,filled=True)
            for dx in range(5,61,8):pico2d.draw_line(x+dx,80,x+dx+4,91,72,88,94)
            for yy in (20,48):segment((x,yy),(x+64,yy),(40,55,67),1)
        segment((0,96),(width,96),(157,157,126),2)

    @staticmethod
    def gallery(solid,camera_x):
        a,b,y=solid.left-camera_x,solid.right-camera_x,solid.top
        pico2d.draw_rectangle(a,solid.bottom,b,y,36,55,69,filled=True)
        segment((a,y-3),(b,y-3),(178,164,106),3)
        for x in range(int(a+6),int(b),40):
            segment((x,y-6),(min(b,x+12),solid.bottom+2),(105,108,83),3)
            segment((x,solid.bottom),(x+19,solid.bottom-25),(56,79,92),3)
        segment((a,y+28),(b,y+28),(83,113,126),2)
        for x in range(int(a+5),int(b),80):segment((x,y),(x,y+28),(72,98,111),2)

    @staticmethod
    def network(stage,camera_x):
        for i,(start,end,y) in enumerate(((352,1568,408),(1968,2816,414),(2912,3760,408))):
            live=stage.breakers[i] if i<2 else stage.sealed
            color=(139,224,167) if live else (109,104,81)
            segment((start-camera_x,y),(end-camera_x,y),(26,36,45),9)
            segment((start-camera_x,y+3),(end-camera_x,y+3),(134,111,74),2)
            for wx in range(start,end,80):
                x=wx-camera_x
                for dy in (-5,0,5):pico2d.draw_circle(x,y+dy,3,130,143,140,filled=True)
                pico2d.draw_line(x-5,y-11,x+5,y-11,*color)
            if live:
                x=start+(stage.visual_time*200)%(end-start)-camera_x
                with blended():glow(x,y,16,color,alpha=90,squash=.3)

    def draw_lift(self,stage,camera_x):
        lift=stage.lift;x=lift.x-camera_x;y=lift.y
        for dx in (-67,63):
            segment((x+dx,80),(x+dx,450),(56,78,95),5)
            segment((x+dx+1,80),(x+dx+1,450),(119,144,153),1)
        for dx in (-24,24):segment((x+dx,y+116),(x+dx,450),(118,132,139),2)
        self.sprite('lift',x,y-16,140,144)
        segment((x-64,y),(x+64,y),(218,188,107),2)
        for wx,wy in stage.call_positions:
            sx=wx-camera_x
            pico2d.draw_rectangle(sx-8,wy,sx+8,wy+40,35,55,72,filled=True)
            color=(232,197,112) if stage.breakers[0] else (128,89,85)
            pico2d.draw_circle(sx,wy+28,4,*color,filled=True)

    @staticmethod
    def gate(stage,camera_x):
        door=stage.core_gate;x=door.x-camera_x;y=door.feet_y;top=y+door.height
        if not -60<x<1020:return
        color = (143, 231, 176) if door.is_open else (249, 191, 92) if stage.both_breakers else (241, 124, 82)
        if not door.is_open:
            # 바닥까지 채운 철판이 상단 권취함으로 들어간다. 레일은 제자리에 남긴다.
            bottom = y + door.progress * door.height
            with blended((x-24,y,x+24,top-12)):
                pico2d.draw_rectangle(x-24,bottom,x+24,bottom+door.height,49,67,74,filled=True)
                for dy in range(22,door.height,22):
                    segment((x-23,bottom+dy),(x+23,bottom+dy),(24,37,46),4)
                    pico2d.draw_line(x-22,bottom+dy+4,x+22,bottom+dy+4,116,133,131)
                pico2d.draw_rectangle(x-24,bottom,x+24,bottom+15,33,40,42,filled=True)
                for dx in range(-26,24,11):
                    segment((x+dx,bottom+2),(x+dx+9,bottom+13),(240,187,83),5)
                mark = bottom + stage.upper_gallery.top - y + 35
                pico2d.draw_rectangle(x-24,mark-8,x+24,mark+8,37,45,45,filled=True)
                for dx in range(-22,21,12):
                    segment((x+dx,mark-6),(x+dx+8,mark+6),(240,187,83),5)
        for dx in (-30,30):
            segment((x+dx,y),(x+dx,top),(36,50,60),12)
            segment((x+dx-3,y),(x+dx-3,top),(128,147,146),2)
            for yy in range(y+22,top,54):
                pico2d.draw_circle(x+dx,yy,2,191,182,143,filled=True)
        pico2d.draw_rectangle(x-41,top-27,x+41,top,45,60,66,filled=True)
        pico2d.draw_rectangle(x-41,top-27,x+41,top,137,149,140)
        for dx in (-28,28):
            segment((x+dx-6,top-13),(x+dx+6,top-13),color,4)
        sill = stage.upper_gallery.top
        for dx in (-30,30):
            segment((x+dx,sill+4),(x+dx,sill+27),color,3)
            with blended():glow(x+dx,sill+16,15,color,alpha=56,squash=1.3)
        segment((x-25,y+1),(x+25,y+1),color,3)
