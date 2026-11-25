# 다음 구역 미리보기

`hospital.png`와 `substation.png`는 현재 게임을 실제 pico2d/SDL로 렌더링해 기록한 화면이다. AI 생성 이미지가 아니다. 관리소에서 `stage_preview.py`가 HUD를 제외한 월드 영역을 클립하고 비율을 유지해 표시한다. 원본 PNG의 픽셀은 편집하지 않았다.

병원은 중앙 복구 장치와 이송 승강대, 변전소는 상부 교전 구역을 보여준다. 화면 확보를 위해 위치와 선행 복구 상태를 준비했으므로 정상 플레이 완주의 증거로 사용하지 않는다. 캡처 스크립트는 작업 폴더 상위 `tmp/combat_identity/capture_previews.py`에 있다.
