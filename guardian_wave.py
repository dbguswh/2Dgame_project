"""핵 수호자의 낮은 지면 파동. 점프로 피하고 벽·빛·적중에 소멸한다."""
from combat import overlaps

WAVE_FADE = .18


class GroundWave:
    def __init__(self,x,y,direction,speed=230,*,right_edge=3830):
        self.x,self.y,self.direction,self.speed=x,y,direction,speed
        self.right_edge = right_edge
        self.max_age = max(3,(right_edge-3168)/speed+.2)
        self.age=0;self.active=True;self.fade=0;self.hit=False
        self.blocked_by=None

    def get_bb(self):return self.x-18,self.y,self.x+18,self.y+26

    def update(self,dt,solids,player,light=None,fixed_light=None):
        if not self.active:
            self.fade=max(0,self.fade-max(0,dt))
            return
        # 작은 구간으로 전진시켜 낮은 프레임에서도 플레이어와 벽을 통과하지 않는다.
        remaining=max(0,dt)
        while remaining>1e-8 and self.active:
            step=min(remaining,1/120);remaining-=step
            self.x+=self.direction*self.speed*step;self.age+=step
            box=self.get_bb()
            blocker=next((s for s in solids if not s.one_way and overlaps(box,(s.left,s.bottom,s.right,s.top))),None)
            lit=light is not None and light.active and light.illuminates(box)
            lit=lit or fixed_light is not None and fixed_light(box)
            if blocker is not None or lit or self.age>=self.max_age or not 3168<self.x<self.right_edge:
                self.blocked_by=blocker
                self.active=False;self.fade=WAVE_FADE
            elif overlaps(box,player.get_bb()):
                self.hit=True;self.active=False;self.fade=WAVE_FADE

    def consume_hit(self):
        result=self.hit;self.hit=False;return result

    def draw(self,camera_x=0):
        if not self.active and self.fade<=0:return
        import pico2d
        from math import sin,cos,pi
        from effects import blended,glow,polygon,segment
        x,y=self.x-camera_x,self.y
        color=(194,105,255);hot=(248,221,255)
        with blended():
            if self.active:
                glow(x,y+13,38,color,alpha=155,squash=.55)
                # 밝은 선두의 실체 폭/높이를 실제36×26px에 맞춘다.
                d=self.direction
                polygon(((x+d*18,y+12),(x+d*5,y+26),(x-d*17,y+20),
                         (x-d*12,y+4),(x+d*8,y)),color,alpha=205)
                segment((x+d*8,y+2),(x+d*18,y+12),hot,3)
                segment((x+d*18,y+12),(x+d*5,y+25),hot,3)
                for i in range(4):
                    px=x-d*(21+i*10)
                    pico2d.draw_line(px-d*8,y+4+i%2*4,px,y+4+i%2*4,*color,a=100-i*20)
                phase=self.age*12
                segment((x-11,y+12+sin(phase)*5),(x+9,y+12-sin(phase)*5),hot,1)
            else:
                strength=self.fade/WAVE_FADE;progress=1-strength
                glow(x,y+12,26,color,alpha=140*strength)
                for i in range(7):
                    a=i*2*pi/7;r=6+progress*15
                    segment((x+cos(a)*r,y+12+sin(a)*r*.65),
                            (x+cos(a)*(r+4),y+12+sin(a)*(r+4)*.65),hot,1)
