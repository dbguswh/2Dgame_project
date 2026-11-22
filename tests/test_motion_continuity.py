import unittest
from contextlib import nullcontext
from math import sin,cos
from unittest.mock import Mock,patch
import pico2d
from player import Player
from session import GameSession
from substation import SubstationStage
from context_motion_view import weapon_frame,clear_resources,lantern_position
from halo_view import carried_halo_pose
from halo import Halo
from light_bomb import BombAim
from tests.test_session import key


class MotionContinuityTests(unittest.TestCase):
    def setUp(self):
        clear_resources();self.addCleanup(clear_resources)
        loader=patch('pico2d.load_image',side_effect=lambda path:Mock(asset_path=path))
        loader.start();self.addCleanup(loader.stop)
        for name,value in (('halo_view.draw_halo',Mock()),('halo_view.blended',nullcontext)):
            p=patch(name,value);p.start();self.addCleanup(p.stop)
        self.p=Player(400,96)

    def test_lift_draws_distinct_bracing_frames_with_fixed_foot_anchor(self):
        p=self.p
        for weapon in ('sword','ring'):
            p.weapon=weapon;used=set()
            for facing in (-1,1):
                for kind,elapsed in (('lift',0),('lift',.1),('lift',.23),('lift',.5),('lift',.7),('lift',1.3),('lift',1.45),('arrive',.2)):
                    p.begin_context(kind,1.5 if kind=='lift' else .28,direction=facing,elapsed=elapsed)
                    index=p.context_motion.frame;riding=index not in (0,7)
                    data,image,f=weapon_frame(p,index if riding else 0,riding)
                    calls=image.clip_composite_draw.call_count;p.draw()
                    self.assertGreater(image.clip_composite_draw.call_count,calls)
                    args=image.clip_composite_draw.call_args.args;used.add((image.asset_path,args[:4]))
                    self.assertEqual(args[:4],tuple(f['rect']));self.assertEqual(args[4],0)
                    l,b,w,h=f['rect'];ax,ay=f['feet'];s=96/data['reference_height']
                    dx=(w/2-ax)*s*facing;dy=(h/2-ay)*s
                    self.assertAlmostEqual(args[7]-dx*sin(args[4])-dy*cos(args[4]),p.feet_y)
            self.assertGreaterEqual(len(used),6)

    def test_riding_art_has_visible_knee_compression_without_large_size_jump(self):
        for weapon in ('sword','ring'):
            self.p.weapon=weapon;data,_,_=weapon_frame(self.p,0,True)
            heights=[(512-f['feet'][1]-f['head_top'])*96/data['reference_height'] for f in data['frames']]
            self.assertGreater(max(heights)-min(heights),4)
            self.assertLessEqual(max(heights)-min(heights),10)

    def test_ring_remains_in_hand_on_lift_console_flash_and_deploy(self):
        p=self.p;p.weapon='ring'
        for kind in ('lift','arrive','console','seal'):
            p.begin_context(kind,2);p.draw();self.assertIsNotNone(carried_halo_pose(p))
        p.context_motion=None;p._cast_flash();p.draw();self.assertIsNotNone(carried_halo_pose(p))
        p.attack_elapsed=None;p.light_cast=.1;p.draw();self.assertIsNotNone(carried_halo_pose(p))
        p.halo=Halo(500,150,1);self.assertIsNone(carried_halo_pose(p))

    def test_q_r_and_bomb_pose_keep_selected_weapon_asset_and_body_bounds(self):
        p=self.p
        for weapon in ('sword','ring'):
            p.weapon=weapon;p.context_motion=None;p.attack_elapsed=None;p.light_cast=0;p.flash_cooldown=0;p.battery=100
            p._cast_flash();bounds=p.get_bb();p.draw()
            _,image,_=weapon_frame(p)
            self.assertIn(f'player_interact_{weapon}.png',image.asset_path)
            self.assertEqual(image.clip_composite_draw.call_args.args[0],512)
            self.assertEqual(p.battery,80);self.assertEqual(p.get_bb(),bounds)
            p.attack_elapsed=None;p.light_cast=.1;p.draw();self.assertEqual(p.get_bb(),bounds)
            p.light_cast=0;p.bomb_aim=BombAim(1);p.draw();self.assertEqual(p.get_bb(),bounds)
            p.bomb_aim=None

    def test_lantern_origin_matches_both_mirrored_weapon_poses(self):
        p=self.p
        for weapon in ('sword','ring'):
            p.weapon=weapon
            for elapsed in (.1,.5,1,1.8):
                p.begin_context('seal',2,direction=1,elapsed=elapsed)
                right=lantern_position(p);p.face_dir=-1
                left=lantern_position(p)
                self.assertAlmostEqual(right[0]-p.x,p.x-left[0]);self.assertEqual(right[1],left[1])
                self.assertGreater(right[1],p.feet_y+20);self.assertLess(right[1],p.feet_y+85)

    def test_modifier_only_does_not_cancel_console_pose(self):
        p=self.p;p.begin_context('console',.45)
        p.pressed_keys.add(pico2d.SDLK_LSHIFT);p.update(.05,960)
        self.assertIsNotNone(p.context_motion)

    def test_arrival_resumes_held_movement_without_replaying_actions(self):
        for facing in (-1,1):
            g=GameSession(SubstationStage);g.start_game();p,s=g.player,g.stage
            s.breakers[0]=True;p.x,p.feet_y=1792,96
            key(g,pico2d.SDLK_e);key(g,pico2d.SDLK_e,False);g.update(0)
            move=pico2d.SDLK_RIGHT if facing>0 else pico2d.SDLK_LEFT
            for code in (move,pico2d.SDLK_LSHIFT,pico2d.SDLK_SPACE,pico2d.SDLK_w,pico2d.SDLK_q,pico2d.SDLK_r,pico2d.SDLK_e):key(g,code)
            for _ in range(181):g.update(1/120)
            x=p.x;g.update(.05)
            self.assertGreater((p.x-x)*facing,5)
            self.assertFalse(p.is_attacking);self.assertIsNone(p.light);self.assertIsNone(p.halo)
            self.assertEqual(p.battery,100);self.assertTrue(p.motion.on_ground)
            self.assertEqual(s.lift.target_y,288)

    def test_focus_loss_during_ride_does_not_restore_stale_movement(self):
        g=GameSession(SubstationStage);g.start_game();p,s=g.player,g.stage
        s.breakers[0]=True;p.x,p.feet_y=1792,96
        key(g,pico2d.SDLK_e);key(g,pico2d.SDLK_e,False);g.update(.1)
        key(g,pico2d.SDLK_RIGHT);g.update(1,focused=False)
        for _ in range(190):g.update(1/120)
        self.assertEqual(p.x,1792);self.assertFalse(p.is_moving)
