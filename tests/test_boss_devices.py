import unittest
from unittest.mock import Mock,patch
import pico2d
from session import GameSession
from substation import PowerFacilityStage as SubstationStage
# 공유 설비/핵 판정의 단위 검사. 실제 분리 구역은 test_tower_discovery에서 검증.
from boss_devices import OVERLOAD,COIL
from halo import Halo
from physics import Solid
from world import update_world,restore_enemies
from tests.test_air_attack import tap


class BossDeviceTests(unittest.TestCase):
    def setUp(self):
        loader=patch('pico2d.load_image',return_value=Mock());loader.start();self.addCleanup(loader.stop)
        self.g=GameSession(SubstationStage);self.g.start_game()
        self.s,self.p=self.g.stage,self.g.player;self.b=self.g.enemies[8];self.d=self.s.boss_devices
        self.s.breakers=[True,True];self.s.boss_started=True;self.s.boss_intro=1.1
        self.s.update_combat_seals(self.g.enemies);self.s.update(0)
        self.b.update(0,self.p,self.s);self.p.x=3320;self.p.feet_y=96;self.p.motion.on_ground=True

    def tick(self,seconds):
        for _ in range(round(seconds*120)):
            self.s.update(1/120);self.b.update(1/120,self.p,self.s)

    def test_overload_is_one_use_no_damage_and_cancels_preparation(self):
        self.b._enter('WAVE_WINDUP');self.b.extra_wave=1
        self.assertTrue(self.d.activate(OVERLOAD,self.s,self.p))
        self.assertEqual(self.b.health,280);self.assertEqual(self.b.state,'DEVICE_STUN')
        self.assertEqual(self.b.extra_wave,0);self.assertFalse(self.b.guarding)
        self.assertEqual(self.b.environment_open_remaining,1.8)
        self.assertFalse(self.d.activate(OVERLOAD,self.s,self.p))

    def test_devices_reject_intro_victory_and_stun_without_consuming(self):
        self.s.boss_intro=.5
        self.assertFalse(self.d.activate(OVERLOAD,self.s,self.p))
        self.s.boss_intro=1.1;self.b.receive_flash(1)
        for identity in (OVERLOAD,COIL):self.assertFalse(self.d.activate(identity,self.s,self.p))
        self.assertFalse(self.d.overload_used);self.assertEqual(self.d.coil_state,'READY')
        self.s.defeated_guards.add(self.b.identity);self.assertEqual(self.d.targets(self.s,'ring'),[])

    def test_no_device_chain_until_exposure_and_extra_delay_end(self):
        self.d.activate(OVERLOAD,self.s,self.p)
        self.assertFalse(self.d.activate(COIL,self.s,self.p))
        self.tick(2.0);self.assertEqual(self.b.environment_open_remaining,0)
        self.assertFalse(self.d.activate(COIL,self.s,self.p))
        self.tick(1.35);self.assertTrue(self.d.activate(COIL,self.s,self.p))

    def test_d_armor_break_prevents_consuming_another_device(self):
        self.b.receive_weapon(1,(3504,150),'breaker');self.tick(.9)
        self.assertEqual(self.b.stun_remaining,0);self.assertGreater(self.b.armor_open_remaining,0)
        self.assertFalse(self.d.activate(COIL,self.s,self.p));self.assertEqual(self.d.coil_state,'READY')

    def test_flash_targets_never_include_ceiling_latch(self):
        self.assertEqual([i for i,_ in self.d.targets(self.s,'flash')],[OVERLOAD])
        self.s.receive_stage_flash(COIL,self.p);self.assertEqual(self.d.coil_state,'READY')

    def test_coil_warning_fall_and_actual_impact_are_single_use(self):
        self.b.motion.x=3472;self.d.activate(COIL,self.s,self.p)
        self.s.update(.24);self.assertEqual(self.d.coil_state,'WARNING');self.assertEqual(self.d.coil_y,264)
        self.s.update(.3);self.assertEqual(self.d.coil_state,'FALLING');self.assertLess(self.d.coil_y,264)
        self.s.update(.26);self.assertEqual(self.d.coil_state,'SPENT')
        self.s.resolve_attack_devices(self.p)
        self.assertEqual(self.b.health,210);self.assertEqual(self.b.environment_open_remaining,2.4)
        self.s.resolve_attack_devices(self.p);self.assertEqual(self.b.health,210)

    def test_missed_coil_does_no_damage_but_consumes_drop(self):
        self.b.motion.x=3700;self.d.activate(COIL,self.s,self.p);self.s.update(.8)
        self.s.resolve_attack_devices(self.p)
        self.assertEqual(self.b.health,280);self.assertEqual(self.b.environment_open_remaining,0)
        self.assertFalse(self.d.activate(COIL,self.s,self.p))

    def test_boss_movement_after_release_can_avoid_coil(self):
        self.b.motion.x=3472;self.d.activate(COIL,self.s,self.p)
        self.b.motion.x=3600;self.s.update(.8);self.s.resolve_attack_devices(self.p)
        self.assertEqual(self.b.health,280)

    def test_coil_damage_does_not_extend_existing_q_stun(self):
        self.b.motion.x=3472;self.d.activate(COIL,self.s,self.p);self.b.receive_flash(1)
        duration=self.b.stun_remaining;self.s.update(.8);self.s.resolve_attack_devices(self.p)
        self.assertEqual(self.b.health,175);self.assertEqual(self.b.stun_remaining,duration)
        self.assertEqual(self.b.environment_open_remaining,0)

    def test_real_q_spends_twenty_and_prioritizes_overload_without_boss_damage(self):
        self.p.x=3248;self.p.face_dir=1;tap(self.p,pico2d.SDLK_q)
        update_world(0,self.p,[self.b],self.s)
        self.assertTrue(self.d.overload_used);self.assertEqual(self.p.battery,80)
        self.assertEqual(self.b.health,280)

    def test_halo_hits_latch_above_boss_and_wall_blocks_it(self):
        for wall in (False,True):
            self.d.reset();self.b.reset();self.b.update(0,self.p,self.s)
            self.b._enter('WAVE_WINDUP')
            if wall:self.s.base_solids.append(Solid(3400,96,3420,400));self.s.update(0)
            self.p.halo=Halo(3340,140,1,angle=51)
            for _ in range(52):update_world(1/120,self.p,[self.b],self.s)
            self.assertEqual(self.d.coil_state!='READY',not wall)

    def test_pause_and_unfocused_window_freeze_fall_and_device_exposure(self):
        self.d.activate(COIL,self.s,self.p);self.s.update(.3);elapsed=self.d.coil_elapsed
        self.g.state='PAUSED';self.g.update(3);self.assertEqual(self.d.coil_elapsed,elapsed)
        self.g.state='PLAY';self.g.update(3,focused=False);self.assertEqual(self.d.coil_elapsed,elapsed)

    def test_death_retries_boss_and_devices_but_keeps_resource_consumption(self):
        self.d.activate(OVERLOAD,self.s,self.p);self.p.battery=17
        self.d.coil_state='FALLING';self.d.coil_elapsed=.4
        self.g.records.remember(self.p,self.s);self.g.records.restore_after_death(self.p,self.s)
        restore_enemies(self.g.enemies,self.s)
        self.assertFalse(self.d.overload_used);self.assertEqual(self.d.coil_state,'READY')
        self.assertEqual(self.b.health,280);self.assertEqual(self.p.battery,17)

    def test_victory_keeps_devices_disabled_and_old_progress_has_safe_defaults(self):
        self.d.overload_used=True;self.b.take_damage(amount=280);self.s.update_combat_seals(self.g.enemies)
        self.g.records.remember(self.p,self.s);self.g.records.restore_after_death(self.p,self.s)
        self.assertTrue(self.d.overload_used);self.assertEqual(self.d.targets(self.s,'ring'),[])
        old=self.s.capture_state()[:10];fresh=SubstationStage();fresh.restore_state(old)
        self.assertFalse(fresh.boss_devices.overload_used);self.assertEqual(fresh.boss_devices.coil_state,'READY')
