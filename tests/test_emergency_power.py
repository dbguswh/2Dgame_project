import unittest
from unittest.mock import Mock,patch
from session import GameSession
from substation import SubstationStage


class EmergencyPowerTests(unittest.TestCase):
    def setUp(self):
        loader=patch('pico2d.load_image',return_value=Mock());loader.start();self.addCleanup(loader.stop)
        self.g=GameSession(SubstationStage);self.g.start_game()
        self.p,self.s=self.g.player,self.g.stage
        self.p.x,self.p.feet_y=self.s.emergency_position;self.p.motion.on_ground=True

    def expose(self):
        self.s.breakers=[True,True]
        self.s.defeated_guards.update(self.s.guard_groups['core'])

    def test_locked_before_core_exposed(self):
        self.p.battery=0;self.s.interact(self.p)
        self.assertEqual(self.p.battery,0);self.assertFalse(self.s.emergency_used)

    def test_replenishes_only_missing_core_energy_once(self):
        self.expose();self.p.battery=17;self.p.health=1
        self.s.interact(self.p)
        self.assertEqual((self.p.battery,self.p.health),(40,1));self.assertTrue(self.s.emergency_used)
        self.p.battery=0;self.s.interact(self.p)
        self.assertEqual(self.p.battery,0)

    def test_one_remaining_hit_receives_only_twenty(self):
        self.expose();self.s.core_hits=1;self.p.battery=0;self.s.interact(self.p)
        self.assertEqual(self.p.battery,20)

    def test_sufficient_energy_is_never_reduced_or_consumed(self):
        self.expose()
        for value in (40,70,100):
            self.p.battery=value;self.s.interact(self.p)
            self.assertEqual(self.p.battery,value);self.assertFalse(self.s.emergency_used)

    def test_weakened_core_does_not_consume_emergency(self):
        self.expose();self.s.core_hits=2;self.p.battery=0;self.s.interact(self.p)
        self.assertEqual(self.p.battery,0);self.assertFalse(self.s.emergency_used)

    def test_death_keeps_usage_and_battery_but_restart_resets(self):
        self.expose();self.p.battery=0;self.s.interact(self.p);self.p.battery=20
        self.g.records.remember(self.p,self.s);self.g.records.restore_after_death(self.p,self.s)
        self.assertTrue(self.s.emergency_used);self.assertEqual(self.p.battery,20)
        self.g.restart_stage();self.assertFalse(self.s.emergency_used);self.assertEqual(self.p.battery,100)

    def test_low_energy_guidance_switches_to_entry_after_usage(self):
        self.expose();self.p.battery=0;self.s.before_update(self.p)
        self.assertEqual(self.s.navigation_target(self.p)[:2],self.s.emergency_position)
        self.s.interact(self.p);self.p.battery=0;self.s.before_update(self.p)
        self.assertEqual(self.s.navigation_target(self.p)[:2],self.s.charger_position)
