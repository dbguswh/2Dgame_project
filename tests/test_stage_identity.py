import unittest
from unittest.mock import Mock,patch
from dataclasses import replace
from residential import ResidentialStage
from hospital import HospitalStage
from stage import Stage
from player import Player
from enemy import Shade,RECOVER_TIME
from brute import Brute
from wraith import Wraith
from projectiles import ShadowBolt
from core_guardian import CoreGuardian
from physics import Solid
from guardian_wave import GroundWave


class StageIdentityTests(unittest.TestCase):
    def setUp(self):
        loader=patch('pico2d.load_image',return_value=Mock());loader.start();self.addCleanup(loader.stop)

    def test_roof_shooting_is_behind_real_cover_and_workshop_has_more_fighting_room(self):
        s=ResidentialStage();r=s.enemy_placements[2];w=s.enemy_placements[4]
        self.assertTrue(r.ranged);self.assertLess(w.x,s.roof_cover.left);self.assertGreater(r.x,s.roof_cover.right)
        self.assertEqual(s.upper_walkways[1].right-s.upper_walkways[1].left,288)
        p=Player(1328,288);bolt=ShadowBolt.aimed((1600,332),(1328,332))
        for _ in range(120):bolt.update(1/120,s.solids,p)
        self.assertFalse(bolt.active);self.assertFalse(bolt.consume_hit())

    def test_residential_wraith_has_a_low_long_counter_window_but_hospital_keeps_original(self):
        for stage,duration in ((ResidentialStage(),1.8),(HospitalStage(),1.2)):
            w=Wraith(1328,288,combat_bounds=(1248,1744));p=Player(1700,288)
            w._enter('RECOVER');w.motion.feet_y=340
            for _ in range(150):w.update(1/120,p,stage)
            if duration==1.8:
                self.assertEqual(w.state,'RECOVER');self.assertLess(w.feet_y,310)
            else:self.assertNotEqual(w.state,'RECOVER')

    def test_hospital_a_is_close_combat_b_is_a_shared_three_type_battle(self):
        s=HospitalStage();a=s.enemy_placements[1];b=[s.enemy_placements[i] for i in (6,7,9)]
        self.assertFalse(a.ranged)
        self.assertEqual({e.kind for e in b},{'shade','wraith'})
        self.assertTrue(any(e.ranged for e in b))
        for e in b:self.assertEqual(e.feet_y,288)
        self.assertGreaterEqual(min(e.bounds[1] for e in b),max(e.bounds[0] for e in b))
        p=Player(2544,288);bolt=ShadowBolt.aimed((2784,332),(2544,332))
        for _ in range(150):bolt.update(1/120,s.solids,p)
        self.assertFalse(bolt.active);self.assertFalse(bolt.consume_hit())

    def test_brute_recovery_is_a_longer_real_guard_open_window(self):
        s=Stage();p=Player(450,96);b=Brute(500,96,combat_bounds=(288,768))
        b._enter('RECOVER');b.update(RECOVER_TIME+.01,p,s)
        self.assertEqual(b.state,'RECOVER');self.assertFalse(b.guarding)
        b.update(1.25-RECOVER_TIME,p,s)
        self.assertEqual(b.state,'CHASE');self.assertTrue(b.guarding)

    def test_boss_telegraph_and_actual_slam_use_same_wall_clipped_box(self):
        b=CoreGuardian(3400,96,combat_bounds=(3200,3808));b.awake=True;b.face_dir=1
        b.solids=[Solid(3480,96,3500,300)];b._enter('SLAM_WINDUP');expected=b.slam_box()
        b._enter('BOSS_SLAM');b.strike_hit=False
        self.assertEqual(expected,b.get_attack_box());self.assertLessEqual(expected[2],3480)
        b.mark_attack_contact();self.assertIsNone(b.get_attack_box())

    def test_wave_visual_fade_does_not_create_more_hits_and_finishes(self):
        p=Player(3300,96);w=GroundWave(3280,96,1)
        w.update(.02,[],p);self.assertFalse(w.active);self.assertGreater(w.fade,0)
        self.assertTrue(w.consume_hit());self.assertFalse(w.consume_hit())
        w.update(.2,[],p);self.assertEqual(w.fade,0);self.assertFalse(w.consume_hit())
