"""중앙 배전에서 갈라지는 상하층 창고·정비실과 정전 귀환 동선."""

from combat import overlaps
from physics import Solid
from stage import Stage, GROUND_Y, EnemyPlacement
from lighting import LightRegion
from power_doors import PowerDoor
from supplies import SupplyBox
from fragment_cache import FragmentCache
from inventory import MEDKIT, LIGHT_BOMB, SHIELD, ITEM_NAMES
from respawn import RespawnDirector
from hospital_ward import QuarantineWard
from elevator import Elevator


class HospitalStage(Stage):
    name = '운하 병원'
    stage_id = 'hospital'
    next_stage_id = 'substation'
    destination_name = '중앙 변전소'
    start_direction = -1

    def __init__(self):
        super().__init__()
        self.width = 2880
        self.start = (1432, GROUND_Y)
        self.fixture_position = (1488, GROUND_Y)
        self.fixture_checkpoint = self.start
        self.terminal_position = (1376, GROUND_Y)
        self.exit_position = (1664, GROUND_Y)
        self.circuit = 'A'
        self.parts = {'A': False, 'B': False}
        self.installed = {'A': False, 'B': False}
        self.returned = {'A': False, 'B': False}
        self.room_cleared = {'A': False, 'B': False}
        self.room_guards = {'A': 'hospital-shade-0', 'B': 'hospital-shade-6'}
        self.return_open = {'A': False, 'B': False}
        self.return_checkpoints = {'A': (384,288), 'B': (2816,288)}
        self.blackout_remaining = 0.0
        self.ward=QuarantineWard()
        self.lift=Elevator(upper_y=288)
        self.call_positions=((1712,96),(1936,288))
        self.transfer_gate=PowerDoor('hospital-transfer',1888,feet_y=288,height=144)
        self.transfer_gallery=Solid(1856,268,2432,288,True)
        # 연결 복도를 살짝 낮춘 중간 발판으로 끊어 귀환 시 아래 운반대에 내려갈 수 있다.
        self.transfer_pieces=(Solid(1856,268,2144,288,True),
                              Solid(2160,224,2224,240,True),
                              Solid(2224,268,2432,288,True))
        self.part_positions = {'A': (384, 304), 'B': (2816, 304)}
        self.latch_positions = {'A': (1088,96), 'B': (1952,96)}
        self.doors = {'A': PowerDoor('hospital-a', 1136, progress=1),
                      'B': PowerDoor('hospital-b', 1888),
                      'exit': PowerDoor('hospital-exit', 1664, height=176, blocks_corridor=False)}
        self.power_restore_elapsed = 0.0
        self.record_time = 0.0
        self.visual_time = 0.0
        self.supply_boxes = (SupplyBox('hospital-a-return-medkit', 816, 144, item=MEDKIT),
                             SupplyBox('hospital-b-return-bomb', 2000, 96, item=LIGHT_BOMB),
                             SupplyBox('hospital-hub-shield', 1568, 96, item=SHIELD))
        self.fragment_cache = FragmentCache('hospital-upper-cache', 160, 288)
        self.battery_pack_position = (1328, 112)
        self.ascent_ledges = (Solid(752,96,880,144), Solid(656,176,752,192,True),
                              Solid(608,224,688,240,True))
        self.archive_gallery = Solid(64,268,608,288,True)
        self.archive_pieces=(self.archive_gallery,)
        # 실제 충돌이 있는 운반대는 그려진 병상 사이의 빈 통로에만 둔다.
        self.ward_cover=Solid(472,96,524,128)
        self.battle_trolley=Solid(2640,288,2704,336)
        self.maintenance_cover = Solid(2144,96,2240,144)
        self.enemy_step_obstacles=(self.ward_cover,self.maintenance_cover,self.battle_trolley)
        self.maintenance_gallery = Solid(2432,268,2848,288,True)
        self.cover_solids = (self.ascent_ledges[0],self.maintenance_cover,self.ward_cover,
                             self.battle_trolley)
        self.base_solids = [Solid(0, 0, self.width, 96), *self.ascent_ledges,
                            *self.archive_pieces,self.ward_cover,self.maintenance_cover,
                            self.maintenance_gallery,*self.transfer_pieces,self.battle_trolley]
        self.light_regions = [LightRegion(0,96,1152,540), LightRegion(1152,96,1344,540),
                              LightRegion(1344,96,1664,540), LightRegion(1664,96,1920,540),
                              LightRegion(1920,96,2880,540)]
        self.enemy_placements = tuple(EnemyPlacement(f'hospital-shade-{i}', x, y, bounds, ranged,
                                                     'wraith' if i in (3,7) else 'shade')
            for i, (x, y, bounds, ranged) in enumerate((
                (528,288,(448,608),False), (304,96,(128,336),False),
                (1248,96,(1184,1312),False), (1008,96,(880,1120),False),
                (1776,96,(1696,1872),False), (2048,96,(1952,2120),True),
                (2544,288,(2432,2712),False), (2608,288,(2432,2848),False),
                (960,96,(880,1120),False), (2784,288,(2600,2816),True),
                (576,96,(448,704),False))))
        # 순찰은 교전 구역 안에서 하고, 빛을 피할 때만 연결된 계단·복도까지 이동한다.
        self.light_retreat_bounds = {
            'hospital-shade-0':(64,608),'hospital-shade-1':(64,704),'hospital-shade-10':(64,752),
            'hospital-shade-2':(880,1312),'hospital-shade-8':(752,1312),
            'hospital-shade-4':(1696,2120),'hospital-shade-5':(1920,2400),
            'hospital-shade-6':(2144,2848),'hospital-shade-9':(2144,2848)}
        self.respawns = RespawnDirector(self.enemy_placements)
        self.in_hub = True
        self.scene = None
        self.update(0)

    def before_update(self,player):
        self.in_hub=1312<=player.x<=1696
        if self.lift.moving and self.lift.rider is None and self.lift.on_platform(player):
            self.lift.attach(player)

    @property
    def controls_locked(self):
        return self.lift.moving and self.lift.rider is not None

    @property
    def local_light_regions(self):
        regions=[self.light_regions[2],*self.permanent_light_regions]
        if self.powered_circuit is not None:
            regions.append(self.light_regions[1 if self.powered_circuit=='A' else 3])
        return tuple(regions)

    @property
    def permanent_light_regions(self):
        return tuple(LightRegion(0,96,1344,540) if key=='A' else LightRegion(1664,96,2880,540)
                     for key in ('A','B') if self.installed[key])

    def is_respawn_sealed(self,point):
        key='A' if point.x<1344 else 'B' if point.x>1664 else None
        return self.fixture_powered or key is not None and self.installed[key]

    @property
    def powered_circuit(self):
        if self.circuit=='B' and not self.installed['A']:return None
        return None if self.parts[self.circuit] or self.installed[self.circuit] else self.circuit

    @property
    def returning_key(self):
        return next((k for k in ('A','B') if self.parts[k] and not self.returned[k]),None)

    def door_should_open(self, key):
        if key=='B' and not self.installed['A']:return False
        return self.fixture_powered or key != 'exit' and (self.installed[key] or self.powered_circuit == key or self.parts[key])

    def corridor_points(self, key):
        return (self.respawns.points[2 if key=='A' else 4],)

    def supply_lock_reason(self, box):
        if box.identity=='hospital-b-return-bomb' and not self.parts['B']:
            return '전원 모듈 회수 후 귀환 보급함 개방'
        if box.item == SHIELD and not any(self.installed.values()):
            return '첫 구역을 복구하면 보호막 보급함 개방'
        return ''

    @property
    def fixed_light_regions(self):
        if self.fixture_powered:
            return (LightRegion(0, 96, self.width, 540),)
        return self.local_light_regions

    def is_temporarily_lit(self, box):
        return any(overlaps(box, (r.left, r.bottom, r.right, r.top)) for r in self.fixed_light_regions)

    @property
    def part_count(self):
        return sum(self.parts.values())

    @property
    def hud_status(self):
        if self.fixture_powered:
            return '병원 복구 완료'
        return f'구역 복구 {sum(self.installed.values())}/2'

    def update(self, delta_time):
        dt = max(0, delta_time)
        self.visual_time += dt
        self.record_time = max(0, self.record_time - dt)
        self.blackout_remaining = max(0,self.blackout_remaining-dt)
        if self.fixture_powered:
            self.power_restore_elapsed = min(1.2, self.power_restore_elapsed + dt)
        for key, door in self.doors.items():
            door.update(dt,self.door_should_open(key))
        self.transfer_gate.update(dt,self.installed['A'])
        self.lift.update(dt)
        self.ward.update(dt)
        self.solids = self.base_solids + self.ward.solids + [self.lift.solid] + [d.solid for d in self.doors.values() if d.blocks_corridor and not d.is_open]
        if not self.transfer_gate.is_open:self.solids.append(self.transfer_gate.solid)
        for box in self.supply_boxes:
            box.update(dt)
        self.fragment_cache.update(dt)

    def collect_pickups(self, player):
        pending = self.returning_key
        if (pending is not None and player.motion.on_ground and abs(player.feet_y-96)<=8
                and 1352<=player.x<=1656):
            self.returned[pending] = True
            player.checkpoint_position = self.start
            player.notice,player.notice_time = '중앙 도착 · 금색 복구 장치 앞에서 E로 설치',2.2
        for box in self.supply_boxes:
            if box.pickup_ready and overlaps(player.get_bb(), box.pickup_bounds) and player.add_item(box.item):
                box.claimed = True
        x, y = self.battery_pack_position
        if not self.battery_pack_collected and player.battery < player.max_battery and overlaps(
                player.get_bb(), (x-10, y-12, x+10, y+12)):
            amount = min(50, player.max_battery-player.battery)
            player.battery += amount
            self.battery_pack_collected = True
            player.notice, player.notice_time = f'비상 배터리 +{amount}', 1.8

    def update_combat_seals(self,enemies):
        actors={e.identity:e for e in enemies}
        ward_guard=actors.get(self.ward.guard_identity)
        if ward_guard is not None and not ward_guard.alive and ward_guard.death_by_hit:self.ward.guard_cleared=True
        for key,identity in self.room_guards.items():
            actor=actors.get(identity)
            if actor is not None and not actor.alive and actor.death_by_hit:self.room_cleared[key]=True

    def draw_combat_targets(self,enemies,camera_x):
        from combat_seals import draw_target_mark
        targets={self.room_guards['B']} if self.circuit=='B' and not self.room_cleared['B'] else set()
        if self.circuit=='A':
            if not self.ward.activated and not self.ward.guard_cleared:targets.add(self.ward.guard_identity)
            elif self.ward.activated and not self.room_cleared['A']:targets.add(self.room_guards['A'])
        for enemy in enemies:
            if enemy.alive and enemy.identity in targets:draw_target_mark(enemy,camera_x)

    def detach_part(self,key,player):
        if self.parts[key]:return False
        if key=='B' and not self.installed['A']:
            player.notice,player.notice_time='A 구역을 복구해 B 진입 전원을 연결하세요',2
            return False
        if self.carried_key is not None:
            player.notice,player.notice_time='운반 중인 부품을 중앙에 먼저 설치하세요',2
            return False
        if not self.room_cleared[key]:
            player.notice,player.notice_time='금색 표식 침입자를 처치해 부품 잠금을 해제하세요',2
            return False
        if self.powered_circuit!=key:
            player.notice,player.notice_time=f'중앙에서 {key} 회로를 선택하세요',2
            return False
        if key=='A' and not self.ward.activated:
            player.notice,player.notice_time='아래 병동의 비상전원을 먼저 작동하세요',2
            return False
        self.parts[key]=True
        self.returned[key]=False
        self.return_open[key]=True
        self.blackout_remaining=1.2
        player.checkpoint_position=self.return_checkpoints[key]
        self.respawns.arm_warning([p.identity for p in self.corridor_points(key)],4)
        name='전력 퓨즈' if key=='A' else '전원 모듈'
        player.notice,player.notice_time=f'{name} 확보 · 귀환 문 비상 개방',2.2
        self.update(0)
        return True

    @property
    def carried_key(self):
        return next((key for key in ('A','B') if self.parts[key] and not self.installed[key]),None)

    def install_part(self,player):
        key=self.carried_key
        if key=='B' and not self.installed['A']:
            player.notice='A 구역을 먼저 복구하세요'
            return
        if key is None or not self.returned[key]:
            player.notice='상층 부품을 회수해 중앙 복구 장치로 가져오세요'
            return
        self.installed[key]=True
        for point in self.respawns.points:
            if self.is_respawn_sealed(point):
                point.state='SEALED';point.warning_elapsed=0;point.appear_remaining=0
        if all(self.installed.values()):
            self.fixture_powered=True;self.power_restore_elapsed=0;self.record_time=6
            self.apply_rewards(player)
            player.notice='병원 복구 완료 · 전력 조각 +2'
        else:
            self.circuit='B' if key=='A' else 'A'
            player.notice='A 구역 복구 · 동쪽 이송 승강대 가동'
        player.checkpoint_position=self.start

    def apply_rewards(self, player):
        if self.fixture_powered and not self.reward_claimed:
            player.fragments += 2
            self.reward_claimed = True

    def _target(self, player):
        if self.controls_locked or not player.motion.on_ground or player.is_attacking or player.light_cast > 0:
            return None
        if self.installed['A'] and self.lift.on_platform(player):
            return 'ride',(self.lift.x,self.lift.y),None
        targets = [('exit', self.exit_position, None)]
        targets += [('call',pos,i) for i,pos in enumerate(self.call_positions)]
        if not self.ward.activated:targets.append(('ward',self.ward.power_position,None))
        targets += [('part',(x,y-16),key) for key,(x,y) in self.part_positions.items() if not self.parts[key]]
        if not self.fixture_powered:
            if not any(self.installed.values()) and self.carried_key is None:
                targets.append(('terminal',self.terminal_position,None))
            if self.carried_key is not None:
                targets.append(('repair',self.fixture_position,None))
        targets += [('supply', (b.x, b.feet_y), b) for b in self.supply_boxes if not b.opened]
        if not self.fragment_cache.opened:
            targets.append(('cache', (self.fragment_cache.x, self.fragment_cache.feet_y), self.fragment_cache))
        candidates = [t for t in targets if abs(player.x-t[1][0]) <= 48 and abs(player.feet_y-t[1][1]) <= 8]
        return min(candidates, key=lambda t: abs(player.x-t[1][0]), default=None)

    def interact(self, player):
        target = self._target(player)
        if target is None:
            return False
        kind, _, obj = target
        if kind in ('ride','call'):
            if not self.installed['A']:
                player.notice='A 구역 복구 후 이송 승강대를 사용할 수 있습니다'
            elif self.lift.moving:
                player.notice='이송 승강대 이동 중'
            elif kind=='ride':
                self.lift.board(player)
                player.notice='이송 승강대 · 상층 연결 복도' if self.lift.target_y==288 else '이송 승강대 · 아래층'
            elif self.lift.call(self.call_positions[obj][1]):
                player.notice='이송 승강대 호출'
            else:player.notice='플랫폼 위에서 E로 이동하세요'
            player.notice_time=1.8
            self.update(0)
            return True
        if kind=='ward':
            if self.circuit!='A' or self.carried_key:
                player.notice='A 회로를 선택한 뒤 병동 전원을 작동하세요'
            elif not self.ward.guard_cleared:
                player.notice='아래 병동의 금색 표식 침입자를 처치하세요'
            else:
                self.ward.activated=True
                player.notice='비상전원 시동 · 상층 셔터 작동'
            player.notice_time=1.8
            self.update(0)
            return True
        if kind == 'part':
            return self.detach_part(obj,player)
        if kind == 'terminal':
            if self.carried_key:
                player.notice = '오른쪽 복구 장치에 운반 중인 부품을 먼저 설치하세요'
            elif any(self.installed.values()):
                player.notice = f'다음 목적지: {self.circuit} 구역 · 금색 안내를 따라가세요'
            else:
                self.circuit = 'A'
                player.notice = 'A 의료 창고 복구 후 B 이송 승강대가 가동됩니다'
        elif kind == 'repair':
            self.install_part(player)
        elif kind == 'cache':
            if obj.open():
                player.fragments += 1
            player.notice = '상부 선택 보급고 · 전력 조각 +1'
        elif kind == 'supply':
            reason = self.supply_lock_reason(obj)
            if reason:
                player.notice = reason
            elif obj.open():
                player.notice = f'{ITEM_NAMES[obj.item]} 보급함 개봉 · 아이템을 회수하세요'
        elif kind == 'exit':
            if self.fixture_powered and self.doors['exit'].is_open:
                self.completed = True
                player.clear_input()
            else:
                player.notice = '두 부품으로 병원 전력을 복구하고 문이 열릴 때까지 기다리세요'
        player.notice_time = 3 if self.fixture_powered else 2
        self.update(0)
        return True

    def interaction_prompt(self, player):
        target = self._target(player)
        if target is None:
            return None
        kind, position, obj = target
        # 잠긴 설비의 상태는 셔터·소켓·표시등으로 보여 주고 상시 설명 문구를 띄우지 않는다.
        if kind=='supply' and self.supply_lock_reason(obj):return None
        if kind=='repair' and not self.carried_key:return None
        if kind=='exit':return None
        labels = {'ward':'E: 비상전원' if self.ward.guard_cleared else '표식 침입자 처치 필요',
                  'terminal': 'E: 진입 전원 확인',
                  'repair': 'E: 부품 설치',
                  'cache': 'E: 선택 보급고 · 조각 +1',
                  'exit': 'E: 변전소로 이동'}
        if kind == 'ride':
            label = 'E: 2층으로 올라가기' if self.lift.y == self.lift.lower_y else 'E: 1층으로 내려가기'
        elif kind == 'call':
            if not self.installed['A']:
                label = 'A 구역 복구 후 가동'
            elif self.lift.moving:
                label = '이송 승강대 이동 중'
            elif self.lift.y == position[1]:
                label = '승강대 위에서 E로 이동'
            else:
                label = 'E: 이송 승강대 호출'
        elif kind == 'part':
            label=(f'E: {"전력 퓨즈" if obj=="A" else "전원 모듈"} 회수·운반'
                   if self.room_cleared[obj] else '표식 침입자 처치 필요')
        elif kind == 'supply':
            label = self.supply_lock_reason(obj) or f'E: {ITEM_NAMES[obj.item]} 보급함'
        else:
            label = labels[kind]
        return *position, label

    @property
    def objective(self):
        if self.completed:
            return '운하 병원 · 복구 완료'
        if self.fixture_powered:
            return '완료 · 중앙 오른쪽의 변전소 연결 통로로 이동하세요'
        pending = self.carried_key
        if pending:
            return (f'{pending} 부품 운반 · 중앙 복구 장치에 E로 설치하세요' if self.returned[pending]
                    else f'{pending} 부품 회수 완료 · 중앙 복구 장치에 돌아가 설치하세요')
        key=self.circuit
        destination='A 의료 창고' if key=='A' else 'B 응급 정비실'
        if key=='A' and not self.ward.activated:
            return '격리 병동 · 비상전원을 작동하세요' if self.ward.guard_cleared else '격리 병동 · 아래층 표식 침입자를 처치하세요'
        if key=='B':return 'B 응급 정비실 · 이송 승강대로 상층 진입 · 전원 모듈 회수'
        if not self.room_cleared[key]:return f'{destination} · 금색 표식 침입자를 처치하세요'
        return f'{destination} · 상층의 부품 앞에서 E로 회수하세요'

    def navigation_target(self,player):
        if self.controls_locked:return (self.lift.x,self.lift.y,'이송 승강대 이동 중')
        if self.fixture_powered:return (*self.exit_position,'변전소 연결 통로')
        if self.carried_key:return (*self.fixture_position,'중앙 복구 장치')
        key=self.circuit
        if key=='A' and not self.ward.activated:return (*self.ward.power_position,'격리 병동 비상전원')
        if key=='B':
            if player.feet_y < self.transfer_pieces[1].top - 8:
                if not self.lift.moving and self.lift.y != self.lift.lower_y:
                    return (*self.call_positions[0], '이송 승강대 호출')
                return (self.lift.x, self.lift.lower_y, '이송 승강대 · 플랫폼 위 E')
            if 2112 <= player.x < 2240:
                return (2288,288,'연결 발판을 건너 정비실로')
        if key=='A' and player.feet_y<280:
            route=((816,144),(704,192),(656,240),(576,288))
            x,y=next(((x,y) for x,y in route if y>player.feet_y+8),route[-1])
            return x,y,'A 의료 창고 · 계단 위'
        x,y=self.part_positions[key]
        return x,y-16,'A 전력 퓨즈' if key=='A' else 'B 전원 모듈'

    def capture_state(self):
        return (self.circuit, tuple(self.parts.values()), tuple(self.return_open.values()),
                tuple(d.progress for d in self.doors.values()), self.power_restore_elapsed, self.record_time,
                tuple(self.returned.values()),self.blackout_remaining,tuple(self.room_cleared.values()),tuple(self.installed.values()),self.ward.snapshot(),self.lift.snapshot(),self.transfer_gate.progress)

    def restore_state(self, state):
        if not state:
            return
        (self.circuit, parts, latches, doors, self.power_restore_elapsed, self.record_time,
         returned,self.blackout_remaining,cleared,*installed) = state
        self.installed=dict(zip(('A','B'),installed[0] if installed else (False,False)))
        self.room_cleared=dict(zip(('A','B'),cleared))
        self.parts = dict(zip(('A', 'B'), parts))
        self.return_open = dict(zip(('A', 'B'), latches))
        self.returned = dict(zip(('A','B'),returned))
        self.ward.restore(installed[1] if len(installed)>1 else None,self.parts['A'])
        if len(installed)>2:self.lift.restore(installed[2])
        else:self.lift.reset_lower()
        self.transfer_gate.progress=installed[3] if len(installed)>3 else float(self.installed['A'])
        for door, progress in zip(self.doors.values(), doors):
            door.progress = progress

    def restore_after_death(self):
        self.lift.reset_lower()
        self.transfer_gate.progress=float(self.installed['A'])
        if self.fixture_powered:
            self.power_restore_elapsed = 1.2
        for key, door in self.doors.items():
            door.progress = 1 if self.door_should_open(key) else 0
        self.blackout_remaining = 0
        self.ward.stabilize(self.parts['A'])
        self.update(0)

    def draw(self, camera_x, screen_width, screen_height):
        if self.scene is None:
            from hospital_scene import HospitalScene
            self.scene = HospitalScene()
        self.scene.draw(self, camera_x, screen_width, screen_height)

    def draw_labels(self, font, camera_x):
        from hospital_ui import draw_labels
        draw_labels(self,font,camera_x)

    def draw_objective_signals(self,player,camera_x):
        from hospital_ui import draw_guidance
        draw_guidance(self,player,camera_x)

    def draw_foreground(self,player,camera_x):
        # 상자 앞면만 발보다 앞에 그려 상자를 뚫고 서 있는 듯한 겹침을 줄인다.
        from effects import blended
        for box in self.supply_boxes:
            if abs(player.x-box.x)>44 or abs(player.feet_y-box.feet_y)>8:continue
            x,y=box.x-camera_x,box.feet_y
            with blended((x-40,y,x+40,y+24)):box.draw(camera_x)
