import unittest
from unittest.mock import Mock,patch
import pico2d

from player import Player,SPIN_RECOVERY
from physics import Solid
from enemy import Shade
from brute import Brute
from stage import Stage
from world import update_world
from sword_motion import TURN
from tests.test_ground_combo import tap,key


class SpinFinisherTests(unittest.TestCase):
    def setUp(self):
        loader=patch('pico2d.load_image',return_value=Mock())
        loader.start();self.addCleanup(loader.stop)
        self.p=Player(400,96)

    def tick(self,seconds):
        for _ in range(round(seconds*200)):self.p.update(.005,960)

    def combo(self):
        tap(self.p);self.p.update(0,960)
        self.tick(.2);tap(self.p);self.p.update(0,960)
        self.tick(.36)  # 2타의 타격 구간에서 새 입력으로 마무리 예약
        self.assertEqual(self.p.attack_stage,2)
        tap(self.p);self.p.update(0,960)
        self.assertTrue(self.p.combo_queued)
        self.tick(.25)
        self.assertEqual(self.p.attack_stage,3)

    def test_three_w_presses_chain_and_stay_in_place(self):
        self.combo()
        key(self.p,pico2d.SDLK_LEFT)
        tap(self.p,pico2d.SDLK_SPACE)
        self.tick(.1)
        self.assertEqual((self.p.x,self.p.feet_y,self.p.face_dir),(400,96,1))
        self.assertEqual(self.p.battery,100)
        self.assertIsNone(self.p.finisher_motion)
        self.assertEqual(self.p.attack_id,3)
        self.assertEqual(self.p.health,3)

    def test_finisher_has_recovery_and_cannot_chain_or_auto_repeat(self):
        self.combo();self.tick(.75)
        self.assertFalse(self.p.is_attacking)
        self.assertGreater(self.p.attack_cooldown,SPIN_RECOVERY-.04)
        key(self.p,pico2d.SDLK_w);self.p.update(0,960)
        self.tick(.7)
        self.assertEqual(self.p.attack_id,3)
        key(self.p,pico2d.SDLK_w,False);tap(self.p);self.p.update(0,960)
        self.assertEqual((self.p.attack_id,self.p.attack_stage),(4,1))

    def test_path_hits_multiple_targets_once_but_other_side_and_floor_are_safe(self):
        tap(self.p,pico2d.SDLK_s)
        targets=[('behind',(330,96,354,184)),('near',(438,96,462,184)),
                 ('far',(474,96,498,184)),('other-floor',(450,144,474,232))]
        hits=[]
        for _ in range(100):
            self.p.update(.01,960)
            hits.extend(self.p.get_attack_targets(targets))
        self.assertEqual(hits,['near','far'])

    def test_walls_and_ceiling_clip_finisher_in_both_directions(self):
        solids=[Solid(0,0,960,96),Solid(440,96,460,250),Solid(340,96,360,250),Solid(360,170,440,190)]
        for direction in (1,-1):
            self.p=Player(400,96);self.p.face_dir=self.p.combo_direction=direction
            tap(self.p,pico2d.SDLK_s)
            for _ in range(16):self.p.update(.01,960,solids)
            left,bottom,right,top=self.p.get_attack_box()
            self.assertEqual((bottom,top),(108,170))
            self.assertEqual(right if direction>0 else left,440 if direction>0 else 360)
            targets=[('right-wall',(465,96,489,184)),('left-wall',(315,96,339,184)),
                     ('above-ceiling',(391,180,409,260))]
            self.assertEqual(self.p.get_attack_targets(targets),[])

    def test_windup_linger_and_damage_cancel_cannot_deal_damage(self):
        tap(self.p,pico2d.SDLK_s);self.tick(.015)
        self.assertIsNone(self.p.get_attack_box())
        self.tick(.07);self.assertIsNotNone(self.p.get_attack_box())
        self.p.take_damage()
        self.assertIsNone(self.p.get_attack_box())
        self.assertEqual(self.p.health,2)

    def test_world_applies_damage_once_per_target_across_both_passes(self):
        s=Stage()
        s.solids=[Solid(0,0,960,96)]
        enemies=[Shade(x,96,identity=str(x),combat_bounds=(0,960)) for x in (450,490)]
        for enemy in enemies:enemy.update=Mock()
        tap(self.p,pico2d.SDLK_s)
        update_world(0,self.p,enemies,s)
        for _ in range(3):update_world(.01,self.p,enemies,s)
        self.assertGreater(self.p.x,410)
        for _ in range(48):
            update_world(.01,self.p,enemies,s)
            self.assertEqual(self.p.hit_pause.remaining,0)
        self.assertEqual([e.health for e in enemies],[65,65])
        self.assertAlmostEqual(self.p.x,400)
        self.assertFalse(self.p.is_attacking)

    def test_guard_blocks_outbound_then_accepts_a_strike_from_behind(self):
        s=Stage();s.solids=[Solid(0,0,960,96)]
        enemy=Brute(470,96,identity='guard',combat_bounds=(0,960));enemy.face_dir=-1
        enemy.update=Mock()  # Keep the guard facing the original threat throughout the swing.
        tap(self.p,pico2d.SDLK_s)
        for _ in range(round(TURN*100)+1):update_world(.01,self.p,[enemy],s)
        self.assertEqual(enemy.health,140)
        self.assertGreater(self.p.x,enemy.x)
        for _ in range(68):update_world(.01,self.p,[enemy],s)
        self.assertEqual(enemy.health,105)
        self.assertEqual(enemy.knockback_direction,-1)

    def test_new_sprite_pose_mirrors_and_keeps_body_anchored(self):
        tap(self.p,pico2d.SDLK_s);self.p.update(0,960);self.p.attack_elapsed=.25
        body=self.p.get_bb()
        for direction in (1,-1):
            self.p.face_dir=direction;self.p.draw(100)
            args=self.p.dash_attack_image.clip_composite_draw.call_args.args
            self.assertEqual(args[5],'h' if direction<0 else '')
            self.assertEqual(self.p.get_bb(),body)
