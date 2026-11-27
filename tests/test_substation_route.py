import unittest
from unittest.mock import Mock,patch
import pico2d
from session import GameSession
from substation import PowerFacilityStage as SubstationStage
# 공유 설비/핵 판정의 단위 검사. 실제 분리 구역은 test_tower_discovery에서 검증.
from world import update_world,restore_enemies
from tests.test_air_attack import tap
from physics import Motion
from visibility import build_field


class SubstationRouteTests(unittest.TestCase):
    def setUp(self):
        loader=patch('pico2d.load_image',return_value=Mock());loader.start();self.addCleanup(loader.stop)
        self.g=GameSession(SubstationStage);self.g.start_game();self.g.update(0)
        self.p,self.s=self.g.player,self.g.stage

    def at(self,pos):
        self.p.x,self.p.feet_y=pos;self.p.motion.on_ground=True;self.p.motion.velocity_y=0

    def kill(self,index):
        e=self.g.enemies[index]
        if e.kind=='guardian':e.awake=True
        e.take_damage(amount=e.max_health)
        self.s.update_combat_seals(self.g.enemies)

    def interact(self,pos):
        self.at(pos);self.s.interact(self.p)

    def energize(self):
        self.kill(0);self.kill(2);self.interact(self.s.breaker_positions[0])
        self.kill(7);self.interact(self.s.breaker_positions[1]);self.s.update(.6)

    def flash(self,pos=None,face=1):
        self.at(pos or (3488,96));self.p.face_dir=face
        tap(self.p,pico2d.SDLK_q);update_world(0,self.p,self.g.enemies,self.s,self.g.records)
        for _ in range(105):update_world(1/120,self.p,self.g.enemies,self.s,self.g.records)

    def throw(self,face=1):
        self.at((3488,96));self.p.face_dir=face;self.p.weapon='ring'
        event=pico2d.Event(pico2d.SDL_KEYDOWN);event.key=pico2d.SDLK_w;self.p.handle_event(event)
        update_world(1/120,self.p,self.g.enemies,self.s,self.g.records)
        event=pico2d.Event(pico2d.SDL_KEYUP);event.key=pico2d.SDLK_w;self.p.handle_event(event)
        for _ in range(300):update_world(1/120,self.p,self.g.enemies,self.s,self.g.records)

    def test_running_to_breaker_cannot_skip_marked_combat(self):
        self.interact(self.s.breaker_positions[0]);self.assertFalse(self.s.breakers[0])
        self.kill(0);self.interact(self.s.breaker_positions[0]);self.assertFalse(self.s.breakers[0])
        self.kill(2);self.interact(self.s.breaker_positions[0]);self.assertTrue(self.s.breakers[0])
        self.interact(self.s.breaker_positions[1]);self.assertFalse(self.s.breakers[1])
        self.kill(7);self.interact(self.s.breaker_positions[1]);self.assertTrue(self.s.both_breakers)

    def test_upper_guard_cannot_dissolve_at_breaker_before_a_real_kill(self):
        e=self.g.enemies[7];e.motion.x=2740
        update_world(0,self.p,self.g.enemies,self.s,self.g.records)
        self.assertTrue(e.alive)
        self.assertFalse(self.s.guard_complete('upper'))

    def test_each_breaker_lights_and_seals_only_its_finished_encounters(self):
        self.kill(0);self.kill(2);self.interact(self.s.breaker_positions[0])
        update_world(0,self.p,self.g.enemies,self.s,self.g.records)
        self.assertTrue(all(p.state=='SEALED' for p in self.s.respawns.points[:5]))
        self.assertTrue(all(p.state!='SEALED' for p in self.s.respawns.points[5:]))
        self.kill(7);self.interact(self.s.breaker_positions[1])
        update_world(0,self.p,self.g.enemies,self.s,self.g.records)
        self.assertTrue(all(p.state=='SEALED' for p in self.s.respawns.points[:8]))
        self.assertTrue(all(p.state!='SEALED' for p in self.s.respawns.points[8:]))
        field=build_field(self.s,self.p,0,width=3840)
        self.assertEqual(field.sample(640,180),0)
        self.assertEqual(field.sample(2300,330),0)
        self.assertGreater(field.sample(3500,180),0)

    def test_items_and_charger_are_supported_by_real_platforms(self):
        targets=[(b.x,b.feet_y) for b in self.s.supply_boxes]+[self.s.charger_position,self.s.seal_position]
        for x,y in targets:
            self.assertTrue(any(f.left+12<=x<=f.right-12 and f.top==y for f in self.s.base_solids),(x,y))
        self.s.breakers[0]=True;self.p.battery=0;self.interact(self.s.charger_position)
        self.assertEqual(self.p.battery,self.p.max_battery)

    def test_fallen_player_is_guided_to_ground_call_panel_when_lift_is_upstairs(self):
        self.s.breakers[0]=True;self.s.lift.y=self.s.lift.target_y=288
        self.at((2300,96))
        self.assertEqual(self.s.navigation_target(self.p)[:2],self.s.call_positions[0])
        self.interact(self.s.call_positions[0]);self.s.update(1.5)
        self.assertEqual(self.s.navigation_target(self.p)[:2],(1792,96))

    def test_battery_before_core_is_not_wasted_at_full_or_duplicated(self):
        x,y=self.s.battery_pack_position;self.at((x,y-16))
        self.s.collect_pickups(self.p);self.assertFalse(self.s.battery_pack_collected)
        self.p.battery=10;self.s.collect_pickups(self.p)
        self.assertEqual(self.p.battery,60)
        self.s.collect_pickups(self.p);self.assertEqual(self.p.battery,60)

    def test_empty_battery_can_walk_back_from_core_to_lower_service_bay(self):
        self.energize();m=Motion(3360,96)
        def move(target):
            direction=1 if target>m.x else -1
            for _ in range(4500):
                if direction*(target-m.x)<=1:break
                m.step(1/120,direction,self.s.solids,self.s.width)
            else:self.fail(('return blocked',m.x,m.feet_y,target))
        def hop(target):
            self.assertTrue(m.jump());move(target)
            for _ in range(120):
                m.step(1/120,0,self.s.solids,self.s.width)
                if m.on_ground:break
        hop(3288);move(self.s.charger_position[0])
        self.assertEqual(m.feet_y,96)
        self.p.battery=0;self.interact((m.x,m.feet_y))
        self.assertEqual(self.p.battery,self.p.max_battery)

    def test_upper_breaker_has_forward_descent_without_lift_backtrack(self):
        self.energize();m=Motion(2816,288)
        for _ in range(800):m.step(1/120,1 if m.x<3200 else 0,self.s.solids,self.s.width)
        self.assertEqual(m.feet_y,96);self.assertGreater(m.x,3190)
        self.assertEqual([f.top for f in self.s.descending_steps],[240,192,144])

    def test_core_requires_both_breakers_and_core_guard_before_halo(self):
        self.p.invulnerability=100
        self.throw();self.assertFalse(self.s.core_cut)
        self.energize();self.throw();self.assertFalse(self.s.core_cut)
        self.kill(8);self.throw();self.assertTrue(self.s.core_cut)
        self.assertEqual(self.s.core_state,'WEAKENED')

    def test_q_never_cuts_core_and_halo_must_really_fly_into_it(self):
        self.energize();self.kill(8);self.p.invulnerability=100
        self.flash();self.flash();self.assertFalse(self.s.core_cut)
        self.throw(face=-1);self.assertFalse(self.s.core_cut)
        self.throw();self.assertTrue(self.s.core_cut)

    def test_final_terminal_cannot_skip_weakening_and_ending_freezes_world(self):
        self.energize();self.kill(8);self.p.invulnerability=100
        self.interact(self.s.seal_position);self.assertFalse(self.s.sealed)
        self.throw()
        self.assertEqual(self.s.core_state,'WEAKENED');self.assertEqual(self.p.battery,90)
        self.interact(self.s.seal_position);self.assertTrue(self.s.sealed)
        self.assertFalse(self.s.completed)
        self.g.update(2.01);self.assertEqual(self.g.state,'ENDING')
        self.assertTrue(all(p.state=='SEALED' for p in self.s.respawns.points))
        old=self.s.capture_state();self.g.update(5);self.assertEqual(self.s.capture_state(),old)
        tap(self.g,pico2d.SDLK_SPACE)
        tap(self.g,pico2d.SDLK_e)
        self.assertEqual(self.g.state,'PLAY');self.assertFalse(self.g.stage.sealed)

    def test_death_preserves_guard_records_breakers_and_core_cut_but_restart_resets(self):
        self.energize();self.kill(8);self.p.invulnerability=100
        self.throw();self.g.records.remember(self.p,self.s)
        self.g.records.restore_after_death(self.p,self.s);restore_enemies(self.g.enemies,self.s)
        self.assertTrue(self.s.core_cut);self.assertTrue(self.s.guard_complete('core'))
        self.assertTrue(self.s.both_breakers);self.assertEqual(self.s.lift.y,96)
        self.assertEqual(self.p.battery,90)
        self.g.restart_stage()
        self.assertFalse(self.s.core_cut);self.assertFalse(any(self.s.breakers))
        self.assertFalse(self.s.defeated_guards)
