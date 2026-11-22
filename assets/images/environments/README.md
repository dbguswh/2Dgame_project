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
