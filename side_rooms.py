"""선택 방의 발견·이야기·복원을 바깥 월드와 분리해 처리한다."""
import pico2d
from physics import Solid

WORKSHOP_COST=40
ROOM_ENTER_TIME=1.05
ROOM_SCENE_CHANGE=.34
CONTROL_ARCHIVE_X=438
CONTROL_RELAY_X=776
CIRCUIT_REPAIR_TIME=1.1
RESTORE_RECORDS={'mechanic_story','carbine_examined'}
STORIES={
 'photo':('옛 복구팀의 사진',(
     ('낡은 사진 속 세 사람은 같은 랜턴을 들고 있다.',
      '정비공의 젊은 얼굴 옆으로, 조명탑의 옛 모습이 보인다.'),)),
 'mechanic':('복구팀의 생존자',(
     ('그 랜턴… 아직 쓰는 사람이 있었군.',
      '나는 이 도시의 마지막 복구팀에서 장비를 맡았네.'),
     ('동료들은 조명탑으로 갔고, 나는 고장 난 장비들과 남았지.',
      '저 축전총도 그때 돌아온 물건이야. 다시 손봐 줄 수 있네.'))),
 'relic':('돌아온 장비: 축전총',(
     ('옛 복구팀이 사용했던 축전총. 총열에는 수리 흔적이 남아 있다.',
      '배터리로 직선 에너지탄을 쏜다. 복원은 정비공에게 의뢰한다.'),)),
 'grid':('조명탑 방호 기록',(
     ('그림자 핵이 도시의 전력망을 타고 번졌다.',
      '확산을 막으려고 중앙 전력을 끊고 비상 회로를 남겼다.'),
     ('수호자가 바닥을 타고 오는 파동으로 통로를 휩쓸었다.',
      '우리 복구팀은 전원이 끊겨 방호벽을 올리지 못했다.'))),
}


class SideRoom:
    def __init__(self,kind,player):
        self.kind=kind
        self.return_position=(player.x,player.feet_y)
        self.return_direction=player.face_dir
        self.return_safe=player.last_safe_position
        self.saved_objects=(player.light,player.bombs,player.halo,player.carbine_bolts)
        self.elapsed=0.;self.repair_elapsed=None;self.link_finished_at=None
        self.service_open=False;self.selection=0;self.panel=None;self.page=0
        self.notice=('사진과 보관 장비, 정비공을 살펴보세요' if kind=='workshop' else
                     '최종전에서 쓸 방호벽에 전원을 연결하세요 · 중앙 기록대부터 확인')
        self.solids=[Solid(0,0,960,96)]
        player.clear_input();player.cancel_bomb_aim();player.cancel_halo_aim();player.cancel_heavy_charge()
        player.x,player.feet_y=144,96
        player.motion.velocity_y=0;player.motion.on_ground=True;player.face_dir=1
        player.light=None;player.bombs=[];player.halo=None;player.carbine_bolts=[];player.context_motion=None
        player.interaction_requested=False

    @property
    def title(self):return '숨겨진 정비실' if self.kind=='workshop' else '오래된 제어실'

    def open_panel(self,kind,player):
        player.clear_input();self.panel=kind;self.page=0;self.selection=0;self.service_open=True

    def close_panel(self,player):
        self.service_open=False;self.panel=None;player.clear_input()

    def purchase(self,player):
        if player.carbine_unlocked:
            self.notice='이미 복원한 무기입니다 · 추가 비용 없음';return False
        if not RESTORE_RECORDS<=player.story_records:
            self.notice='정비공의 이야기와 보관 무기를 먼저 확인하세요';return False
        if player.money<WORKSHOP_COST:
            self.notice='돈이 부족합니다 · 복원 비용 40G';return False
        player.money-=WORKSHOP_COST;player.carbine_unlocked=True
        self.notice='복원 완료 · 축전총을 사용할 수 있습니다'
        self.open_panel('acquired',player)
        return True

    def advance_story(self,player):
        if self.page+1<len(STORIES[self.panel][1]):self.page+=1;return
        kind=self.panel
        record={'photo':'team_photo','mechanic':'mechanic_story','relic':'carbine_examined','grid':'grid_record'}[kind]
        player.story_records.add(record);self.close_panel(player)
        if kind=='grid':
            self.notice=('조명탑 방호벽 사용 가능' if player.tower_support_link else
                         '기록 확인 완료 · 오른쪽 제어기에서 방호벽 전원을 연결하세요')
        elif kind=='mechanic' and 'carbine_examined' in player.story_records:self.open_panel('service',player)
        elif kind=='mechanic':self.notice='왼쪽 진열대의 축전총을 살펴보세요'
        elif kind=='relic':self.notice='정비공에게 복원을 의뢰할 수 있습니다' if 'mechanic_story' in player.story_records else '정비공에게 이 무기의 이야기를 물어보세요'
        else:self.notice='사진 확인 완료 · 이전 복구팀의 흔적'

    def connect_defense(self, player):
        if player.tower_support_link:
            self.notice='연결 완료 · 조명탑 최종전에서 E로 방호벽 전개'
        elif 'grid_record' not in player.story_records:
            self.notice='중앙 기록대에서 방호 기록을 먼저 확인하세요'
        else:
            self.repair_elapsed=0.
            player.begin_context('console',.65,direction=1)
            self.notice='병원에서 조명탑 방호벽으로 전력 전송 중'

    def handle_event(self,event,new_press,player):
        if self.service_open:
            if not new_press:return
            if event.key==pico2d.SDLK_ESCAPE:
                if self.panel=='acquired':player.weapon='carbine'
                self.close_panel(player)
            elif self.panel=='service':
                if event.key in (pico2d.SDLK_LEFT,pico2d.SDLK_RIGHT):self.selection=1-self.selection
                elif event.key==pico2d.SDLK_e:
                    if self.selection==0:self.purchase(player)
                    else:self.close_panel(player)
            elif event.key==pico2d.SDLK_e:
                if self.panel=='acquired':player.weapon='carbine';self.close_panel(player)
                else:self.advance_story(player)
            return
        if self.repair_elapsed is not None:return
        if event.key in (pico2d.SDLK_LEFT,pico2d.SDLK_RIGHT,pico2d.SDLK_SPACE,pico2d.SDLK_e,
                         pico2d.SDLK_LSHIFT,pico2d.SDLK_RSHIFT):
            if event.type==pico2d.SDL_KEYUP or new_press:player.handle_event(event)

    def update(self,dt,game):
        p=game.player
        if self.service_open:return
        dt=max(0,dt);self.elapsed+=dt
        if self.repair_elapsed is not None:
            p.clear_input();self.repair_elapsed+=dt
            if self.repair_elapsed>=CIRCUIT_REPAIR_TIME:
                self.repair_elapsed=None;p.tower_support_link=True
                self.link_finished_at=self.elapsed
                self.notice='조명탑 방호벽 연결 완료 · 최종전에서 사용 가능'
        p.update(dt,960,self.solids,())
        requested=p.interaction_requested;p.interaction_requested=False
        if not requested or not p.motion.on_ground or p.is_attacking or self.repair_elapsed is not None:return
        if abs(p.x-112)<=44:self.leave(game);return
        if abs(p.feet_y-96)>8:return
        if self.kind=='workshop':
            if abs(p.x-480)<=44:self.open_panel('photo',p)
            elif abs(p.x-640)<=44:self.open_panel('relic',p)
            elif abs(p.x-776)<=52:
                if RESTORE_RECORDS<=p.story_records:self.open_panel('service',p)
                elif 'mechanic_story' in p.story_records:self.notice='왼쪽 진열대의 축전총을 먼저 살펴보세요'
                else:self.open_panel('mechanic',p)
        elif abs(p.x-CONTROL_ARCHIVE_X)<=46:self.open_panel('grid',p)
        elif abs(p.x-CONTROL_RELAY_X)<=52:self.connect_defense(p)

    def leave(self,game):
        p=game.player;p.clear_input()
        p.x,p.feet_y=self.return_position;p.face_dir=self.return_direction
        p.motion.velocity_y=0;p.motion.on_ground=True;p.last_safe_position=self.return_safe
        p.light,p.bombs,p.halo,p.carbine_bolts=self.saved_objects
        p.context_motion=None;p.interaction_requested=False
        p.notice,p.notice_time=('정비실에서 골목으로 복귀' if self.kind=='workshop' else '제어실에서 병원 귀환로로 복귀'),1.5
        game.side_room=None;game.state='PLAY'
        game.records.remember(p,game.stage)
