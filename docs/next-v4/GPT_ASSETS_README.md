# AIRANG NEXT V4 — 전체 이미지 자산 (Claude 전달용)
작성일: 2026-12-18

## 전달 상태
클로드 V4 요청 이미지 30/30개 제작 완료.
- 배경 WebP 4장.
- 3D 아이콘 PNG 26종 (각 512×512, RGBA 투명 배경).
- 추가 파일: 미리보기 JPG 2개, README.md, manifest.csv, SHA256SUMS.txt.
- 기존 1차 패키지의 11개 자산은 원본 바이트 그대로 유지했다.
- 이 패키지는 디자인 자산 전달용이며 라이브 서비스 구현·배포 완료를 의미하지 않는다.

## 배경 파일 (루트)
| 파일 | 납품 규격 | 적용 |
|---|---|---|
| hero-nx-city-night.webp | 1448×1086 | 야간 홈 |
| hero-nx-city-dusk.webp | 1448×1086 | 저녁 홈 |
| hero-nx-city-wide.webp | 2400×1200 | PC용 와이드 홈 |
| hero-nx-health_hospital-night.webp | 900×538 | 야간 건강·병원 메뉴 |

## 아이콘 (icons/)
| 순위 | 파일명 (확장자 .png) |
|---|---|
| 1 | pharmacy, emergency, phone_call, map_pin, event_festival, book_open, notification_bell, share, job_briefcase, deal_tag |
| 2 | swim, fitness, toy_play, amusement, school_cap, pencil_note, stats_chart, lock_privacy, card_voucher, baby, moon_night, snowflake_vacation |
| 3 | megaphone, chat_bubble, home_house, microphone |

## Claude 적용 요구
1. V4 확정 UI 레이아웃 및 기존 전체 기능, 실제 데이터, 메뉴 링크를 유지한다. 이 이미지는 부족한 자산을 추가하는 용도다.
2. 기존 밝은 아이보리/민트의 3D 재질, 일관된 소프트 섀도우를 유지한다. 추가 디자인 재해석 금지.
3. 아이콘 파일에는 기능을 부여하지 말고 기존 링크/버튼 요소에 배치한다. 접근성 라벨은 텍스트/aria-label로 별도 제공한다.
4. 도시 배경은 반응형 화면에서 object-fit 및 핀 오버레이 좌표를 검증한다. PC와 모바일의 크롭에 따라 핀 정렬을 조정한다.
5. 낮·저녁·밤 전환 시 텍스트 대비와 히어로 위치를 확인한다. 전환 때문에 레이아웃이 이동하지 않도록 한다.
6. 기존 사용자 기능, 로컬 저장, 개인정보 처리 원칙을 변경하지 않는다.
7. 두 개의 PREVIEW.jpg는 확인용이며 실제 UI 에셋으로 쓰지 않는다.
8. QA: 파일 경로와 대소문자, 깨짐/투명 배경, 낮·저녁·밤 표시, 모든 메뉴 클릭, 모바일/PC 대응, 이미지 로딩 및 기존 기능 회귀를 실기기에서 확인한다.

## 검증 및 제한
- 30개 자산의 정확한 이름, 크기, 형식, 아이콘 알파 채널을 자동 확인했다.
- 와이드 배경 생성 원본은 1774×887이며 납품 규격 2400×1200으로 리샘플링했다. 생성된 다른 배경도 요청 규격에 맞추어 인코딩했다.
- 도시와 병원 배경은 기존 조망을 참조한 생성 이미지이며 정밀 지도 또는 실제 건물 사진이 아니다. 시간대별 건물과 핀 좌표의 픽셀 단위 일치는 보증하지 않는다.
- 실제 V4 코드 연동 및 검증은 Claude 담당이다.
- manifest.csv: 규격 및 SHA-256. SHA256SUMS.txt: 납품된 30개 이미지 체크섬.
