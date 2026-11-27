import unittest
from unittest.mock import patch,Mock
import pico2d
from carbine import Bolt,fire,update_bolts
from physics import Solid
from player import Player
from enemy import Shade
from brute import Brute


def tap(p,key):
    for kind in (pico2d.SDL_KEYDOWN,pico2d.SDL_KEYUP):
        e=pico2d.Event(kind);e.key=key;p.handle_event(e)


class BoltTests(unittest.TestCase):
    def test_first_wall_wins_even_on_large_time_step(self):
        for direction in (-1,1):
            b=Bolt(200,140,direction)
            wall=Solid(99,96,101,190) if direction<0 else Solid(299,96,301,190)
            hit=b.update(1,[wall],[('behind',(0,100,50,180) if direction<0 else (350,100,400,180))])
            self.assertIsNone(hit);self.assertFalse(b.active)
            self.assertAlmostEqual(b.x,101 if direction<0 else 299)

    def test_nearest_enemy_and_no_piercing(self):
        b=Bolt(100,150,1)
        self.assertEqual(b.update(1,[],[(9,(250,100,270,190)),(4,(180,100,200,190))]),4)
        self.assertEqual(b.x,180);self.assertIsNone(b.update(1,[],[(9,(250,100,270,190))]))

    def test_range_and_frame_rate_independence(self):
        for fps in (30,60,120):
            b=Bolt(50,150,1)
            for _ in range(fps):b.update(1/fps,[],[])
            self.assertFalse(b.active);self.assertAlmostEqual(b.x,370)

    def test_wall_tie_and_start_inside(self):
        b=Bolt(100,150,1)
        self.assertIsNone(b.update(.5,[Solid(180,96,190,200)],[(1,(180,100,210,200))]))
        b=Bolt(100,150,1)
        self.assertIsNone(b.update(0,[Solid(90,100,120,200)],[]));self.assertFalse(b.active)


class CarbinePlayerTests(unittest.TestCase):
    def setUp(self):
        loader=patch('pico2d.load_image',return_value=Mock());loader.start();self.addCleanup(loader.stop)
        self.p=Player(100,96);self.p.carbine_unlocked=True;self.p.weapon='carbine'
        self.p.x=100;self.p.feet_y=96;self.p.motion.on_ground=True
        self.floor=[Solid(0,0,960,96)]

    def test_cost_cooldown_single_press_and_no_melee(self):
        p=self.p;tap(p,pico2d.SDLK_w);p.update(0,960,self.floor,())
        self.assertEqual((p.battery,len(p.carbine_bolts)),(92,1));self.assertIsNone(p.get_attack_box())
        tap(p,pico2d.SDLK_w);p.update(.1,960,self.floor,())
        self.assertEqual((p.battery,len(p.carbine_bolts)),(92,1))
        p.update(.5,960,self.floor,());self.assertEqual(len(p.carbine_bolts),1)
        tap(p,pico2d.SDLK_w);p.update(0,960,self.floor,())
        self.assertEqual((p.battery,len(p.carbine_bolts)),(84,2))

    def test_insufficient_and_unowned_do_not_spend(self):
        p=self.p;p.battery=7;self.assertFalse(fire(p));self.assertEqual(p.battery,7)
        p.battery=100;p.carbine_unlocked=False;self.assertFalse(fire(p));self.assertEqual(p.battery,100)

    def test_air_shot_keeps_falling_and_faces_left(self):
        p=self.p;p.face_dir=-1;p.feet_y=300;p.motion.on_ground=False
        tap(p,pico2d.SDLK_w);p.update(.1,960,self.floor,())
        self.assertLess(p.feet_y,300);self.assertEqual(p.carbine_bolts[0].direction,-1)

    def test_weapon_cycle_includes_only_owned(self):
        p=self.p;p.weapon='sword'
        tap(p,pico2d.SDLK_a);p.update(0,960,self.floor,());self.assertEqual(p.weapon,'carbine')
        p.ring_unlocked=True
        tap(p,pico2d.SDLK_a);p.update(0,960,self.floor,());self.assertEqual(p.weapon,'sword')
        tap(p,pico2d.SDLK_a);p.update(0,960,self.floor,());self.assertEqual(p.weapon,'ring')

    def test_damage_buff_and_front_armor(self):
        p=self.p
        enemy=Shade(200,96,identity=1,combat_bounds=(180,250));enemy.receive_weapon(1,(200,150),'carbine')
        self.assertEqual(enemy.health,70)
        enemy.receive_weapon(1,(200,150),'carbine',damage_multiplier=1.5)
        self.assertEqual(enemy.health,25)
        armor=Brute(300,96,identity=2,combat_bounds=(260,360));armor.face_dir=-1
        self.assertFalse(armor.receive_weapon(1,(300,150),'carbine'));self.assertEqual(armor.health,140)
        self.assertTrue(armor.receive_weapon(-1,(300,150),'carbine'));self.assertEqual(armor.health,110)

    def test_bullet_stops_at_guard_and_does_not_hit_second_enemy(self):
        p=self.p;armor=Brute(200,96,identity=2,combat_bounds=(160,260));armor.face_dir=-1
        enemy=Shade(260,96,identity=3,combat_bounds=(240,300));fire(p)
        update_bolts(.5,p,[armor,enemy],self.floor)
        self.assertEqual((armor.health,enemy.health),(140,100))
        self.assertFalse(p.carbine_bolts[0].active)

    def test_seal_lantern_origin_uses_the_same_extended_pose_as_rendering(self):
        from context_motion_view import weapon_frame,lantern_position
        p=self.p;p.begin_context('seal',2.2);p.context_motion.elapsed=.9
        data,_,frame=weapon_frame(p,p.context_motion.frame)
        self.assertEqual(frame,data['frames'][2])
        x,y=lantern_position(p);scale=96/data['reference_height']
        self.assertAlmostEqual(x,p.x+(frame['lantern'][0]-frame['feet'][0])*scale)
        self.assertAlmostEqual(y,p.feet_y+(frame['rect'][3]-frame['lantern'][1]-frame['feet'][1])*scale)
