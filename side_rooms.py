"""바깥 월드와 진행을 보존한 채 방문하는 작은 선택 공간."""
import pico2d
from physics import Solid

WORKSHOP_COST=30


class SideRoom:
    def __init__(self,kind,player):
        self.kind=kind
        self.return_position=(player.x,player.feet_y)
        self.return_direction=player.face_dir
        self.return_safe=player.last_safe_position
        self.saved_objects=(player.light,player.bombs,player.halo)
        self.elapsed=0.0
        self.repair_elapsed=None
        self.service_open=False
        self.selection=0
        self.notice='정비공에게 다가가 E로 대화하세요' if kind=='workshop' else '오른쪽 제어 장치를 살펴보세요'
        self.solids=[Solid(0,0,960,96)]
        player.clear_input();player.cancel_bomb_aim();player.cancel_halo_aim();player.cancel_heavy_charge()
        player.x,player.feet_y=144,96
        player.motion.velocity_y=0;player.motion.on_ground=True;player.face_dir=1
        player.light=None;player.bombs=[];player.halo=None;player.context_motion=None
        player.interaction_requested=False

    @property
    def title(self):return '숨겨진 정비실' if self.kind=='workshop' else '오래된 제어실'

    def purchase(self,player):
        if player.boost_upgraded:self.notice='이미 개량한 장비입니다 · 추가 비용 없음';return False
        if player.money<WORKSHOP_COST:self.notice='돈이 부족합니다 · 개량 비용30G';return False
        player.money-=WORKSHOP_COST;player.boost_upgraded=True
        self.notice='개량 완료 · 다음 강화팩부터12초 유지'
        return True

    def handle_event(self,event,new_press,player):
        if self.service_open:
            if not new_press:return
            if event.key in (pico2d.SDLK_LEFT,pico2d.SDLK_RIGHT):self.selection=1-self.selection
            elif event.key==pico2d.SDLK_ESCAPE:self.service_open=False
            elif event.key==pico2d.SDLK_e:
                if self.selection==0:self.purchase(player)
                else:self.service_open=False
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
            if self.repair_elapsed>=1.1:
                self.repair_elapsed=None;p.tower_support_link=True
                self.notice='연결 완료 · 중앙 조명탑 보조전원 가동'
        p.update(dt,960,self.solids,())
        requested=p.interaction_requested;p.interaction_requested=False
        if not requested or not p.motion.on_ground or p.is_attacking or self.repair_elapsed is not None:return
        if abs(p.x-112)<=44:
            self.leave(game);return
        if abs(p.x-776)<=52 and abs(p.feet_y-96)<=8:
            p.clear_input()
            if self.kind=='workshop':self.service_open=True;self.selection=0
            elif p.tower_support_link:self.notice='이미 조명탑 보조전원에 연결했습니다'
            else:
                self.repair_elapsed=0;p.begin_context('console',.65,direction=1)
                self.notice='옛 전력망 연결 중…'

    def leave(self,game):
        p=game.player;p.clear_input()
        p.x,p.feet_y=self.return_position;p.face_dir=self.return_direction
        p.motion.velocity_y=0;p.motion.on_ground=True;p.last_safe_position=self.return_safe
        p.light,p.bombs,p.halo=self.saved_objects
        p.context_motion=None;p.interaction_requested=False
        p.notice,p.notice_time=('정비실에서 골목으로 복귀' if self.kind=='workshop' else '제어실에서 병원 귀환로로 복귀'),1.5
        game.side_room=None;game.state='PLAY'
        game.records.remember(p,game.stage)
