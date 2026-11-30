"""도시 전경에서 송전·침입자 소멸을 보여 준 뒤 여는 전용 클리어 화면."""
import json
from math import sin,cos,pi
from pathlib import Path
import pico2d
from effects import blended,glow,segment
from ui_text import UIFont
from title_view import title_font_path
from controls_view import fonts
from restoration_ending import CORE_POWER_LINK_AT, clamp

ROOT=Path(__file__).resolve().parent/'assets/images'
_city=_shadows=_shadow_data=_clear_font=None
GOLD=(251,216,142)
CYAN=(150,235,232)


def clear_resources():
    global _city,_shadows,_shadow_data,_clear_font
    if _clear_font is not None:_clear_font.close()
    _city=_shadows=_shadow_data=_clear_font=None


def load():
    global _city,_shadows,_shadow_data,_clear_font
    if _city is None:
        _city=pico2d.load_image(str(ROOT/'environments/city_restoration.png'))
        _shadow_data=json.loads((ROOT/'characters/shade_reactions.json').read_text(encoding='utf8'))
        _shadows=pico2d.load_image(str(ROOT/'characters'/ _shadow_data['image']))
        _clear_font=UIFont(62,title_font_path())


def city(clock):
    _city.clip_draw(0,512,1536,512,480,290,960,320)
    # 송전탑에서 양쪽으로 부드럽게 퍼진다. 원본 이미지는 그대로 사용한다.
    for x in range(0,960,24):
        amount=clock.light_at(x+12)
        if amount<=0:continue
        _city.opacify(amount)
        try:
            with blended((x,130,x+24,450)):
                _city.clip_draw(0,0,1536,512,480,290,960,320)
        finally:_city.opacify(1)
    with blended():
        # 타워 빛과 송전 경계는 도시 복구 표현이며 전투 광원이 아니다.
        if clock.power>0:
            glow(680,392,38,GOLD,alpha=165*clamp(clock.power*6))
            radius=clock.power*782
            for x in (680-radius,680+radius):
                if 0<x<960:
                    glow(x,285,90,CYAN,alpha=75,squash=1.8)
                    for yy in range(145,438,20):
                        pico2d.draw_line(x+sin(yy*.16)*5,yy,x+sin(yy*.16+.7)*5,yy+12,*CYAN,a=100)
    for index,(x,y) in enumerate(((155,167),(476,225),(836,228))):
        opacity=clock.shadow_opacity(x)
        if opacity<=0:continue
        f=_shadow_data['frames'][3 if opacity>.6 else 4 if opacity>.2 else 5]
        l,b,w,h=f['rect'];ax,ay=f['feet'];scale=67/_shadow_data['reference_height']
        _shadows.opacify(opacity*.95)
        try:_shadows.clip_draw(l,b,w,h,x+(w/2-ax)*scale,y+(h/2-ay)*scale,w*scale,h*scale)
        finally:_shadows.opacify(1)
        if opacity<1:
            with blended():
                glow(x,y+35,49,CYAN,alpha=115*sin((1-opacity)*pi))
                for i in range(15):
                    t=1-opacity;angle=i*2.4+index
                    px=x+cos(angle)*(8+t*36);py=y+12+i*3+t*48
                    segment((px,py),(px+sin(angle)*4,py+4+8*t),CYAN,1.5)


def draw_ending(game,font,heading):
    load();clock=game.ending
    pico2d.draw_rectangle(0,0,959,539,6,14,23,filled=True)
    city(clock)
    small,_=fonts()
    with blended():
        for y in range(130,186,4):
            pico2d.draw_rectangle(0,y,959,y+3,6,14,23,a=int(175*(1-(y-130)/56)),filled=True)
        pico2d.draw_line(40,450,920,450,89,110,117,a=180)
    if clock.clear_opacity>0:
        # 제목은 상단의 전용 여백에 크게 표시해 도시를 가리지 않는다.
        amount=clock.clear_opacity
        color=tuple(round(c*amount) for c in GOLD)
        _clear_font.draw(42,495,'CLEAR',color)
        heading.draw(304,504,'도시 전력 복구 완료',color)
        font.draw(306,474,'침입자 소멸 · 추가 출현 종료',tuple(round(c*amount) for c in CYAN))
    else:
        heading.draw(40,503,'도시 전력망 재가동',GOLD)
        text='그림자 핵 봉쇄 완료' if clock.elapsed<1 else '조명탑에서 도시 전체로 전력 공급 중' if clock.power<1 else '남은 침입자 소멸 · 전력망 정상'
        font.draw(42,470,text,CYAN)
    if clock.ready:
        from upgrades import CORE_UPGRADES
        equipment=' · '.join(u.name for u in CORE_UPGRADES if u.key in game.player.core_upgrades) or '기본 장비'
        minutes,seconds=divmod(int(game.play_time),60)
        font.draw(42,104,f'전력망 정상   /   진행 시간 {minutes:02}:{seconds:02}   /   {equipment}',(188,205,211))
        for i,(x,label) in enumerate(((42,'변전소 다시하기'),(370,'타이틀로'),(674,'나가기'))):
            chosen=game.selection==i
            if chosen:
                pico2d.draw_rectangle(x-8,40,x+240,78,26,43,52,filled=True)
                pico2d.draw_line(x-8,39,x+240,39,*GOLD)
            font.draw(x,60,label,GOLD if chosen else (162,185,197))
        small.draw(42,17,'↑ ↓ 선택    E 확인    Esc 타이틀',(169,189,199))
    else:
        progress=clock.power
        pico2d.draw_rectangle(42,92,918,95,38,54,64,filled=True)
        if progress>0:pico2d.draw_rectangle(42,92,42+876*progress,95,*GOLD,filled=True)
        font.draw(42,60,'연출 일시정지' if clock.paused else '도시 복구 중',GOLD)
        if clock.elapsed>=1:small.draw(548,59,'Space 건너뛰기    Esc 정지·재개',(173,196,208))


def draw_seal(stage,camera_x,font):
    """결과 전환 직전2초는 실제 핵실에서 봉쇄와 송전 시작을 보여준다."""
    t=clamp(stage.seal_elapsed/2);x=stage.core_position[0]-camera_x
    with blended():
        radius=25+t*650
        glow(x,184,85,CYAN,alpha=150*(1-t))
        pico2d.draw_circle(round(x),184,round(radius),*CYAN,a=int(200*(1-t)))
        pico2d.draw_rectangle(0,0,959,539,220,245,239,a=int(42*sin(t*pi)),filled=True)
        pico2d.draw_rectangle(0,444,959,539,6,14,23,a=235,filled=True)
        pico2d.draw_rectangle(0,0,959,95,6,14,23,a=240,filled=True)
    text='랜턴 연결 · 빛 주입' if stage.seal_elapsed<CORE_POWER_LINK_AT else '그림자 핵 붕괴 · 주 전력망 연결'
    font.draw(42,499,text,GOLD)
    font.draw(42,465,'도시 전체로 전력을 공급합니다',CYAN)
