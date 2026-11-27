import unittest
from unittest.mock import Mock,patch

import pico2d
from player import Player
from tests.test_ground_combo import key,tap
from sword_motion import BASE_TRAVEL,COOLDOWN,TURN
from physics import Solid


class AcrobatMotionTests(unittest.TestCase):
    def setUp(self):
        loader=patch('pico2d.load_image',return_value=Mock())
        loader.start();self.addCleanup(loader.stop)

    def run_attack(self,p,solids,fps=120):
        tap(p,pico2d.SDLK_s)
        p.update(0,960,solids)
        positions=[]
        for _ in range(fps):
            p.update(1/fps,960,solids)
            positions.append((p.x,p.feet_y))
        return positions

    def test_dash_goes_out_and_returns_to_exact_start_at_all_frame_rates(self):
        for fps in (30,60,120):
            p=Player(400,96)
            positions=self.run_attack(p,[Solid(0,0,960,96)],fps)
            self.assertAlmostEqual(max(x for x,_ in positions),400+BASE_TRAVEL,delta=.01)
            self.assertAlmostEqual(p.x,400,delta=.01)
            self.assertEqual(p.feet_y,96)
            self.assertTrue(p.motion.on_ground)
            self.assertGreater(max(y for _,y in positions),107)
            self.assertLessEqual(max(y for _,y in positions),110.01)

    def test_left_step_is_mirrored(self):
        p=Player(400,96);p.face_dir=p.combo_direction=-1
        positions=self.run_attack(p,[Solid(0,0,960,96)])
        self.assertAlmostEqual(min(x for x,_ in positions),400-BASE_TRAVEL,delta=.01)
        self.assertAlmostEqual(p.x,400,delta=.01)

    def test_ledge_end_uses_standing_slash(self):
        p=Player(430,96)
        positions=self.run_attack(p,[Solid(300,0,450,96)])
        self.assertEqual(set(positions),{(430,96)})
        self.assertAlmostEqual(p.x,430)
        self.assertEqual(p.feet_y,96)

    def test_wall_and_low_ceiling_stop_real_body_without_clipping(self):
        p=Player(400,96)
        positions=self.run_attack(p,[Solid(0,0,960,96),Solid(420,96,440,300)])
        self.assertLessEqual(max(x for x,_ in positions),408.01)
        p=Player(400,96)
        positions=self.run_attack(p,[Solid(0,0,960,96),Solid(350,192,480,208)])
        self.assertLessEqual(max(y for _,y in positions),100.01)
        self.assertEqual(p.feet_y,96)

    def test_distant_enemy_clearance_mirrors_and_stays_within_same_platform(self):
        for direction in (1,-1):
            p=Player(400,96);p.face_dir=p.combo_direction=direction
            tap(p,pico2d.SDLK_s)
            enemy_x=400+direction*210
            target=(enemy_x-24,96,enemy_x+24,184)
            solids=[Solid(250,0,550,96)]
            for _ in range(round(TURN*120)+2):p.update(1/120,960,solids,dash_targets=[target])
            self.assertAlmostEqual(p.x,400+direction*138)

            p=Player(400,96);p.face_dir=p.combo_direction=direction
            tap(p,pico2d.SDLK_s)
            for _ in range(round(TURN*120)+2):p.update(1/120,960,dash_targets=[target])
            edge = p.x-direction*p.motion.width/2
            self.assertGreater((edge-enemy_x)*direction,24)
            for _ in range(90):p.update(1/120,960,dash_targets=[target])
            self.assertAlmostEqual(p.x,400)

    def test_damage_stops_scripted_step_but_gravity_continues(self):
        p=Player(400,96);tap(p,pico2d.SDLK_s)
        for _ in range(30):p.update(1/120,960)
        x=p.x
        self.assertGreater(p.feet_y,96)
        p.take_damage()
        self.assertEqual(p.dash_cooldown,COOLDOWN)
        for _ in range(120):p.update(1/120,960)
        self.assertIsNone(p.finisher_motion)
        self.assertAlmostEqual(p.x,x)
        self.assertEqual(p.feet_y,96)

    def test_airborne_hit_uses_origin_floor_to_exclude_other_floor(self):
        p=Player(400,96);tap(p,pico2d.SDLK_s)
        for _ in range(14):p.update(1/120,960)
        self.assertGreater(p.feet_y,96)
        x=p.x
        self.assertEqual(p.get_attack_targets([('floor',(x+5,96,x+29,184)),
                                               ('upstairs',(x+5,144,x+29,232))]),['floor'])

    def test_s_requires_a_fresh_press_ground_and_sword(self):
        p=Player(400,96)
        p.weapon='ring'
        tap(p,pico2d.SDLK_s);p.update(0,960)
        self.assertIsNone(p.finisher_motion)
        p.weapon='sword';p.motion.jump()
        tap(p,pico2d.SDLK_s);p.update(0,960)
        self.assertIsNone(p.finisher_motion)

        for _ in range(120):p.update(1/120,960)
        key(p,pico2d.SDLK_s);p.update(0,960)
        self.assertEqual(p.attack_kind,'dash')
        for _ in range(480):p.update(1/120,960)
        self.assertFalse(p.is_attacking)
        self.assertEqual(p.dash_cooldown,0)
        self.assertEqual(p.attack_id,1)
        key(p,pico2d.SDLK_s,False);tap(p,pico2d.SDLK_s);p.update(0,960)
        self.assertEqual(p.attack_id,2)
