"""탑 진입·준비 공간·최종 수호자·핵 봉쇄를 위한 독립 구역."""

from substation import PowerFacilityStage
from core_guardian import CoreGuardian
from stage import EnemyPlacement
from physics import Solid
from lighting import LightRegion
from supplies import SupplyBox
from inventory import MEDKIT
from respawn import RespawnDirector

DEFENSE_X = 3419
DEFENSE_FLOOR = 96
DEFENSE_BLOCK_HEIGHT = 64
DEFENSE_SOLID = Solid(DEFENSE_X-9,DEFENSE_FLOOR,DEFENSE_X+9,DEFENSE_FLOOR+DEFENSE_BLOCK_HEIGHT)
DEFENSE_RISE = .38
DEFENSE_HOLD = 8.0
DEFENSE_FALL = .32
DEFENSE_TOTAL = DEFENSE_RISE + DEFENSE_HOLD + DEFENSE_FALL


class TowerStage(PowerFacilityStage):
    name = '중앙 조명탑 — 핵실'
    stage_id = 'tower'

    def __init__(self):
        self.support_elapsed = None
        self.support_announced = False
        self.guardian_finishing = False
        super().__init__()
        self.width = 4208
        self.backflow_bounds = (3168,self.width)
        self.start = (3008,96)
        self.charger_position = (3032,96)
        self.support_position = (3376,96)
        self.support_enabled = False
        self.support_used = False
        self.breakers = [True,True]
        self.defeated_guards.update(self.guard_groups['lower']+self.guard_groups['upper'])
        self.enemy_placements = (EnemyPlacement('tower-guardian',3504,96,(3200,self.width-32),
                                                kind='guardian',max_health=CoreGuardian.TOWER_HEALTH),)
        self.guard_groups = {'lower':(), 'upper':(), 'core':('tower-guardian',)}
        self.light_retreat_bounds = {'tower-guardian':(3168,self.width-32)}
        self.respawns = RespawnDirector(self.enemy_placements)
        self.base_solids = [Solid(2880,0,self.width,96),Solid(0,0,2880,540)]
        self.cover_solids = ()
        self.supply_boxes = (SupplyBox('tower-preparation-medkit',3096,96,item=MEDKIT),)
        self.battery_pack_collected = True
        self.light_regions = [LightRegion(2880,96,self.width,540)]
        self.update(0)

    @property
    def permanent_light_regions(self):return ()

    @property
    def local_light_regions(self):return (LightRegion(2880,96,3168,540),)

    @property
    def visual_reveals(self):
        boss = self.boss_actor
        finisher_light = ((boss.x,boss.feet_y+65,164,139,.92),) if self.guardian_finishing and boss is not None else ()
        return (*super().visual_reveals,
                *finisher_light,
                (self.support_position[0], DEFENSE_FLOOR+39, 62, 70, .53),
                (self.emergency_position[0], DEFENSE_FLOOR+23, 57, 43, .57),
                (self.seal_position[0], DEFENSE_FLOOR+56, 67, 95, .59))

    def is_respawn_sealed(self, point):
        return self.guard_complete('core') or self.sealed

    def camera_position(self, player, normal):return max(2880,normal)

    @property
    def backflow(self):
        return self.boss_actor.backflow if self.boss_actor is not None else None

    @property
    def controls_locked(self):
        return self.guardian_finishing or super().controls_locked

    @property
    def core_state(self):
        return 'PROTECTED' if self.guardian_finishing else super().core_state

    def before_update(self, player):
        self.support_enabled = player.tower_support_link
        was_started = self.boss_started
        super().before_update(player)
        if self.boss_started and not was_started:player.checkpoint_position=(3032,96)
        if self.support_enabled and self.boss_active and not self.support_announced:
            self.support_announced = True
            player.notice = '병원에서 연결한 방호벽 준비 완료 · 단말기에서 E'
            player.notice_time = 3.0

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

    @property
    def defense_height(self):
        if self.support_elapsed is None:return 0.0
        return DEFENSE_BLOCK_HEIGHT * max(0, min(1, self.support_elapsed / DEFENSE_RISE,
                                                (DEFENSE_TOTAL - self.support_elapsed) / DEFENSE_FALL))

    @property
    def defense_remaining(self):
        if self.support_elapsed is None or self.support_elapsed < DEFENSE_RISE or not self.boss_active:
            return 0.0
        return max(0, DEFENSE_RISE + DEFENSE_HOLD - self.support_elapsed)

    @property
    def enemy_projectile_solids(self):
        if self.defense_remaining > 0:
            return (*self.solids, DEFENSE_SOLID)
        return self.solids

    def interact(self, player):
        if self.near_support(player):
            if not player.tower_support_link:player.notice='병원의 오래된 제어실과 연결되지 않았습니다'
            elif self.support_used:player.notice='이번 전투의 방호벽을 이미 사용했습니다'
            elif not self.boss_active:player.notice='방호벽은 수호자와 교전 중에 펼칠 수 있습니다'
            else:
                self.support_used=True
                self.support_elapsed=0.0
                player.begin_context('console',.45,direction=1)
                player.notice='병원 방호 회로 작동 · 벽 뒤에서 지면 파동을 피하세요'
            player.notice_time=2
            return True
        return super().interact(player)

    def interaction_prompt(self, player):
        if self.near_support(player):
            text=('병원 제어실 연결 필요' if not player.tower_support_link else
                  '방호벽 사용 완료' if self.support_used else
                  'E: 병원 회로 · 방호벽 전개' if self.boss_active else '병원 회로 연결 · 교전 대기')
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
        if self.backflow is not None:
            return '전력 역류 · 흰 조명이 켜진 구역으로 이동하세요'
        if not self.boss_started and not self.guard_complete('core'):
            return '중앙 조명탑 · 충전·보급 후 오른쪽 핵실로 진입하세요'
        if self.guard_complete('core') and not self.core_cut and self.player_battery<10 and self.emergency_used:
            return '봉인 절단 배터리 부족 · 왼쪽 준비실 충전소에서 보충하세요'
        return super().objective

    def navigation_target(self, player):
        if self.backflow is not None:
            return None
        if self.guard_complete('core'):
            if not self.core_cut and player.battery<10:
                return (*self.charger_position,'준비실 충전소 · E') if self.emergency_used else (*self.emergency_position,'봉인 절단용 비상전원 · E')
            return (*self.core_position,'봉인 고리 · 광륜') if not self.core_cut else (*self.seal_position,'빛 주입 단말기 · E')
        return (3504,96,'핵 수호자') if self.boss_started else (3232,96,'최종 핵실 진입')

    @property
    def hud_status(self):return '최종 핵실'

    def capture_state(self):return (super().capture_state(),self.support_used)

    def restore_state(self,state):
        self.guardian_finishing=False
        if state:
            base,self.support_used=state
            self.support_elapsed=None
            self.support_announced=False
            super().restore_state(base)

    def restore_after_death(self):
        self.guardian_finishing=False
        self.support_used=False
        self.support_elapsed=None
        self.support_announced=False
        super().restore_after_death()

    def update(self,dt):
        super().update(dt)
        if self.support_elapsed is not None:
            self.support_elapsed += max(0,dt)
            if self.support_elapsed >= DEFENSE_TOTAL or not self.boss_active:
                self.support_elapsed=None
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
        from power_backflow_view import draw_backflow
        from core_ritual_view import draw_core_ritual
        from defense_view import draw_barrier
        from tower_terminals_view import draw_signs
        draw_backflow(self.backflow,player,camera_x)
        draw_arena_signals(self,camera_x)
        draw_core_ritual(self,player,camera_x)
        draw_barrier(self,camera_x)
        draw_signs(self,player,camera_x)
