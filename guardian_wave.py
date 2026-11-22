"""핵 수호자의 낮은 지면 파동. 점프로 피하고 벽·빛·적중에 소멸한다."""
from combat import overlaps


class GroundWave:
    def __init__(self,x,y,direction,speed=230):
        self.x,self.y,self.direction,self.speed=x,y,direction,speed
        self.age=0;self.active=True;self.fade=0;self.hit=False

    def get_bb(self):return self.x-18,self.y,self.x+18,self.y+26

    def update(self,dt,solids,player,light=None,fixed_light=None):
        if not self.active:return
        # 작은 구간으로 전진시켜 낮은 프레임에서도 플레이어와 벽을 통과하지 않는다.
        remaining=max(0,dt)
        while remaining>1e-8 and self.active:
            step=min(remaining,1/120);remaining-=step
            self.x+=self.direction*self.speed*step;self.age+=step
            box=self.get_bb()
            blocked=any(not s.one_way and overlaps(box,(s.left,s.bottom,s.right,s.top)) for s in solids)
            lit=light is not None and light.active and light.illuminates(box)
            lit=lit or fixed_light is not None and fixed_light(box)
            if blocked or lit or self.age>=3 or not 3168<self.x<3830:
                self.active=False
            elif overlaps(box,player.get_bb()):
                self.hit=True;self.active=False

    def consume_hit(self):
        result=self.hit;self.hit=False;return result

    def draw(self,camera_x=0):
        if not self.active:return
        import pico2d
        from effects import blended,glow
        x,y=self.x-camera_x,self.y
        with blended():
            glow(x,y+12,29,(183,100,237),alpha=105,squash=.65)
            for i in range(4):
                px=x-self.direction*i*7
                pico2d.draw_line(px-self.direction*8,y+2,px,y+24-i*3,219,144,250,a=235-i*38)

