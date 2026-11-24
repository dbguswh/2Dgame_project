import unittest
from unittest.mock import Mock,patch
from hospital import HospitalStage
from session import GameSession
from world import update_world,restore_enemies
from visibility import build_field


class HospitalBranchRepairTests(unittest.TestCase):
    def setUp(self):
        loader=patch('pico2d.load_image',return_value=Mock())
        loader.start();self.addCleanup(loader.stop)
        self.g=GameSession(HospitalStage);self.g.start_game();self.g.update(0)
        self.s,self.p=self.g.stage,self.g.player

    def at(self,position):
        self.p.x,self.p.feet_y=position
        self.p.motion.velocity_y=0;self.p.motion.on_ground=True

    def recover(self,key):
        if key=='A':self.s.ward.activated=True;self.s.ward.guard_cleared=True
        self.s.circuit=key;self.s.room_cleared[key]=True;self.s.update(.6)
        x,y=self.s.part_positions[key];self.at((x,y-16));self.s.interact(self.p)

    def test_lit_entry_corridor_does_not_show_a_newly_dissolving_enemy(self):
        self.assertEqual(self.g.enemies[2].state,'DEAD')
        self.assertFalse(self.g.enemies[2].alive)

    def install(self):
        self.at(self.s.start);self.s.collect_pickups(self.p)
        self.at(self.s.fixture_position);self.s.interact(self.p)
        update_world(0,self.p,self.g.enemies,self.s,self.g.records)

    def test_first_install_reveals_only_its_wing_and_seals_only_its_spawns(self):
        for key in ('A',):
            with self.subTest(first=key):
                if key=='B':
                    self.g=GameSession(HospitalStage);self.g.start_game();self.g.update(0)
                    self.s,self.p=self.g.stage,self.g.player
                self.recover(key);self.install()
                other='B' if key=='A' else 'A'
                self.assertTrue(self.s.installed[key]);self.assertFalse(self.s.installed[other])
                self.assertEqual(self.s.circuit,other)
                field=build_field(self.s,self.p,0,width=2880)
                own_x,other_x=(320,2600) if key=='A' else (2600,320)
                self.assertEqual(field.sample(own_x,300),0)
                self.assertGreater(field.sample(other_x,300),0)
                for point in self.s.respawns.points:
                    if self.s.is_respawn_sealed(point):
                        self.assertEqual(point.state,'SEALED')
                        self.assertFalse(next(e for e in self.g.enemies if e.identity==point.identity).alive)
                    else:self.assertNotEqual(point.state,'SEALED')

    def test_repaired_wing_never_respawns_even_after_death_but_restart_resets_it(self):
        self.recover('A');self.install()
        for _ in range(900):self.s.respawns.update(1/60,self.p,self.g.enemies,sealed=self.s.is_respawn_sealed)
        self.g.records.restore_after_death(self.p,self.s);restore_enemies(self.g.enemies,self.s)
        for point in self.s.respawns.points:
            if point.x<1344:self.assertEqual(point.state,'SEALED')
        self.assertTrue(self.s.installed['A'])
        self.g.restart_stage()
        self.assertFalse(any(self.g.stage.installed.values()))
        self.assertTrue(self.g.enemies[0].alive)

    def test_carrying_part_cannot_switch_or_take_second_and_central_arrival_is_not_install(self):
        self.recover('A')
        self.at(self.s.terminal_position);self.s.interact(self.p)
        self.assertEqual(self.s.circuit,'A')
        self.s.circuit='B';self.s.room_cleared['B']=True
        x,y=self.s.part_positions['B'];self.at((x,y-16));self.s.interact(self.p)
        self.assertFalse(self.s.parts['B'])
        self.at(self.s.start);self.s.collect_pickups(self.p)
        self.assertTrue(self.s.returned['A']);self.assertFalse(self.s.installed['A'])
        self.assertFalse(self.s.fixture_powered)

    def test_current_waypoint_changes_from_stairs_to_return_to_remaining_wing_to_exit(self):
        self.assertEqual(self.s.navigation_target(self.p)[:2],self.s.ward.power_position)
        self.recover('A');self.assertEqual(self.s.navigation_target(self.p)[:2],self.s.fixture_position)
        self.at((640,240));self.assertEqual(self.s.navigation_target(self.p)[:2],self.s.fixture_position)
        self.at((1000,96));self.assertEqual(self.s.navigation_target(self.p)[:2],self.s.fixture_position)
        self.install();self.assertEqual(self.s.navigation_target(self.p)[:2],(1792,96))
        self.recover('B');self.install();self.s.update(.6)
        self.assertEqual(self.s.navigation_target(self.p)[:2],self.s.exit_position)
        self.at(self.s.exit_position);self.s.interact(self.p)
        self.assertTrue(self.s.completed);self.assertEqual(self.p.fragments,2)
