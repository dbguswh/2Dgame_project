"""한 전투 시도에 한 번씩 사용하는 과부하 코어와 위치 고정 낙하 코일."""
from combat import overlaps

OVERLOAD='arena-overload'
COIL='arena-coil-latch'


class BossDevices:
    overload_position=(3296,168)
    overload_bounds=(3278,140,3314,196)
    latch_position=(3472,300)
    latch_bounds=(3456,284,3488,316)
    impact_bounds=(3436,96,3508,180)

    def __init__(self):self.reset()

    def reset(self):
        self.overload_used=False;self.overload_flash=0
        self.coil_state='READY';self.coil_elapsed=0;self.impact_pending=False;self.impact_flash=0

    @property
    def coil_y(self):
        t=min(1,max(0,(self.coil_elapsed-.25)/.55))
        return 264-140*t*t

    def update(self,dt):
        dt=max(0,dt)
        self.overload_flash=max(0,self.overload_flash-dt)
        self.impact_flash=max(0,self.impact_flash-dt)
        if self.coil_state in ('WARNING','FALLING'):
            self.coil_elapsed+=dt
            if self.coil_elapsed>=.8-1e-8:
                self.coil_state='SPENT';self.impact_pending=True;self.impact_flash=.4
            elif self.coil_elapsed>=.25:self.coil_state='FALLING'

    def available(self,stage):
        boss=stage.boss_actor
        return stage.boss_active and boss is not None and boss.can_receive_device

    def targets(self,stage,kind):
        if not self.available(stage):return []
        result=[]
        if not self.overload_used:result.append((OVERLOAD,self.overload_bounds))
        if kind=='ring' and self.coil_state=='READY':result.append((COIL,self.latch_bounds))
        return result

    def activate(self,identity,stage,player):
        if not self.available(stage):return False
        if identity==OVERLOAD and not self.overload_used:
            if not stage.boss_actor.receive_environment(1.8,.7):return False
            self.overload_used=True;self.overload_flash=.6
            player.notice,player.notice_time='과부하 방전 · 갑각 노출',1.4
            return True
        if identity==COIL and self.coil_state=='READY':
            self.coil_state='WARNING';self.coil_elapsed=0
            player.notice,player.notice_time='코일 고정 장치 절단',1.1
            return True
        return False

    def resolve_impact(self,stage,player):
        if not self.impact_pending:return
        self.impact_pending=False
        boss=stage.boss_actor
        if boss is None or not boss.alive or not stage.boss_active:return
        if overlaps(self.impact_bounds,boss.get_bb()):
            if getattr(boss,'backflow',None) is not None:
                player.notice,player.notice_time='전력 역류 중 · 코일 충격 흡수',1.4
                return
            exposed=boss.receive_environment(2.4,.9)
            boss.take_damage(direction=1 if boss.x>=3472 else -1,heavy=True,
                             point=(3472,144),amount=70)
            player.notice='코일 명중 · 갑각 파괴' if exposed else '코일 명중 · 피해 70'
        else:player.notice='코일 낙하 · 빗나감'
        player.notice_time=1.4

    def snapshot(self):
        return (self.overload_used,self.overload_flash,self.coil_state,self.coil_elapsed,
                self.impact_pending,self.impact_flash)

    def restore(self,state):
        if state is None:self.reset()
        else:
            (self.overload_used,self.overload_flash,self.coil_state,self.coil_elapsed,
             self.impact_pending,self.impact_flash)=state
