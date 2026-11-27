"""타이틀과 플레이 사이의 전환 및 한 실행의 진행을 관리한다."""

import pico2d

from enemy import Shade
from enemy_factory import create_enemy
from bridge_reveal import BridgeReveal
from restoration_ending import RestorationEnding
from player import Player
from residential import ResidentialStage
from hospital import HospitalStage
from substation import SubstationStage
from tower import TowerStage
from world import update_world, restore_enemies
from progress import ProgressRecords
from upgrades import (ManagementVisit, CORE_UPGRADES, SUPPLY_OFFERS,
                      SUPPLY_START, MAP_SELECTION, DEPART_SELECTION)


class GameSession:
    TRANSITION_TIME=2.0
    STAGE_EXIT_TIME = 1.32
    RESIDENTIAL_DOOR_TIME = .43
    NEXT_STAGES = {'hospital': HospitalStage, 'substation': SubstationStage, 'tower': TowerStage}
    PAUSE_ITEMS = ('계속하기', '스테이지 재시작', '타이틀로', '나가기')
    CLEAR_ITEMS = ('도시 지도', '주택가 다시하기', '타이틀로')

    def __init__(self, stage_factory=ResidentialStage, *, show_field_guide=True):
        self.stage_factory = stage_factory
        self.show_field_guide = show_field_guide
        self.guide_page = 0
        self.state = 'TITLE'
        self.selection = 0
        self.pressed_keys = set()
        self.player = None
        self.stage = None
        self.enemies = []
        self.show_debug = False
        self.play_time = 0.0
        self.title_time = 0.0
        self.records = None
        self.management_visit = None
        self.completed_stage_ids = set()
        self.transition_elapsed = 0.0
        self.transition_duration = self.TRANSITION_TIME
        self.transition_swapped = False
        self.exit_origin_x = 0.0
        self.bridge_reveal = None
        self.weapon_tip_open = False
        self.ending = None
        self.side_room = None
        self.workshop_entry_elapsed = 0.0
        self.pause_return_state = 'PLAY'

    @property
    def running(self):
        return self.state != 'QUIT'

    def start_game(self):
        self.close_world()
        self.stage = self.stage_factory()
        self.player = Player(*self.stage.start)
        self.player.face_dir = getattr(self.stage, 'start_direction', 1)
        if self.stage.stage_id in ('hospital','substation','tower'):self.player.unlock_ring()
        self.completed_stage_ids.clear()
        if self.stage.enemy_placements:
            self.enemies = [create_enemy(e) for e in self.stage.enemy_placements]
        else:
            self.enemies = [Shade(*self.stage.enemy_spawn, combat_bounds=self.stage.combat_bounds)]
        self.records = ProgressRecords(self.player, self.stage)
        restore_enemies(self.enemies, self.stage)
        self.play_time = 0.0
        self.state = 'PLAY'

    def restart_stage(self):
        if self.side_room is not None:self.side_room.leave(self)
        if self.ending is not None:
            from ending_view import clear_resources
            clear_resources()
        self.ending = None
        self.weapon_tip_open=False
        self.bridge_reveal = None
        self.completed_stage_ids.discard(self.stage.stage_id)
        self.records.restore_entry(self.player, self.stage)
        restore_enemies(self.enemies, self.stage)
        self.player.clear_input()
        self.state = 'PLAY'
        self.selection = 0
        self.management_visit = None

    @property
    def can_depart(self):
        return (self.stage is not None and self.stage.completed
                and self.stage.next_stage_id in self.NEXT_STAGES
                and self.management_visit is not None)

    @property
    def clear_items(self):
        return ('도시 지도', f'{self.stage.name} 다시하기', '타이틀로')

    def depart(self):
        if self.state != 'MANAGEMENT' or not self.can_depart or self.weapon_tip_open:
            return False
        self.begin_transition(self.TRANSITION_TIME)
        return True

    def begin_transition(self, duration, *, arrived=False):
        self.state = 'TRANSITION'
        self.transition_elapsed = 0.0
        self.transition_duration = duration
        self.transition_swapped = arrived
        self.player.clear_input()

    def update_stage_exit(self, delta_time):
        self.transition_elapsed = min(self.STAGE_EXIT_TIME,
                                      self.transition_elapsed + max(0, delta_time))
        player = self.player
        distance = self.stage.exit_position[0] + 19 - self.exit_origin_x
        delay = self.RESIDENTIAL_DOOR_TIME if self.stage.stage_id == 'residential' else .12
        progress = min(1, max(0, (self.transition_elapsed - delay) / .52))
        player.x = self.exit_origin_x + distance * progress
        player.is_moving = 0 < progress < 1 and abs(distance) >= 1
        if player.is_moving:
            player.face_dir = 1 if distance > 0 else -1
            walk = player.walk_data
            stride = (abs(distance) * progress) % walk['cycle_distance']
            player.walk_frame = int(stride / walk['cycle_distance'] * len(walk['frames']))
        if self.transition_elapsed >= self.STAGE_EXIT_TIME:
            self.state = 'STAGE_CLEAR'

    def _enter_next_stage(self):
        self.stage = self.NEXT_STAGES[self.stage.next_stage_id]()
        p = self.player
        p.x, p.feet_y = self.stage.start
        p.spawn_position = p.checkpoint_position = p.last_safe_position = self.stage.start
        if self.stage.stage_id != 'tower':p.health, p.battery = 3, p.max_battery
        p.light = None
        p.reset_actions_after_return(invulnerability=0)
        p.face_dir = getattr(self.stage, 'start_direction', 1)
        p.notice = ''
        p.notice_time = 0
        self.enemies = [create_enemy(e) for e in self.stage.enemy_placements]
        restore_enemies(self.enemies, self.stage)
        self.records = ProgressRecords(p, self.stage)
        self.management_visit = None
        self.selection = 0

    def open_city_map(self):
        if (self.stage is None or not self.stage.completed
                or self.state not in ('STAGE_CLEAR', 'CITY_MAP', 'MANAGEMENT')):
            return False
        if self.management_visit is None:
            self.management_visit = ManagementVisit()
        self.state = 'CITY_MAP'
        self.selection = 0
        self.player.clear_input()
        return True

    def open_management(self):
        if self.state != 'CITY_MAP' or self.management_visit is None:
            return False
        self.state = 'MANAGEMENT'
        self.selection = MAP_SELECTION if self.management_visit.completed else 0
        self.player.clear_input()
        if self.stage.stage_id=='residential' and self.player.unlock_ring():
            self.weapon_tip_open=True
            self.player.notice_time=0
            self.records.remember(self.player,self.stage)
        return True

    def return_to_title(self):
        self.close_world()
        self.state = 'TITLE'
        self.selection = 0

    def clear_input(self):
        self.pressed_keys.clear()
        if self.player is not None:
            self.player.clear_input()

    def handle_event(self, event):
        if event.type == pico2d.SDL_QUIT:
            self.state = 'QUIT'
            return
        if event.type not in (pico2d.SDL_KEYDOWN, pico2d.SDL_KEYUP):
            return
        new_press = event.type == pico2d.SDL_KEYDOWN and event.key not in self.pressed_keys
        if event.type == pico2d.SDL_KEYDOWN:
            self.pressed_keys.add(event.key)
        else:
            self.pressed_keys.discard(event.key)
        if self.state=='MANAGEMENT' and self.weapon_tip_open:
            if new_press and event.key==pico2d.SDLK_e:
                self.weapon_tip_open=False
                self.player.clear_input()
            return
        if self.state=='PLAY' and self.bridge_reveal is not None and self.bridge_reveal.active:
            if new_press and event.key==pico2d.SDLK_SPACE:
                self.bridge_reveal.skip(self.stage)
                self._finish_bridge_reveal()
            elif new_press and event.key==pico2d.SDLK_ESCAPE:
                self.state='PAUSED';self.selection=0;self.player.clear_input()
            return
        if self.state == 'TITLE':
            if not new_press:
                return
            if event.key in (pico2d.SDLK_UP, pico2d.SDLK_DOWN):
                self.selection = 1 - self.selection
            elif event.key == pico2d.SDLK_ESCAPE:
                self.state = 'QUIT'
            elif event.key == pico2d.SDLK_e:
                if self.selection == 0:
                    if self.show_field_guide:
                        self.guide_page = 0
                        self.state = 'FIELD_GUIDE'
                    else:
                        self.start_game()
                else:
                    self.state = 'QUIT'

        elif self.state == 'FIELD_GUIDE' and new_press:
            from field_guide import CHAPTERS
            last_page = len(CHAPTERS) - 1
            if event.key == pico2d.SDLK_ESCAPE:
                self.return_to_title()
            elif event.key in (pico2d.SDLK_RETURN, pico2d.SDLK_KP_ENTER) or (
                event.key == pico2d.SDLK_e and self.guide_page == last_page
            ):
                self.start_game()
                self.begin_transition(self.TRANSITION_TIME, arrived=True)
            elif event.key in (pico2d.SDLK_e, pico2d.SDLK_RIGHT):
                self.guide_page = min(last_page, self.guide_page + 1)
            elif event.key == pico2d.SDLK_LEFT:
                self.guide_page = max(0, self.guide_page - 1)

        elif self.state=='ENDING' and new_press:
            if self.ending is not None and not self.ending.ready:
                if event.key==pico2d.SDLK_ESCAPE:self.ending.paused=not self.ending.paused
                elif event.key==pico2d.SDLK_SPACE and self.ending.skip():self.player.clear_input()
                return
            if event.key in (pico2d.SDLK_UP,pico2d.SDLK_DOWN):
                self.selection=(self.selection+(-1 if event.key==pico2d.SDLK_UP else 1))%3
            elif event.key==pico2d.SDLK_ESCAPE:self.return_to_title()
            elif event.key==pico2d.SDLK_e:
                if self.selection==0:self.restart_stage()
                elif self.selection==1:self.return_to_title()
                else:self.state='QUIT'
        elif self.state == 'STAGE_CLEAR' and new_press:
            if event.key in (pico2d.SDLK_UP, pico2d.SDLK_DOWN):
                step = -1 if event.key == pico2d.SDLK_UP else 1
                self.selection = (self.selection + step) % len(self.CLEAR_ITEMS)
            elif event.key == pico2d.SDLK_ESCAPE:
                self.return_to_title()
            elif event.key == pico2d.SDLK_e:
                if self.selection == 0:
                    self.open_city_map()
                elif self.selection == 1:
                    self.restart_stage()
                else:
                    self.return_to_title()
        elif self.state == 'CITY_MAP' and new_press:
            if event.key == pico2d.SDLK_e:
                self.open_management()
            elif event.key == pico2d.SDLK_ESCAPE:
                self.state = 'STAGE_CLEAR'
                self.selection = 0
                self.player.clear_input()
        elif self.state == 'MANAGEMENT' and new_press:
            if event.key in (pico2d.SDLK_LEFT, pico2d.SDLK_RIGHT):
                step = -1 if event.key == pico2d.SDLK_LEFT else 1
                count = DEPART_SELECTION + int(self.can_depart)
                self.selection = (self.selection + step) % count
            elif event.key == pico2d.SDLK_ESCAPE:
                self.open_city_map()
            elif event.key == pico2d.SDLK_e:
                if self.selection == MAP_SELECTION:
                    self.open_city_map()
                elif self.selection == DEPART_SELECTION:
                    self.depart()
                else:
                    bought = (self.management_visit.purchase(self.player, self.selection)
                              if self.selection < SUPPLY_START else
                              self.management_visit.purchase_supply(self.player, self.selection-SUPPLY_START))
                    if bought:
                        self.records.remember(self.player, self.stage)
                        # 새 E를 다시 눌러도 같은 물품을 연속 구매하지 않도록 한다.
                        self.selection = MAP_SELECTION
        elif self.state == 'ROOM':
            if new_press and event.key==pico2d.SDLK_ESCAPE and not self.side_room.service_open:
                self.state='PAUSED';self.pause_return_state='ROOM';self.selection=0;self.player.clear_input()
            else:self.side_room.handle_event(event,new_press,self.player)
        elif self.state == 'PLAY':
            if event.type == pico2d.SDL_KEYDOWN and not new_press:
                return
            if new_press and event.key == pico2d.SDLK_ESCAPE:
                self.state = 'PAUSED'
                self.pause_return_state = 'PLAY'
                self.selection = 0
                self.player.clear_input()
            elif new_press and event.key == pico2d.SDLK_F1:
                self.show_debug = not self.show_debug
            elif getattr(self.stage, 'controls_locked', False):
                self.player.clear_input()
            else:
                self.player.handle_event(event)
        elif self.state == 'PAUSED' and new_press:
            if event.key == pico2d.SDLK_ESCAPE:
                self.state = self.pause_return_state
                self.player.clear_input()
            elif event.key in (pico2d.SDLK_UP, pico2d.SDLK_DOWN):
                step = -1 if event.key == pico2d.SDLK_UP else 1
                self.selection = (self.selection + step) % len(self.PAUSE_ITEMS)
            elif event.key == pico2d.SDLK_e:
                if self.selection == 0:
                    self.state = self.pause_return_state
                    self.player.clear_input()
                elif self.selection == 1:
                    self.restart_stage()
                elif self.selection == 2:
                    self.close_world()
                    self.state = 'TITLE'
                    self.selection = 0
                else:
                    self.state = 'QUIT'

    def update(self, delta_time, focused=True):
        if not focused:
            self.clear_input()
            return
        if self.state == 'TITLE':
            self.title_time += max(0.0,min(delta_time,.1))
            return
        if self.state == 'FIELD_GUIDE':
            return
        if self.state == 'STAGE_EXIT':
            self.update_stage_exit(delta_time)
            return
        if self.state=='ENDING':
            if self.ending is not None:self.ending.update(delta_time)
            return
        if self.state == 'TRANSITION':
            self.transition_elapsed = min(self.transition_duration, self.transition_elapsed + max(0, delta_time))
            ride = self.player.context_motion if self.transition_duration>self.TRANSITION_TIME else None
            if ride is not None:ride.update(delta_time)
            if self.transition_elapsed >= self.transition_duration/2 and not self.transition_swapped:
                self._enter_next_stage()
                if ride is not None:self.player.context_motion=ride
                self.transition_swapped = True
            if self.transition_elapsed >= self.transition_duration-1e-8:
                self.state = 'PLAY'
                self.player.clear_input()
            return
        if self.state=='ROOM':
            dialogue_was_open=self.side_room.service_open
            self.side_room.update(delta_time,self)
            if not dialogue_was_open:self.play_time+=max(0,delta_time)
            return
        if self.state=='WORKSHOP_ENTER':
            from side_rooms import SideRoom,WORKSHOP_ENTER_TIME,WORKSHOP_SCENE_CHANGE
            self.workshop_entry_elapsed += max(0.,delta_time)
            if self.side_room is None and self.workshop_entry_elapsed>=WORKSHOP_SCENE_CHANGE:
                self.side_room=SideRoom('workshop',self.player)
            if self.workshop_entry_elapsed>=WORKSHOP_ENTER_TIME:
                self.state='ROOM'
                self.player.clear_input()
            return
        if self.state == 'PLAY':
            from discovery_doors import nearby_room
            room_kind=nearby_room(self.stage,self.player) if self.player.interaction_requested else None
            if room_kind=='workshop':
                self.player.clear_input()
                self.workshop_entry_elapsed=0.0
                self.state='WORKSHOP_ENTER'
                return
            if room_kind is not None:
                from side_rooms import SideRoom
                self.side_room=SideRoom(room_kind,self.player);self.state='ROOM'
                return
            if self.bridge_reveal is not None and self.bridge_reveal.active:
                self.bridge_reveal.update(delta_time,self.stage)
                if not self.bridge_reveal.active:self._finish_bridge_reveal()
                return
            was_powered=self.stage.fixture_powered
            was_completed = self.stage.completed
            lift=getattr(self.stage,'lift',None)
            was_riding=lift is not None and lift.moving and lift.rider is self.player
            update_world(delta_time, self.player, self.enemies, self.stage, self.records)
            if was_riding and not lift.moving and not self.stage.controls_locked:
                # 탑승 중 누른 이동만 도착 뒤 이어 받는다. 공격/점프/E는 재생하지 않는다.
                movement={pico2d.SDLK_LEFT,pico2d.SDLK_RIGHT,pico2d.SDLK_LSHIFT,pico2d.SDLK_RSHIFT}
                self.player.pressed_keys.update(self.pressed_keys & movement)
            if self.stage.stage_id=='residential' and not was_powered and self.stage.fixture_powered:
                self.bridge_reveal=BridgeReveal.start(self.player,self.stage)
                self.player.clear_input()
                self.stage.bridge_elapsed=0
                self.stage.reveal_light_elapsed=0
                self.stage.sync_bridge()
                self.records.remember(self.player,self.stage)
                return
            self.play_time += delta_time
            if self.stage.completed:
                self.completed_stage_ids.add(self.stage.stage_id)
                if self.stage.stage_id=='substation' and self.stage.next_stage_id=='tower':
                    self.begin_transition(2.8)
                    self.player.begin_context('lift',2.8,direction=self.player.face_dir)
                elif self.stage.stage_id in ('residential', 'hospital') and not was_completed:
                    self.state = 'STAGE_EXIT'
                    self.transition_elapsed = 0.0
                    self.exit_origin_x = self.player.x
                    self.player.invulnerability = 0
                    self.player.is_moving = False
                else:
                    self.state = 'ENDING' if self.stage.stage_id=='tower' or getattr(self.stage,'sealed',False) else 'STAGE_CLEAR'
                if self.state=='ENDING':self.ending=RestorationEnding()
                self.selection = 0
                self.player.clear_input()

    def _finish_bridge_reveal(self):
        self.stage.apply_rewards(self.player)
        self.player.clear_input()
        self.player.notice,self.player.notice_time='다리를 건너 출구로 이동하세요',2.8
        self.records.remember(self.player,self.stage)

    def close_world(self):
        if self.ending is not None:
            from ending_view import clear_resources
            clear_resources()
        self.ending=None
        self.guide_page=0
        self.side_room=None
        self.workshop_entry_elapsed=0.0
        self.pause_return_state='PLAY'
        self.weapon_tip_open=False
        self.bridge_reveal=None
        self.title_time = 0.0
        self.player = None
        self.enemies.clear()
        self.stage = None
        self.records = None
        self.management_visit = None
