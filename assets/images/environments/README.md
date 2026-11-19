# 운하 주택가 배경

- residential_facades.png: 내장 image_gen으로 제작한 투명 배경 파사드. 주택·정비소·병원 순으로 연결한다.
- 생성 지시문: residential_facades.prompt.txt
- 배경 이미지는 지형 충돌·통행 가능 위치를 결정하지 않는다. 바닥·발판·설비·다리는 월드 좌표에 맞춰 별도로 그린다.
- 원본 비율을 유지해 중경으로 사용하고, 원경·중경·전경의 스크롤 속도를 구분한다.

## 변전소 설비

- substation_equipment.png: 내장 image_gen으로 생성한 투명 RGBA 1536×1024 원본. 차단기·충전기·변압기·봉쇄 링·그림자 핵·승강기 프레임을 포함한다.
- substation_equipment.prompt.txt: 생성 지시문. substation_equipment.json: 런타임 클립 좌표. 원본 픽셀은 편집하지 않는다.
- 설비 장식과 실제 충돌은 분리한다. 변압기 엄폐물의 상판, 승강기 바닥, 하강 발판은 실제 지형 높이에 맞춘다.
