import unittest
from unittest.mock import Mock,patch
import pico2d
from player import Player
from brute import Brute
from physics import Solid
from power_strike import attack_box
from tests.test_air_attack import key,tap
from session import GameSession
from substation import SubstationStage
from world import update_world


class PowerStrikeTests(unittest.TestCase):
    def setUp(self):
        loader=patch('pico2d.load_image',return_value=Mock());loader.start();self.addCleanup(loader.stop)
        self.p=Player(400,96);self.p.motion.on_ground=True

    def tick(self,seconds,fps=120):
        steps=round(seconds*fps)
        for _ in range(steps):self.p.update(1/fps,3840)

    def charge(self,seconds=.6):
        key(self.p,pico2d.SDLK_d);self.tick(seconds)

    def release(self):
        key(self.p,pico2d.SDLK_d,False);self.p.update(0,3840)

    def test_charge_and_release_are_frame_rate_independent_and_free(self):
        for fps in (30,60,120):
            self.p=Player(400,96);self.p.motion.on_ground=True;self.p.battery=0
            key(self.p,pico2d.SDLK_d);self.tick(.6,fps);self.release()
            self.assertEqual(self.p.attack_kind,'heavy');self.assertTrue(self.p.is_attacking)
            self.assertEqual(self.p.battery,0);self.assertEqual(self.p.heavy_cooldown,2)

    def test_short_release_cancels_without_attack_or_cost(self):
        self.charge(.4);self.release()
        self.assertFalse(self.p.is_attacking);self.assertIsNone(self.p.heavy_charge)
        self.assertEqual((self.p.battery,self.p.heavy_cooldown),(100,0))

    def test_movement_and_turning_are_locked_but_not_invulnerable(self):
        self.p.face_dir=-1;self.charge(.2);key(self.p,pico2d.SDLK_RIGHT);self.tick(.3)
        self.assertEqual((self.p.x,self.p.face_dir),(400,-1))
        self.assertTrue(self.p.take_damage());self.assertIsNone(self.p.heavy_charge)
        self.release();self.assertFalse(self.p.is_attacking)

    def test_other_actions_cancel_charge_and_no_delayed_release(self):
        for code in (pico2d.SDLK_SPACE,pico2d.SDLK_q,pico2d.SDLK_r,pico2d.SDLK_e,
                     pico2d.SDLK_a,pico2d.SDLK_f,pico2d.SDLK_w):
            self.p=Player(400,96);self.p.motion.on_ground=True
            self.charge();tap(self.p,code);self.p.update(0,3840)
            self.assertIsNone(self.p.heavy_charge,code);self.release()
            self.assertNotEqual(self.p.attack_kind,'heavy',code)

    def test_pause_or_focus_clear_cancels_ready_charge(self):
        self.charge();self.p.clear_input();self.release()
        self.assertIsNone(self.p.heavy_charge);self.assertFalse(self.p.is_attacking)

    def test_airborne_and_ring_cannot_charge(self):
        for ring in (False,True):
            self.p=Player(400,96);self.p.motion.on_ground=ring
            if ring:self.p.weapon='ring'
            key(self.p,pico2d.SDLK_d);self.p.update(0,3840)
            self.assertIsNone(self.p.heavy_charge)

    def test_cooldown_prevents_repeated_strong_attacks(self):
        self.charge();self.release();self.tick(.92)
        self.charge(.6);self.release()
        self.assertFalse(self.p.is_attacking);self.assertGreater(self.p.heavy_cooldown,0)

    def test_one_nearest_same_floor_target_per_swing(self):
        self.charge();self.release();self.tick(.2)
        targets=[('upper',(420,160,460,240)),('near',(450,96,480,180)),('far',(490,96,520,180))]
        self.assertEqual(self.p.get_attack_targets(targets),['near'])
        self.assertEqual(self.p.get_attack_targets(targets),[])

    def test_wall_and_ceiling_limit_both_directions(self):
        self.assertEqual(attack_box(400,96,1,[Solid(460,96,480,220)])[2],460)
        self.assertEqual(attack_box(400,96,-1,[Solid(320,96,340,220)])[0],340)
        self.assertEqual(attack_box(400,96,1,[Solid(410,180,550,240)])[3],180)

    def test_breaks_front_armor_and_opens_normal_followup_window(self):
        e=Brute(500,96);e.face_dir=-1;e._enter('CHASE')
        self.assertFalse(e.receive_weapon(1,(480,150)))
        self.assertTrue(e.receive_weapon(1,(480,150),'breaker'))
        self.assertEqual(e.health,70);self.assertEqual(e.armor_open_remaining,1.6)
        self.assertGreaterEqual(e.stun_remaining,.8);self.assertFalse(e.guarding)
        self.assertTrue(e.receive_weapon(1,(480,150)));self.assertEqual(e.health,35)
        e.armor_open_remaining=0;e._enter('CHASE');self.assertTrue(e.guarding)
        self.assertFalse(e.receive_weapon(1,(480,150)))
        e.reset();self.assertEqual(e.armor_open_remaining,0)

    def test_world_keeps_running_while_charging_and_registers_real_hit(self):
        game=GameSession(SubstationStage);game.start_game();self.p=game.player
        e=game.enemies[0];game.enemies=[e]
        self.p.x=440;self.p.motion.on_ground=True;self.p.battery=0
        e.motion.x=540;e.face_dir=-1;e._enter('RECOVER')
        key(self.p,pico2d.SDLK_d)
        for _ in range(72):update_world(1/120,self.p,game.enemies,game.stage)
        self.assertTrue(self.p.heavy_charge.ready)
        self.assertGreater(e.state_time,0)
        key(self.p,pico2d.SDLK_d,False)
        for _ in range(25):update_world(1/120,self.p,game.enemies,game.stage)
        self.assertEqual(e.health,70);self.assertGreater(e.armor_open_remaining,0)
        self.assertEqual(self.p.battery,0)

    def test_left_swing_keeps_direction_and_hits_left_only(self):
        self.p.face_dir=-1;self.charge();self.release();self.tick(.2)
        self.assertEqual(self.p.face_dir,-1)
        self.assertEqual(self.p.get_attack_targets([('right',(450,96,480,180)),('left',(320,96,350,180))]),['left'])
