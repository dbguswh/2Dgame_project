"""배터리를 사용하는 단발 축전총. 이동 구간을 검사해 벽/적 관통을 막는다."""
from dataclasses import dataclass

COST=8
DAMAGE=30
RANGE=320.0
SPEED=640.0
COOLDOWN=.45
FRAME_ENDS=(.04,.07,.10,.15,.20,.26)


def segment_entry(x0,y0,x1,y1,box):
    """닫힌 AABB에 처음 닿는 구간 비율. 시작점이 내부면0이다."""
    near,far=0.,1.
    for start,delta,lo,hi in ((x0,x1-x0,box[0],box[2]),(y0,y1-y0,box[1],box[3])):
        if abs(delta)<1e-9:
            if not lo<=start<=hi:return None
        else:
            a,b=(lo-start)/delta,(hi-start)/delta
            if a>b:a,b=b,a
            near,far=max(near,a),min(far,b)
            if near>far:return None
    return near


@dataclass
class Bolt:
    x:float
    y:float
    direction:int
    remaining:float=RANGE
    active:bool=True
    impact:float=0.
    travelled:float=0.

    def update(self,dt,solids,targets):
        dt=max(0,dt)
        if not self.active:
            self.impact=max(0,self.impact-dt);return None
        distance=min(self.remaining,SPEED*dt)
        end=self.x+self.direction*distance
        # 벽을 먼저 넣어 같은 거리의 적보다 지형이 우선한다.
        candidates=[]
        for s in solids:
            t=segment_entry(self.x,self.y,end,self.y,(s.left,s.bottom,s.right,s.top))
            if t is not None:candidates.append((t,0,None))
        for identity,box in targets:
            t=segment_entry(self.x,self.y,end,self.y,box)
            if t is not None:candidates.append((t,1,identity))
        if candidates:
            t,_,identity=min(candidates,key=lambda item:(item[0],item[1]))
            self.x+=self.direction*distance*t;self.travelled+=distance*t
            self.active=False;self.impact=.16
            return identity
        self.x=end;self.remaining-=distance;self.travelled+=distance
        if self.remaining<=1e-6:self.active=False;self.impact=.06
        return None


def fire(player):
    if (not player.carbine_unlocked or player.carbine_cooldown>0 or player.is_attacking
            or player.bomb_aim is not None or player.halo_aim is not None):return False
    if player.battery<COST:
        player.notice,player.notice_time='배터리 부족 · 축전총 사격에는 8이 필요합니다',1.1
        return False
    player.battery-=COST;player.carbine_cooldown=COOLDOWN
    # 총구 안쪽부터 실제 구간을 검사한다. 벽 안/뒤에 탄을 생성하지 않는다.
    bolt=Bolt(player.x+player.face_dir*10,player.feet_y+72,player.face_dir)
    player.carbine_bolts.append(bolt)
    player.attack_kind='carbine';player.attack_stage=1;player.attack_elapsed=0.
    player.combo_queued=False;player.combo_window=0.;player.attack_hits.clear()
    player.attack_id+=1
    return True


def update_bolts(dt,player,enemies,solids):
    for bolt in player.carbine_bolts:
        identity=bolt.update(dt,solids,[(e.identity,e.get_bb()) for e in enemies if e.alive])
        if identity is not None:
            enemy=next(e for e in enemies if e.identity==identity)
            enemy.receive_weapon(bolt.direction,(bolt.x,bolt.y),'carbine',
                                 damage_multiplier=player.item_effects.damage_multiplier)
    player.carbine_bolts[:]=[b for b in player.carbine_bolts if b.active or b.impact>0]
