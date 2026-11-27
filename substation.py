"""하부·상부 차단기, 호출식 승강기와 독립 충전 전원의 중앙 변전소."""

from combat import overlaps
from stage import Stage, EnemyPlacement
from physics import Solid
from lighting import LightRegion
from supplies import SupplyBox
from inventory import MEDKIT, LIGHT_BOMB, SHIELD, ITEM_NAMES
from respawn import RespawnDirector
from elevator import Elevator
from power_doors import PowerDoor
from boss_devices import BossDevices,OVERLOAD


class PowerFacilityStage(Stage):
    name = '중앙 변전소'
    stage_id = 'substation'
    start_direction = 1

    def __init__(self):
        super().__init__()
        self.width = 3840
        self.start = (160,96)
        self.breakers = [False,False]
        self.breaker_positions = ((1568,96),(2816,288))
        self.charger_position = (1920,96)
        self.emergency_position=(3496,96)
        self.emergency_used=False
        self.call_positions = ((1664,96),(1936,288))
        self.checkpoints = ((1648,96),(1936,288))
        self.lift = Elevator(upper_y=288)
        self.core_gate = PowerDoor('substation-core',2912)
        self.arena_gate=PowerDoor('substation-arena',3168,progress=1)
        self.boss_started=False;self.boss_intro=0;self.boss_actor=None
        self.boss_devices=BossDevices()
        self.guard_groups={'lower':('substation-shade-0','substation-shade-2'),
                           'upper':('substation-shade-7',),'core':('substation-shade-8',)}
        self.defeated_guards=set()
        self.core_position=(3616,96)
        self.seal_position=(3736,96)
        self.core_cut=False
        self.core_cut_elapsed=0.
        self.core_flash=0.0
        self.sealed=False
        self.seal_elapsed=0.0
        self.player_feet=96
        self.player_battery=100
        self.visual_time = 0
        self.power_restore_elapsed = 0
        self.upper_gallery = Solid(1856,268,2880,288,True)
        self.descending_steps=(Solid(2880,224,2976,240,True),Solid(2976,176,3072,192,True),
                               Solid(3072,128,3168,144,True))
        self.cover_solids=(Solid(896,96,992,144),Solid(2464,288,2560,336))
        self.base_solids = [Solid(0,0,self.width,96),self.upper_gallery,
                            *self.cover_solids,*self.descending_steps,Solid(1184,128,1248,144,True)]
        self.light_regions = [LightRegion(0,96,1536,268),LightRegion(1536,96,1968,540),
                              LightRegion(1968,96,2880,268),LightRegion(1968,288,2880,540),
                              LightRegion(2880,96,3840,540)]
        self.supply_boxes = (SupplyBox('substation-medkit',944,144,item=MEDKIT),
                             SupplyBox('substation-bomb',1216,144,item=LIGHT_BOMB),
                             SupplyBox('substation-shield',2512,336,item=SHIELD))
        self.battery_pack_position=(2736,304)
        self.enemy_placements = tuple(EnemyPlacement(f'substation-shade-{i}',x,y,bounds,ranged,
            'guardian' if i==8 else 'brute' if i in (0,2,5,7) else 'wraith' if i==9 else 'shade')
            for i,(x,y,bounds,ranged) in enumerate((
                (560,96,(448,864),False),(736,96,(656,864),True),
                (1120,96,(1008,1488),False),(1392,96,(1280,1488),True),(1280,96,(1136,1376),False),
                (2176,288,(2064,2432),False),(2368,288,(2240,2432),True),(2672,288,(2592,2768),False),
                (3504,96,(3200,3808),False),(3072,96,(2976,3200),True))))
        self.light_retreat_bounds={e.identity:((1968,2880) if e.feet_y==288 else (3168,3808)
                                  if e.x>3200 else (384,1536)) for e in self.enemy_placements}
        self.respawns = RespawnDirector(self.enemy_placements)
        self.scene = None
        self.update(0)

    @property
    def controls_locked(self):
        return self.sealed or self.boss_started and not self.guard_complete('core') and self.boss_intro<1.1 or self.lift.moving and self.lift.rider is not None

    @property
    def boss_active(self):
        return self.boss_started and self.boss_intro>=1.1 and not self.guard_complete('core')

    def camera_position(self,player,normal):
        if not (self.boss_started or self.guard_complete('core')) or player.x<3152:return normal
        t=min(1,self.boss_intro/1.1)
        return normal+(2880-normal)*(t*t*(3-2*t)) if not self.guard_complete('core') else 2880

    @property
    def visual_reveals(self):
        boss=self.boss_actor
        if boss is None or not boss.alive or not self.boss_started:return ()
        devices=self.boss_devices
        return ((boss.x,boss.feet_y+76,164,137,.3+.25*min(1,self.boss_intro/1.1)),
                (3296,168,85,115,.88 if not devices.overload_used else .38),
                (3472,devices.coil_y+20 if devices.coil_state in ('WARNING','FALLING') else 280,90,110,.9))

    def is_permanently_defeated(self,identity):
        return identity in self.guard_groups['core'] and self.guard_complete('core')

    @property
    def both_breakers(self):
        return all(self.breakers)

    @property
    def local_light_regions(self):
        return (LightRegion(0,96,384,540),LightRegion(1536,96,1968,540),
                *self.permanent_light_regions)

    @property
    def permanent_light_regions(self):
        return tuple(region for active,region in zip(self.breakers,
                     (LightRegion(0,96,1536,540),LightRegion(1968,288,2880,540))) if active)

    def is_respawn_sealed(self,point):
        return self.is_permanently_defeated(point.identity) or self.sealed or self.breakers[0] and point.x<1536 or self.breakers[1] and point.feet_y>=288 and 1968<=point.x<=2880

    def guard_complete(self,group):
        return all(identity in self.defeated_guards for identity in self.guard_groups[group])

    def update_combat_seals(self,enemies):
        self.boss_actor=next((e for e in enemies if e.identity in self.guard_groups['core']),None)
        marked={identity for group in self.guard_groups.values() for identity in group}
        self.defeated_guards.update(e.identity for e in enemies if e.identity in marked and not e.alive and e.death_by_hit)

    def draw_combat_targets(self,enemies,camera_x):
        from combat_seals import draw_target_mark
        group='lower' if not self.breakers[0] else 'upper' if not self.breakers[1] else 'core'
        for enemy in enemies:
            if getattr(enemy,'kind',None)=='guardian':continue
            if enemy.alive and enemy.identity in self.guard_groups[group] and enemy.identity not in self.defeated_guards:
                draw_target_mark(enemy,camera_x)

    @property
    def core_state(self):
        if self.sealed:return 'SEALED'
        if not self.both_breakers or not self.guard_complete('core'):return 'PROTECTED'
        return 'WEAKENED' if self.core_cut else 'EXPOSED'

    @property
    def core_energy_required(self):
        return 0 if self.core_cut else 10

    def emergency_charge(self,player):
        if self.emergency_used:player.notice='비상전원 사용 완료 · 승강기 하부 충전소 이용'
        elif self.core_state!='EXPOSED':player.notice='핵 노출 후 봉인 절단용 비상전원을 사용할 수 있습니다'
        elif player.battery>=self.core_energy_required:player.notice='광륜 봉인 절단에 필요한 배터리는 이미 확보했습니다'
        else:
            amount=self.core_energy_required-player.battery
            player.battery=self.core_energy_required
            self.emergency_used=True
            player.notice=f'봉인 절단용 비상전원 +{amount} · 1회 사용 완료'
        self.player_battery=player.battery

    def flash_targets(self,player):
        if player.flash_effect is not None:
            devices=[target for target in self.boss_devices.targets(self,'flash') if overlaps(player.flash_effect.box,target[1])]
            if devices:return devices
        return []

    def receive_stage_flash(self,identity,player):
        if identity==OVERLOAD:
            self.boss_devices.activate(identity,self,player)
            return
    def ring_targets(self,player):
        targets=self.boss_devices.targets(self,'ring')
        if self.core_state=='EXPOSED':
            x,y=self.core_position
            targets.append(('core-seal-ring',(x-28,y+54,x+28,y+122)))
        return targets

    def receive_stage_ring(self,identity,player):
        if identity!='core-seal-ring':return self.boss_devices.activate(identity,self,player)
        if self.core_state!='EXPOSED':return False
        self.core_cut=True;self.core_cut_elapsed=0;self.core_flash=.6
        player.notice,player.notice_time='봉인 고리 절단 · 오른쪽 단말기로 이동하세요',2
        return True

    def resolve_attack_devices(self,player):self.boss_devices.resolve_impact(self,player)

    @property
    def fixed_light_regions(self):
        return (LightRegion(0,96,self.width,540),) if self.fixture_powered else self.local_light_regions

    def is_temporarily_lit(self, box):
        return any(overlaps(box,(r.left,r.bottom,r.right,r.top)) for r in self.fixed_light_regions)

    def before_update(self, player):
        self.player_feet=player.feet_y
        self.player_battery=player.battery
        if (self.both_breakers and not self.guard_complete('core') and not self.boss_started
                and player.x>=3232 and player.motion.on_ground and abs(player.feet_y-96)<=8):
            self.boss_started=True;self.boss_intro=0
            player.checkpoint_position=(3040,192)
            player.clear_input()
            player.notice,player.notice_time='핵 수호자 각성',1.1
        # 호출 중인 차에 뒤늦게 착지한 경우도 실제 바닥과 함께 운반한다.
        if self.lift.moving and self.lift.rider is None and self.lift.on_platform(player):
            self.lift.attach(player)

    def update(self, delta_time):
        dt = max(0,delta_time)
        self.visual_time += dt
        self.boss_devices.update(dt)
        self.core_flash=max(0,self.core_flash-dt)
        if self.core_cut:self.core_cut_elapsed=min(.8,self.core_cut_elapsed+dt)
        self.lift.update(dt)
        self.core_gate.update(dt,self.both_breakers)
        if self.boss_started:self.boss_intro=min(1.1,self.boss_intro+dt)
        self.arena_gate.update(dt,not self.boss_started or self.guard_complete('core'))
        if self.fixture_powered:
            self.power_restore_elapsed = min(1.2,self.power_restore_elapsed+dt)
        if self.sealed:
            self.seal_elapsed=min(2,self.seal_elapsed+dt)
            self.completed=self.seal_elapsed>=2
        self.solids = [*self.base_solids,self.lift.solid]
        if not self.core_gate.is_open:
            self.solids.append(self.core_gate.solid)
        if not self.arena_gate.is_open:self.solids.append(self.arena_gate.solid)
        for box in self.supply_boxes:
            box.update(dt)

    def collect_pickups(self, player):
        for box in self.supply_boxes:
            if box.pickup_ready and overlaps(player.get_bb(),box.pickup_bounds) and player.add_item(box.item):
                box.claimed = True
        x,y=self.battery_pack_position
        if not self.battery_pack_collected and player.battery<player.max_battery and overlaps(player.get_bb(),(x-10,y-12,x+10,y+12)):
            player.battery=min(player.max_battery,player.battery+50)
            self.battery_pack_collected=True
            player.notice,player.notice_time='핵실 대비 배터리 +50',1.6

    def _target(self, player):
        if (self.controls_locked or not player.motion.on_ground
                or player.is_attacking or player.light_cast > 0):
            return None
        if self.lift.on_platform(player):
            return 'ride',(self.lift.x,self.lift.y),None
        targets = [('charger',self.charger_position,None)]
        targets.append(('emergency',self.emergency_position,None))
        targets.append(('seal',self.seal_position,None))
        targets += [('breaker',pos,i) for i,pos in enumerate(self.breaker_positions) if not self.breakers[i]]
        targets += [('call',pos,i) for i,pos in enumerate(self.call_positions)]
        targets += [('supply',(b.x,b.feet_y),b) for b in self.supply_boxes if not b.opened]
        candidates = [t for t in targets if abs(player.x-t[1][0])<=48 and abs(player.feet_y-t[1][1])<=8]
        return min(candidates,key=lambda t:abs(player.x-t[1][0]),default=None)

    def interact(self, player):
        target = self._target(player)
        if target is None:
            return False
        kind,position,obj = target
        operated=False
        if kind == 'charger':
            if not self.breakers[0]:
                player.notice='1번 차단기를 복구하면 충전소를 사용할 수 있습니다'
            else:
                player.battery = player.max_battery
                player.notice = '배터리 충전소 · 최대 충전 완료'
                operated=True
        elif kind=='emergency':
            before=player.battery;self.emergency_charge(player);operated=player.battery>before
        elif kind == 'breaker':
            if obj == 1 and not self.breakers[0]:
                player.notice = '하부 1번 차단기를 먼저 작동하세요'
            elif not self.guard_complete('lower' if obj==0 else 'upper'):
                player.notice = '금색 표식 침입자를 처치해 차단기 잠금을 해제하세요'
            else:
                self.breakers[obj] = True
                player.checkpoint_position = self.checkpoints[obj]
                player.notice = '하부 배전 복구 · 승강기 가동' if obj == 0 else '상부 배전 복구 · 침입자 생성 종료'
                operated=True
        elif kind=='seal':
            if self.core_state!='WEAKENED':player.notice='수호자 처치 후 광륜으로 핵의 봉인 고리를 끊으세요'
            elif self.core_cut_elapsed<.8:player.notice='봉인 고리가 해체되고 있습니다'
            else:
                self.sealed=self.fixture_powered=True;self.seal_elapsed=self.power_restore_elapsed=0
                player.begin_context('seal',2,direction=-1)
                player.notice='랜턴 연결 · 그림자 핵에 빛 주입'
        elif kind in ('ride','call'):
            if not self.breakers[0]:
                player.notice = '하부 1번 차단기로 승강기 전원을 공급하세요'
            elif self.lift.moving:
                player.notice = '승강기가 이동하고 있습니다'
            elif kind == 'ride':
                self.lift.board(player)
                player.notice = '승강기 이동 중 · 도착 후 내리세요'
            elif self.lift.call(self.call_positions[obj][1]):
                player.notice = '승강기 호출 · 도착 후 플랫폼 위에서 E'
                operated=True
            else:
                player.notice = '승강기 도착 · 플랫폼 위에서 E로 탑승 이동'
        elif kind == 'supply' and obj.open():
            player.notice = f'{ITEM_NAMES[obj.item]} 보급함 개봉 · 아이템을 회수하세요'
        if operated:player.begin_context('console',.45,direction=1 if position[0]>=player.x else -1)
        player.notice_time = 2.2
        self.update(0)
        return True

    def interaction_prompt(self, player):
        if self.boss_started and not self.guard_complete('core'):return None
        if self.controls_locked:
            return self.lift.x,self.lift.y,'승강기 이동 중'
        target = self._target(player)
        if target is None:
            return None
        kind,pos,obj = target
        if kind == 'supply':
            text = f'E: {ITEM_NAMES[obj.item]} 보급함'
        elif kind=='emergency':
            text=('사용 완료 · 승강기 하부 충전소 이용' if self.emergency_used else
                  '핵 노출 후 사용 가능' if self.core_state!='EXPOSED' else
                  '필요한 배터리 확보 완료' if player.battery>=self.core_energy_required else
                  f'E: 광륜용 배터리 {self.core_energy_required}까지 1회 보충')
        elif kind == 'breaker':
            text = f'E: {obj+1}번 차단기 작동' if self.guard_complete('lower' if obj==0 else 'upper') else '금색 표식 침입자 처치 필요'
        elif kind=='seal':text='E: 빛 주입 · 핵 붕괴' if self.core_state=='WEAKENED' else '광륜으로 봉인 고리를 끊으세요'
        elif kind in ('ride','call'):
            text = ('1번 차단기 전원 필요' if not self.breakers[0] else '승강기 이동 중' if self.lift.moving
                    else 'E: 반대 층으로 이동' if kind == 'ride' else 'E: 승강기 호출')
        else:
            text = 'E: 배터리 최대 충전' if self.breakers[0] else '1번 차단기 복구 후 충전 가능'
        if kind=='charger':return pos[0],pos[1]+20,text
        return *pos,text

    @property
    def objective(self):
        if self.sealed:return '그림자 핵 봉쇄 완료 · 도시 전력망을 복구하고 있습니다'
        if not self.breakers[0]:
            count=sum(i in self.defeated_guards for i in self.guard_groups['lower'])
            return f'하부 배전실 · 표식 침입자 처치 {count}/2' if not self.guard_complete('lower') else '하부 배전실 · 1번 차단기를 작동하세요'
        if not self.breakers[1]:
            if self.player_feet<280:return '승강기 구역 · 호출 또는 플랫폼 위 E로 상부에 이동하세요'
            return '상부 고압실 · 금색 표식 침입자를 처치하세요' if not self.guard_complete('upper') else '상부 고압실 · 2번 차단기를 작동하세요'
        if not self.guard_complete('core'):
            return '핵 수호자 · 예고를 피하고 갑각이 열릴 때 반격하세요' if self.boss_started else '핵 봉쇄실 · 동쪽 하강 계단으로 진입하세요'
        if not self.core_cut and self.player_battery<self.core_energy_required:
            return ('배터리 부족 · 핵 왼쪽 비상전원에서 E로 1회 보충하세요' if not self.emergency_used
                    else '비상전원 소진 · 승강기 하부 충전소로 돌아가세요')
        return '그림자 핵 · 광륜으로 금색 봉인 고리를 끊으세요' if not self.core_cut else '봉인 해제 · 오른쪽 단말기에서 E로 빛 주입'

    def navigation_target(self,player):
        if self.sealed:return (*self.seal_position,'도시 전력 복구')
        if not self.breakers[0]:group='lower';goal=(*self.breaker_positions[0],'1번 차단기')
        elif not self.breakers[1]:
            if player.feet_y<280:
                if not self.lift.moving and abs(self.lift.y-96)>8:return (*self.call_positions[0],'승강기 호출 · E')
                return (self.lift.x,96,'승강기 · 플랫폼 위 E')
            group='upper';goal=(*self.breaker_positions[1],'2번 차단기')
        else:
            if player.feet_y>200:return (3008,192,'동쪽 하강 계단')
            if not self.guard_complete('core'):return (3504,96,'핵 수호자') if self.boss_started else (3232,96,'핵 봉쇄실 진입')
            group='core';goal=(*self.core_position,'봉인 고리 · 광륜') if not self.core_cut else (*self.seal_position,'빛 주입 단말기 · E')
            if not self.core_cut and player.battery<self.core_energy_required:
                goal=(*self.charger_position,'승강기 하부 충전소') if self.emergency_used else (*self.emergency_position,'광륜용 비상전원 · E')
        for identity in self.guard_groups[group]:
            if identity not in self.defeated_guards:
                e=next(e for e in self.enemy_placements if e.identity==identity)
                return (e.x,e.feet_y,'금색 표식 침입자')
        return goal

    @property
    def hud_status(self):
        return f'차단기 {sum(self.breakers)}/2'

    def capture_state(self):
        return (tuple(self.breakers),self.lift.snapshot(),self.core_gate.progress,self.power_restore_elapsed,
                tuple(sorted(self.defeated_guards)),self.core_cut,self.sealed,self.seal_elapsed,self.emergency_used,
                (self.boss_started,self.boss_intro,self.arena_gate.progress),self.boss_devices.snapshot(),self.core_cut_elapsed)

    def restore_state(self, state):
        if state:
            breakers,lift,self.core_gate.progress,self.power_restore_elapsed,*extra = state
            self.breakers = list(breakers)
            self.lift.restore(lift)
            self.defeated_guards=set(extra[0]) if extra else set()
            cut,self.sealed,self.seal_elapsed=extra[1:4] if extra else (False,False,0)
            self.core_cut=cut if isinstance(cut,bool) else cut>=2
            self.emergency_used=extra[4] if len(extra)>4 else False
            self.boss_started,self.boss_intro,self.arena_gate.progress=extra[5] if len(extra)>5 else (False,0,1)
            self.boss_devices.restore(extra[6] if len(extra)>6 else None)
            self.core_cut_elapsed=extra[7] if len(extra)>7 else .8 if self.core_cut else 0

    def restore_after_death(self):
        self.core_flash=0
        self.core_cut_elapsed=.8 if self.core_cut else 0
        self.lift.reset_lower()
        self.core_gate.progress = 1 if self.both_breakers else 0
        self.boss_started=False;self.boss_intro=0;self.arena_gate.progress=1
        if not self.guard_complete('core'):self.boss_devices.reset()
        self.update(0)

    def draw(self, camera_x, screen_width, screen_height):
        if self.scene is None:
            from substation_scene import SubstationScene
            self.scene = SubstationScene()
        self.scene.draw(self,camera_x,screen_width,screen_height)

    def draw_labels(self, font, camera_x):
        from substation_ui import draw_labels
        draw_labels(self,font,camera_x)

    def draw_objective_signals(self,player,camera_x):
        from substation_ui import draw_guidance
        draw_guidance(self,player,camera_x)


class SubstationStage(PowerFacilityStage):
    """두 차단기와 전용 승강장까지 담당한다. 핵실은 tower 구역이다."""
    next_stage_id = 'tower'
    destination_name = '중앙 조명탑'

    def __init__(self):
        super().__init__()
        self.width = 3200
        self.tower_lift_position = (3120,144)
        self.enemy_placements = tuple(e for e in self.enemy_placements if e.kind != 'guardian')
        self.guard_groups['core'] = ()
        self.respawns = RespawnDirector(self.enemy_placements)
        self.base_solids[0] = Solid(0,0,self.width,96)
        self.light_regions[-1] = LightRegion(2880,96,3200,540)
        self.update(0)

    def before_update(self, player):
        self.player_feet, self.player_battery = player.feet_y, player.battery
        if self.lift.moving and self.lift.rider is None and self.lift.on_platform(player):
            self.lift.attach(player)

    def near_tower_lift(self, player):
        x,y = self.tower_lift_position
        return (player.motion.on_ground and abs(player.x-x)<=36 and abs(player.feet_y-y)<=8
                and not player.is_attacking and player.light_cast<=0 and not self.controls_locked)

    def interact(self, player):
        if self.near_tower_lift(player):
            if self.both_breakers:
                self.completed = True
                player.clear_input()
                player.notice,player.notice_time='조명탑 전력 연결 · 전용 승강기 탑승',2
            else:
                player.notice,player.notice_time='두 차단기를 복구하면 조명탑 승강기가 작동합니다',2
            return True
        return super().interact(player)

    def interaction_prompt(self, player):
        if self.near_tower_lift(player):
            return (*self.tower_lift_position,'E: 중앙 조명탑으로 상승' if self.both_breakers else '두 차단기 전원 필요')
        return super().interaction_prompt(player)

    @property
    def objective(self):
        if self.completed:return '조명탑 전력 연결 완료 · 전용 승강기로 이동합니다'
        if self.both_breakers:return '동쪽 하강 계단 → 중앙 조명탑 전용 승강기에서 E'
        return super().objective

    def navigation_target(self, player):
        if self.both_breakers:return (*self.tower_lift_position,'조명탑 전용 승강기 · E')
        return super().navigation_target(player)
