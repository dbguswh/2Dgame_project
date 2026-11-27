import unittest
from unittest.mock import Mock,patch
import pico2d
from hospital import HospitalStage
from session import GameSession
from player import Player
from enemy import Shade
from progress import ProgressRecords
from world import update_world,restore_enemies
from lighting import PortableLight
from inventory import MEDKIT,LIGHT_BOMB
from physics import Motion
from projectiles import ShadowBolt
from tests.test_management import tap


class HospitalBlackoutTests(unittest.TestCase):
    def setUp(self):
        loader=patch('pico2d.load_image',return_value=Mock())
        loader.start();self.addCleanup(loader.stop)
        self.s=HospitalStage()
        self.p=Player(*self.s.start)

    def at(self,pos):
        self.p.x,self.p.feet_y=pos
        self.p.motion.on_ground=True

    def take(self,key):
        x,y=self.s.part_positions[key]
        self.at((x,y-16))
        self.s.room_cleared[key]=True;self.s.circuit=key
        if key=='A':self.s.ward.activated=True;self.s.ward.guard_cleared=True
        self.s.interact(self.p)

    def actors(self):
        enemies=[Shade(e.x,e.feet_y,identity=e.identity,combat_bounds=e.bounds,can_shoot=e.ranged)
                 for e in self.s.enemy_placements]
        restore_enemies(enemies,self.s)
        return enemies

    def test_take_return_install_in_a_then_b_order_lights_only_repaired_branch(self):
        for first,second in (('A','B'),):
            self.s=HospitalStage();self.p=Player(*self.s.start)
            self.take(first);self.s.update(.55)
            self.assertIsNone(self.s.powered_circuit)
            self.assertTrue(self.s.doors[first].is_open)
            self.assertEqual(self.p.checkpoint_position,self.s.return_checkpoints[first])
            self.assertTrue(all(p.state=='WARNING' for p in self.s.corridor_points(first)))
            self.at(self.s.start);self.s.collect_pickups(self.p)
            self.at(self.s.fixture_position);self.s.interact(self.p)
            self.assertTrue(self.s.installed[first]);self.assertFalse(self.s.installed[second])
            self.assertEqual(self.s.powered_circuit,second)
            self.assertFalse(self.s.fixture_powered)
            self.assertTrue(all(p.state=='SEALED' for p in self.s.corridor_points(first)))
            self.take(second);self.at(self.s.start);self.s.collect_pickups(self.p)
            self.at(self.s.fixture_position);self.s.interact(self.p)
            self.assertTrue(self.s.fixture_powered)

    def test_four_second_outage_warning_spawns_only_corridor_guards_at_all_frame_rates(self):
        for fps in (30,60,120):
            self.s=HospitalStage();self.p=Player(*self.s.start)
            enemies=self.actors()
            update_world(0,self.p,enemies,self.s)
            self.take('A')
            self.at(self.s.start)
            for _ in range(fps*4-1):update_world(1/fps,self.p,enemies,self.s)
            self.assertFalse(enemies[2].alive)
            update_world(1/fps+.0001,self.p,enemies,self.s)
            self.assertTrue(enemies[2].alive)
            self.assertEqual([p.generation for p in self.s.respawns.points],[0,0,1,0,0,0,0,0,0,0,0])
            self.assertEqual(self.p.health,3)

    def test_r_can_hold_one_return_spawn_without_powering_door_or_corridor(self):
        enemies=self.actors()
        update_world(0,self.p,enemies,self.s)
        self.take('A');self.at(self.s.start)
        self.p.light=PortableLight(1248,120,self.s.light_regions[1])
        for _ in range(481):update_world(1/120,self.p,enemies,self.s)
        self.assertFalse(enemies[2].alive)
        self.assertTrue(enemies[3].alive)
        self.assertIsNone(self.s.powered_circuit)
        self.assertTrue(self.s.doors['A'].is_open)

    def test_death_keeps_part_and_outage_but_does_not_extract_player_to_hub(self):
        records=ProgressRecords(self.p,self.s)
        self.take('A');self.s.update(.2)
        self.p.battery=0
        records.remember(self.p,self.s)
        records.restore_after_death(self.p,self.s)
        self.assertEqual((self.p.x,self.p.feet_y),self.s.return_checkpoints['A'])
        self.assertNotEqual((self.p.x,self.p.feet_y),self.s.start)
        self.assertTrue(self.s.parts['A'])
        self.assertFalse(self.s.returned['A'])
        self.assertIsNone(self.s.powered_circuit)
        self.assertEqual(self.p.battery,0)
        self.assertTrue(self.s.doors['A'].is_open)
        self.at(self.s.latch_positions['A']);self.s.interact(self.p);self.s.update(.55)
        records.remember(self.p,self.s)
        records.restore_after_death(self.p,self.s)
        self.assertTrue(self.s.doors['A'].is_open)
        records.restore_entry(self.p,self.s)
        self.assertEqual(self.s.powered_circuit,'A')
        self.assertFalse(any(self.s.parts.values()) or any(self.s.returned.values()) or any(self.s.return_open.values()))
        self.assertEqual(self.p.battery,100)

    def test_return_supplies_unlock_after_module_and_never_duplicate(self):
        med=next(b for b in self.s.supply_boxes if b.item==MEDKIT)
        bomb=next(b for b in self.s.supply_boxes if b.item==LIGHT_BOMB)
        self.at((bomb.x,bomb.feet_y))
        self.assertEqual(self.s.interaction_prompt(self.p)[2], 'B 전원 모듈 회수 후 개방')
        self.s.interact(self.p)
        self.assertFalse(bomb.opened)
        self.s.parts['B']=True
        self.assertEqual(self.s.interaction_prompt(self.p)[2], 'E: 광탄 보급함')
        for box in (med,bomb):
            self.at((box.x,box.feet_y));self.s.interact(self.p)
            self.assertTrue(box.opened);self.s.update(.3);self.s.collect_pickups(self.p)
        self.assertEqual(self.p.medkits,1)
        self.assertEqual(self.p.inventory.counts[LIGHT_BOMB],1)
        records=ProgressRecords(self.p,self.s)
        self.p.health=2;self.p.use_selected_item(MEDKIT)
        records.remember(self.p,self.s);records.restore_after_death(self.p,self.s)
        self.assertEqual(self.p.medkits,0)
        self.at((med.x,med.feet_y));self.s.interact(self.p);self.s.update(1);self.s.collect_pickups(self.p)
        self.assertEqual(self.p.medkits,0);self.assertTrue(med.claimed and bomb.claimed)

    def test_pause_freezes_outage_countdown_and_all_return_state(self):
        g=GameSession(HospitalStage);g.start_game();g.update(0)
        self.s,self.p=g.stage,g.player
        self.take('A')
        tap(g,pico2d.SDLK_ESCAPE)
        old=self.s.capture_state()
        counts=[(p.state,p.warning_elapsed) for p in self.s.respawns.points]
        g.update(5)
        self.assertEqual(self.s.capture_state(),old)
        self.assertEqual([(p.state,p.warning_elapsed) for p in self.s.respawns.points],counts)
        g.restart_stage()
        self.assertEqual(self.s.powered_circuit,'A')
        self.assertTrue(all(p.warning_duration==1 for p in self.s.respawns.points))

    def test_b_entry_cover_blocks_bolts_and_is_jumpable(self):
        m=Motion(2112,96);m.jump()
        for _ in range(80):m.step(1/120,1 if m.x<2176 else 0,self.s.solids,self.s.width)
        self.assertEqual(m.feet_y,144)
        self.at((2096,96))
        bolt=ShadowBolt.aimed((2288,132),(2096,132))
        bolt.update(1,self.s.solids,self.p)
        self.assertFalse(bolt.consume_hit());self.assertFalse(bolt.active)

    def test_a_descent_reaches_central_installation_without_extra_switch(self):
        self.take('A');self.s.update(.55)
        m=Motion(608,288)
        for _ in range(1100):
            m.step(1/120,1 if m.x<1432 else 0,self.s.solids,self.s.width)
        self.assertEqual(m.feet_y,96);self.assertGreater(m.x,1400)
        self.at((m.x,m.feet_y));self.s.collect_pickups(self.p)
        self.assertTrue(self.s.returned['A'])
        self.at(self.s.fixture_position);self.s.interact(self.p)
        self.assertTrue(self.s.installed['A'])
