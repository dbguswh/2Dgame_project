import unittest
from unittest.mock import Mock,patch
import pico2d
from session import GameSession
from side_rooms import CONTROL_ARCHIVE_X, CONTROL_RELAY_X, ROOM_ENTER_TIME, ROOM_SCENE_CHANGE
from hospital import HospitalStage
from carbine import Bolt
from discovery_doors import DOORS


def tap(g,key):
    for kind in (pico2d.SDL_KEYDOWN,pico2d.SDL_KEYUP):
        e=pico2d.Event(kind);e.key=key;g.handle_event(e)


class RoomStoryTests(unittest.TestCase):
    def setUp(self):
        patcher=patch('pico2d.load_image',return_value=Mock());patcher.start();self.addCleanup(patcher.stop)
        self.g=GameSession();self.g.start_game();self.p=self.g.player

    def enter(self,kind='workshop'):
        if kind=='control':
            self.g.stage_factory=HospitalStage;self.g.start_game();self.p=self.g.player
            self.g.stage.parts['B']=True;self.p.x=2080
        else:self.p.x=DOORS['residential'][1]
        self.p.feet_y=96;self.p.motion.on_ground=True
        tap(self.g,pico2d.SDLK_e);self.g.update(0)
        self.g.update(ROOM_ENTER_TIME)
        self.assertEqual(self.g.state,'ROOM');return self.g.side_room

    def interact(self,x):
        self.p.x=x;self.p.feet_y=96;self.p.motion.on_ground=True
        tap(self.g,pico2d.SDLK_e);self.g.update(0)

    def confirm(self,count=1):
        for _ in range(count):tap(self.g,pico2d.SDLK_e);self.g.update(0)

    def test_weapon_inspection_then_story_unlocks_atomic_purchase_without_photo(self):
        self.p.money=40;r=self.enter()
        self.interact(640);self.assertEqual(r.panel,'relic');self.confirm()
        self.assertIn('carbine_examined',self.p.story_records)
        self.interact(776);self.confirm(2);self.assertEqual(r.panel,'service')
        self.assertNotIn('team_photo',self.p.story_records)
        self.confirm();self.assertEqual((self.p.money,self.p.carbine_unlocked,r.panel),(0,True,'acquired'))
        self.confirm();self.assertEqual(self.p.weapon,'carbine')
        self.interact(776);self.confirm();self.assertEqual(self.p.money,0)

    def test_story_before_inspection_also_allows_restore(self):
        self.p.money=40;r=self.enter();self.interact(776);self.confirm(2)
        self.assertFalse(r.service_open);self.assertFalse(r.purchase(self.p));self.assertEqual(self.p.money,40)
        self.interact(640);self.confirm();self.interact(776)
        self.assertEqual(r.panel,'service');self.confirm();self.assertTrue(self.p.carbine_unlocked)

    def test_esc_does_not_mark_incomplete_story_and_held_key_does_not_advance(self):
        r=self.enter();self.interact(776)
        event=pico2d.Event(pico2d.SDL_KEYDOWN);event.key=pico2d.SDLK_e
        self.g.handle_event(event);self.assertEqual(r.page,1)
        for _ in range(8):self.g.handle_event(event)
        self.assertEqual(r.page,1);self.assertNotIn('mechanic_story',self.p.story_records)
        event.type=pico2d.SDL_KEYUP;self.g.handle_event(event)
        tap(self.g,pico2d.SDLK_ESCAPE);self.assertFalse(r.service_open)
        self.interact(776);self.assertEqual(r.page,0)

    def test_photo_record_only_on_confirmation_and_revisit_is_free(self):
        r=self.enter();self.interact(480);tap(self.g,pico2d.SDLK_ESCAPE)
        self.assertNotIn('team_photo',self.p.story_records)
        self.interact(480);self.confirm();self.assertEqual(self.p.story_records,{'team_photo'})
        self.interact(480);self.confirm();self.assertEqual(self.p.story_records,{'team_photo'})

    def test_dialogue_freezes_room_projectiles_item_clock_and_world(self):
        bolt=Bolt(1800,150,1);self.p.carbine_bolts=[bolt]
        self.p.item_effects.attack_remaining=5
        r=self.enter();self.interact(480);clock=self.g.play_time
        world=[e.x for e in self.g.enemies];self.g.update(10)
        self.assertEqual((self.p.item_effects.attack_remaining,self.g.play_time),(5,clock))
        self.assertEqual([e.x for e in self.g.enemies],world);self.assertEqual(bolt.x,1800)
        self.confirm();self.interact(112)
        self.assertIs(self.p.carbine_bolts[0],bolt)

    def test_completed_records_weapon_and_money_restore_together(self):
        self.p.money=50;self.enter();self.interact(640);self.confirm();self.interact(776);self.confirm(2)
        self.confirm(2);self.interact(112)
        self.g.records.restore_after_death(self.p,self.g.stage)
        self.assertEqual((self.p.money,self.p.carbine_unlocked,self.p.weapon),(10,True,'carbine'))
        self.assertEqual(self.p.story_records,{'mechanic_story','carbine_examined'})
        self.g.restart_stage()
        self.assertEqual((self.p.money,self.p.carbine_unlocked,self.p.story_records),(0,False,set()))

    def test_grid_cancel_requires_reading_before_repair_and_support(self):
        r=self.enter('control');self.interact(CONTROL_RELAY_X)
        self.assertIsNone(r.repair_elapsed)
        self.interact(CONTROL_ARCHIVE_X);self.confirm()
        self.assertIsNone(r.repair_elapsed);self.assertFalse(self.p.tower_support_link)
        tap(self.g,pico2d.SDLK_ESCAPE);self.assertNotIn('grid_record',self.p.story_records)
        self.interact(CONTROL_ARCHIVE_X);self.confirm(2)
        self.assertIsNone(r.repair_elapsed)
        self.assertFalse(self.p.tower_support_link)
        self.interact(CONTROL_RELAY_X)
        self.assertEqual(r.repair_elapsed,0);self.assertIn('grid_record',self.p.story_records)
        self.g.update(1.1);self.assertTrue(self.p.tower_support_link)
        finished_at=r.link_finished_at
        self.assertEqual(finished_at,r.elapsed)
        self.g.update(.2)
        self.interact(CONTROL_RELAY_X);self.assertIsNone(r.repair_elapsed)
        self.assertEqual(r.link_finished_at,finished_at)

    def test_new_game_clears_optional_story_and_weapon(self):
        self.p.story_records={'team_photo','grid_record'};self.p.carbine_unlocked=True
        self.g.start_game()
        self.assertFalse(self.g.player.carbine_unlocked);self.assertEqual(self.g.player.story_records,set())

    def test_workshop_transition_preserves_alley_and_blocks_input_until_arrival(self):
        p=self.p;g=self.g;stage=g.stage;enemies=g.enemies
        entrance=DOORS['residential'][1:]
        p.x,p.feet_y=entrance;p.motion.on_ground=True
        bolt=Bolt(p.x-8,145,1);p.carbine_bolts=[bolt]
        tap(g,pico2d.SDLK_e);g.update(0)
        self.assertEqual(g.state,'SIDE_ROOM_ENTER')
        g.update(ROOM_ENTER_TIME,focused=False)
        self.assertEqual(g.room_entry_elapsed,0.)
        self.assertIsNone(g.side_room)
        g.update(ROOM_SCENE_CHANGE)
        self.assertEqual(g.state,'SIDE_ROOM_ENTER')
        room=g.side_room
        self.assertIsNotNone(room)
        tap(g,pico2d.SDLK_e);tap(g,pico2d.SDLK_SPACE)
        g.update(ROOM_ENTER_TIME)
        self.assertEqual(g.state,'ROOM')
        g.update(0)
        self.assertIs(g.side_room,room)
        self.assertIs(g.stage,stage);self.assertIs(g.enemies,enemies)
        self.assertEqual(g.play_time,0)
        self.assertEqual((p.x,p.feet_y),(144,96))
        self.interact(112)
        self.assertEqual(g.state,'PLAY')
        self.assertEqual((p.x,p.feet_y),entrance)
        self.assertIs(p.carbine_bolts[0],bolt)
