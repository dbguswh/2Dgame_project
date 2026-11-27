# 운하 주택가 배경

- residential_facades.png: 내장 image_gen으로 제작한 투명 배경 파사드. 주택·정비소·병원 순으로 연결한다.
- 생성 지시문: residential_facades.prompt.txt
- 배경 이미지는 지형 충돌·통행 가능 위치를 결정하지 않는다. 바닥·발판·설비·다리는 월드 좌표에 맞춰 별도로 그린다.
- 원본 비율을 유지해 중경으로 사용하고, 원경·중경·전경의 스크롤 속도를 구분한다.

## 변전소 설비

- substation_equipment.png: 내장 image_gen으로 생성한 투명 RGBA 1536×1024 원본. 차단기·충전기·변압기·봉쇄 링·그림자 핵·승강기 프레임을 포함한다.
- substation_equipment.prompt.txt: 생성 지시문. substation_equipment.json: 런타임 클립 좌표. 원본 픽셀은 편집하지 않는다.
- 설비 장식과 실제 충돌은 분리한다. 변압기 엄폐물의 상판, 승강기 바닥, 하강 발판은 실제 지형 높이에 맞춘다.

## 핵실 일회성 장치

- boss_devices.png: 기존 변전소 설비를 참조해 내장 image_gen으로 생성한 투명 RGBA1536×1024 원본. 과부하 준비/소모/방전, 천장 코일 고정/낙하/파손의6개 그림이다. 생성 PNG의 픽셀을 후처리하지 않았다.
- boss_devices.prompt.txt: 실제 생성 지시문. boss_devices.json: 셀별 클립·기준점·표시 배율. 그림은 boss_devices_view.py, 공격 표적과 낙하 판정은 boss_devices.py에서 분리해 관리한다.
- 코일 잔해와 전선·브래킷은 배경 장식이다. 보스전 충돌 지형이나 전투용 조명 판정을 추가하지 않는다.

## 도시 복구 엔딩

- city_restoration.png: title_city.png를 스타일 참조로 내장 image_gen에서 생성한1536×1024 원본. 위쪽1536×512는 정전, 아래쪽1536×512는 복구된 도시 전경이다. 생성 PNG를 후처리하지 않았다.
- city_restoration.prompt.txt: 실제 생성 지시문. city_restoration.json: 원본 크기·패널별 pico2d 클립 좌표다.
- ending_view.py가 같은 전경의 두 상태를 송전 방향으로 연결하고 기존 shade_reactions.png로 엔딩용 침입자 소멸을 표현한다. 엔딩 실루엣은 전투 객체나 재출현을 생성하지 않는다.

## 병원 셔터·변전소 연결문

- hospital_access.png: 기존 hospital_equipment.png·hospital_clinical.png를 스타일 참조로 내장 image_gen에서 만든6부품 시트다. 문틀·좌/우 문짝·내부 설비 복도·권취 셔터 패널·모터/가이드 레일을 포함한다. 첫 출력에 남은 반투명 흰 배경을 같은 내장 도구의 배경 제거 편집으로 수정한1536×1024 RGBA·알파0~254 원본이다. 픽셀 후처리는 하지 않았다.
- hospital_access.prompt.txt: 최초 생성문과 배경 제거 편집문 전체. hospital_access.json: 셀 내 실제 알파 외곽에서 측정한 클립 좌표. PNG 원본은 자르거나 다시 그리지 않고 런타임 클립으로 사용한다.
- hospital_access_view.py는 실제 개방 진행률로 패널을 위로/문짝을 양옆으로 수납한다. 내부는 플레이어 뒤에, 명패와 A/B 상태는 의료 십자 위의 별도 줄에 표시한다. 장치 표시등과 내부 장식은 전투 조명·적 억제 판정을 만들지 않는다.


## 선택 공간·중앙 조명탑 (2026-11-27)

- hidden_workshop.png: 기존 substation_interiors.png를 스타일로 참조한 따뜻한 정비공 작업실. 정비공은 배경에 포함된 인물이고 새 전투 NPC/이동 AI는 만들지 않았다.
- old_control_room.png: hospital_interiors.png를 스타일로 참조한 옛 병원 제어실. 게임에서 계기와 벽면 전력망의 점등 반응을 추가한다.
- illumination_tower.png: substation_interiors.png를 스타일로 참조한 거대한 광학 링·수직 배선의 최종 핵실. 기존 수호자/핵/장치 이미지를 별도로 조립한다.
- 세 파일은 내장 image_gen의 원본 PNG이며 픽셀 후처리를 하지 않았다. 같은 이름의prompt.txt에 참조와 정확한 생성문을 기록했다. discovery_doors.json에는 앞의 두 배경에서 문 영역을 런타임으로 클립하는 좌표가 있다. 외부 입구·전체 실내를 같은 원화로 연결한다.
