"""탑 진입·준비 공간·최종 수호자·핵 봉쇄를 위한 독립 구역."""

from substation import PowerFacilityStage
from stage import EnemyPlacement
from physics import Solid
from lighting import LightRegion
from supplies import SupplyBox
from inventory import MEDKIT
from respawn import RespawnDirector


class TowerStage(PowerFacilityStage):
    name = '중앙 조명탑 — 핵실'
    stage_id = 'tower'

    def __init__(self):
        super().__init__()
        self.start = (3008,96)
        self.charger_position = (3032,96)
        self.support_position = (3376,96)
        self.support_enabled = False
        self.support_used = False
        self.breakers = [True,True]
        self.defeated_guards.update(self.guard_groups['lower']+self.guard_groups['upper'])
        self.enemy_placements = (EnemyPlacement('tower-guardian',3504,96,(3200,3808),False,'guardian'),)
        self.guard_groups = {'lower':(), 'upper':(), 'core':('tower-guardian',)}
        self.light_retreat_bounds = {'tower-guardian':(3168,3808)}
        self.respawns = RespawnDirector(self.enemy_placements)
        self.base_solids = [Solid(2880,0,3840,96),Solid(0,0,2880,540)]
        self.cover_solids = ()
        self.supply_boxes = (SupplyBox('tower-preparation-medkit',3096,96,item=MEDKIT),)
        self.battery_pack_collected = True
        self.light_regions = [LightRegion(2880,96,3840,540)]
        self.update(0)

    @property
    def permanent_light_regions(self):return ()

    @property
    def local_light_regions(self):return (LightRegion(2880,96,3168,540),)

    def is_respawn_sealed(self, point):
        return self.guard_complete('core') or self.sealed

    def camera_position(self, player, normal):return 2880

    def before_update(self, player):
        self.support_enabled = player.tower_support_link
        was_started = self.boss_started
        super().before_update(player)
        if self.boss_started and not was_started:player.checkpoint_position=(3032,96)

    def _target(self, player):
        if (self.controls_locked or not player.motion.on_ground or player.is_attacking or player.light_cast>0):return None
        targets=[('emergency',self.emergency_position,None),('seal',self.seal_position,None)]
        if not self.boss_started or self.guard_complete('core'):
            targets.append(('charger',self.charger_position,None))
        targets += [('supply',(b.x,b.feet_y),b) for b in self.supply_boxes if not b.opened]
        candidates=[t for t in targets if abs(player.x-t[1][0])<=36 and abs(player.feet_y-t[1][1])<=8]
        return min(candidates,key=lambda t:abs(player.x-t[1][0]),default=None)

    def near_support(self, player):
        x,y=self.support_position
        return (not self.controls_locked and player.motion.on_ground and not player.is_attacking
                and player.light_cast<=0 and abs(player.x-x)<=32 and abs(player.feet_y-y)<=8)

    def interact(self, player):
        if self.near_support(player):
            if not player.tower_support_link:player.notice='병원의 오래된 제어실과 연결되지 않았습니다'
            elif self.support_used:player.notice='보조전원 사용 완료'
            elif player.battery>=player.max_battery:player.notice='배터리가 가득 차 있습니다'
            else:
                amount=min(40,player.max_battery-player.battery)
                player.battery+=amount;self.support_used=True
                player.begin_context('console',.45,direction=1)
                player.notice=f'병원 보조전원 · 배터리 +{amount}'
            player.notice_time=2
            return True
        return super().interact(player)

    def interaction_prompt(self, player):
        if self.near_support(player):
            text=('병원 제어실 연결 필요' if not player.tower_support_link else
                  '보조전원 사용 완료' if self.support_used else 'E: 병원 보조전원 · 배터리 +40')
            return (*self.support_position,text)
        target=self._target(player)
        if target is not None and target[0]=='emergency' and self.emergency_used:
            return (*self.emergency_position,'사용 완료 · 왼쪽 준비실 충전소 이용')
        return super().interaction_prompt(player)

    def emergency_charge(self,player):
        if self.emergency_used:
            player.notice='비상전원 사용 완료 · 왼쪽 준비실에서 충전하세요'
        else:super().emergency_charge(player)

    @property
    def objective(self):
        if not self.boss_started and not self.guard_complete('core'):
            return '중앙 조명탑 · 충전·보급 후 오른쪽 핵실로 진입하세요'
        if self.guard_complete('core') and not self.core_cut and self.player_battery<10 and self.emergency_used:
            return '봉인 절단 배터리 부족 · 왼쪽 준비실 충전소에서 보충하세요'
        return super().objective

    def navigation_target(self, player):
        if self.guard_complete('core'):
            if not self.core_cut and player.battery<10:
                return (*self.charger_position,'준비실 충전소 · E') if self.emergency_used else (*self.emergency_position,'봉인 절단용 비상전원 · E')
            return (*self.core_position,'봉인 고리 · 광륜') if not self.core_cut else (*self.seal_position,'빛 주입 단말기 · E')
        return (3504,96,'핵 수호자') if self.boss_started else (3232,96,'최종 핵실 진입')

    @property
    def hud_status(self):return '최종 핵실'

    def capture_state(self):return (super().capture_state(),self.support_used)

    def restore_state(self,state):
        if state:
            base,self.support_used=state
            super().restore_state(base)

    def update(self,dt):
        super().update(dt)
        # 준비실/보스실만 실제 바닥으로 사용한다. 기존 승강대의 충돌은 추가하지 않는다.
        self.solids=list(self.base_solids)
        if not self.arena_gate.is_open:self.solids.append(self.arena_gate.solid)

    def draw(self,camera_x,width,height):
        if self.scene is None:
            from tower_view import TowerScene
            self.scene=TowerScene()
        self.scene.draw(self,camera_x,width,height)

    def draw_labels(self,font,camera_x):
        pass

    def draw_objective_signals(self,player,camera_x):
        from guardian_view import draw_arena_signals
        from core_ritual_view import draw_core_ritual
        draw_arena_signals(self,camera_x)
        draw_core_ritual(self,player,camera_x)
