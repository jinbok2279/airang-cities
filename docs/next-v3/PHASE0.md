# 아이랑 NEXT V3 — Phase 0 기록

2026-12-18 · Claude · 운영 반영 없음 (사용자 최종 승인 전 운영 배포 금지)

## 1. 브랜치·주소·되돌리기

| 구분 | 이름 | 내용 |
| --- | --- | --- |
| 운영 | `main` (용인 운영 1.0.87) | 변경 없음 |
| 되돌리기 지점 | `backup/ops-before-next-20261218` (dfb3cc405) | NEXT 작업 시작 전 main. 태그 push가 이 환경에서 막혀 브랜치로 보관 |
| 되돌리기 지점 | `backup/realcity-1.0.88` (b155c9a90) | 밝은 REAL CITY 미리보기 작업 보존 (추가 작업 보류) |
| 개인정보 보완 검증 | `privacy-min` (1.0.89) | 아래 4장. 미리보기 https://privacy.airang-all.pages.dev/yongin/ |
| NEXT 개발 | `next-v3` (privacy-min 기반) | 미리보기 https://next.airang-all.pages.dev/yongin/ · 방문 통계·카카오 SDK 꺼짐 |
| 기존 미리보기 | `preview` 자리 | https://preview.airang-all.pages.dev/ — REAL CITY 판 그대로 |
| 알림 서버 365일 만료 | airang-stats `push-expiry` | 배포 안 함 (검증용) |

미리보기 배포: airang-stats `apppreview.yml`에 자리(slot) 입력 추가 — `preview`(기본) / `next` / `privacy`만 허용. 같은 Cloudflare 프로젝트, 추가 비용 없음, 운영 주소(`*.songgollab.co.kr`) 영향 없음.

되돌리기 방법: 운영은 지금도 main 그대로라 되돌릴 것이 없음. NEXT 운영 반영(Phase 4) 뒤 문제가 생기면 main을 `backup/ops-before-next-20261218`(또는 반영 직전 커밋)으로 되돌린 뒤 cf-apps 배포.

## 2. 전체 기능 대응표 (운영 소스 기준)

기능 ID는 NEXT ARCHITECTURE.md 제안을 따름. 위치: 오늘(홈) / 동네(공간 탐색·동네 생활) / 내 정보 / 빠른 이용(전 메뉴).

| 기존 라우트 | 기능 ID | NEXT 위치 | 데이터 |
| --- | --- | --- | --- |
| `#home` | home.today | 오늘 | brief.json, weather.json |
| (질문창) | home.ask | 오늘 하단 질문창 | 규칙 해석, 서버 전송 없음 |
| `#region` | family.settings | 내 정보 | 휴대폰 저장 |
| `#kid/new`, `#kid/아이ID` | family.settings | 내 정보 | 휴대폰 저장(edu.kids) |
| `#myev/new`, `#myev/일정ID` | education.checklist | 학교 내부 준비물 · 내 정보 | 휴대폰 저장 |
| `#schools` | education.calendar | 학교 외관 · 빠른 이용 | latest.json (나이스) |
| `#school/학교코드` | education.school · education.meal | 학교 내부 학사일정·급식 | latest.json, meals.json |
| `#elite` | education.school | 학교 외관 · 빠른 이용 | elite.json |
| `#kinders`, `#kinder/ID` | education.care | 학교 외관(교육·돌봄) · 빠른 이용 | kinder.json |
| `#cares`, `#care/ID` | education.care | 같음 | childcare.json |
| `#acas`, `#aca/ID` | education.academy | 같음 | academies.json |
| `#premium` (수강료 비교) | education.academy | 같음 | academies.json |
| `#sports` | education.sports | 같음 | sports.json |
| `#vacation` | culture.events | 문화공간 · 방학 시기 오늘 카드 | events.json 외 |
| `#hosp` (의원·병원) | health.hospital | 병원 내부 접수 안내 | hospitals.json |
| `#hospnow`, `#hospnow/구` | health.hospital | 병원 내부 진료 정보 · 오늘 카드 | hospitals.json |
| `#hosp` (약국 탭) | health.pharmacy | 병원 내부 약국 찾기 | hospitals.json |
| `#hosp` (응급실 탭) + 119 | health.emergency | 병원 외관·내부 고정 줄 + 빠른 이용 | hospitals.json |
| `#library` | library.list | 도서관 내부 열람실·대출 안내 | seats.json |
| `#books` | library.books | 도서관 내부 어린이 책 | books.json |
| `#events` | culture.events | 문화공간 내부 공연·체험·전시 | events.json |
| (신규) 주말 계획 | culture.plan | 문화공간 | events.json, weather.json |
| `#bene` | welfare.benefits | 빠른 이용 · 오늘 카드 | benefits.json |
| `#jobs` | region.jobs | 동네 생활 · 빠른 이용 | jobs.json, alio.json |
| `#deals` | region.deals | 동네 생활 · 빠른 이용 | deals.json |
| 성범죄자 알림e (외부 링크) | region.safety | 빠른 이용 | 외부 공식 사이트 |
| `#ad` | region.ad | 동네 하단 ("광고" 표시) | — |
| `#news` | app.news | 내 정보 | — |
| `#about` | app.about | 내 정보 | — |
| `#my` (전체 메뉴) | app.menu | 빠른 이용으로 대체 | — |
| `#admin` (숨김) | — | 숨김 유지 | — |
| 알림 켜기·끄기·종류 | family.notify | 내 정보 | 알림 서버(4장) |
| 홈 화면 추가·공유·카톡 채널 | app.share | 내 정보 · 상단 | — |
| 다른 도시 보기 | region.city | 내 정보 | cities.json |
| `?from=…` 유입 링크, 푸시 알림 링크 | — | 그대로 동작 | — |
| 검색 노출 정적 페이지 `/guide/…`, `/about` | — | 변경 없음 | seo.py |

## 3. 회귀 시험 (next-v3 빌드, 390×844, 공유 링크 `?from=kakao`로 진입)

시험 방법: 실제 빌드 파일을 NEXT 미리보기 주소로 띄우고, 데이터는 저장소 data/yongin 사용. 시험 전 기존 저장값(edu.kids·edu.qm·edu.pushT·edu.meals)을 넣고, 모든 화면을 돈 뒤 같은지 비교.

| 주소 | 결과 | 화면 첫 글자 |
| --- | --- | --- |
| `home` | PASS | 아이랑 용인 by 송골랩 채널 공유 초등 ▾ |
| `region` | PASS | 학교급 · 지역 설정  고른 학교급과 지역의 |
| `edu` | PASS | 아이랑 용인 by 송골랩 채널 공유 초등 ▾ |
| `schools` | PASS | 학교 일정 용인시 전체 · 초등학교 108곳 |
| `school/7751054` | PASS | 갈곡초등학교  초등 · 경기도 용인시 기흥구 |
| `elite` | PASS | 특목·자사고  영재학교·과학고·외고·국제고· |
| `kinders` | PASS | 유치원·어린이집 유치원 어린이집 용인 전체  |
| `cares` | PASS | 유치원·어린이집 유치원 어린이집 용인 전체  |
| `acas` | PASS | 학원·수강료  교육청에 등록된 용인시 학원· |
| `sports` | PASS | 아이랑 운동교실  시에서 운영하는 체육센터  |
| `vacation` | PASS | ❄️ 용인 겨울방학  방학 동안 아이가 갈  |
| `hosp` | PASS | 동네 병원 💬 알려주기  용인의 의원·병원· |
| `hospnow` | PASS | 동네 병원 💬 알려주기  용인의 의원·병원· |
| `hospnow/수지구` | PASS | 동네 병원 💬 알려주기  용인의 의원·병원· |
| `library` | PASS | 도서관 열람실 좌석 인기 도서  열람실 빈자 |
| `books` | PASS | 도서관 열람실 좌석 인기 도서 초등 청소년  |
| `events` | PASS | 아이랑 문화생활 💬 알려주기 공연·축제 15 |
| `bene` | PASS | 놓치기 쉬운 혜택  임신·출산부터 아이 키우 |
| `deals` | PASS | 동네 할인  용인에서 아낄 수 있는 방법을  |
| `jobs` | PASS | 일자리  용인 학교·유치원·어린이집과 공공기 |
| `my` | PASS | 전체 메뉴 학원·수강료 유치원·어린이집 도서 |
| `news` | PASS | 업데이트 소식  써 주시는 분들 의견을 듣고 |
| `about` | PASS | 이용 안내  2026년 10월 · 시범 운영 |
| `ad` | PASS | 광고 라그릴스 셀프바베큐  처인구 포곡읍 · |
| `premium` | PASS | 수강료 비교  교육청에 신고된 수강료로 우리 |
| `kid/new` | PASS | 아이 추가  이름 대신 첫째·둘째 같은 별명 |
| `kid/k1` | PASS | 아이 정보 수정  이름 대신 첫째·둘째 같은 |
| `myev/new` | PASS | 내 일정 추가  이 휴대폰에만 저장돼요. 홈 |
| `kinder/1ecec08d-0be1-b044-e053-0a32095ab044` | PASS | 목록에서 상세 열기 |
| `care/41462000763` | PASS | 목록에서 상세 열기 |
| `aca/3000031036` | PASS | 목록에서 상세 열기 |

- 저장소 값 유지: PASS
- 외부 요청: 없음
- 스크립트 오류: 0

- `#edu`는 main에 없는 주소(REAL CITY 판에만 있음)라 홈으로 이동 — 정상.
- 아직 자동 시험에 없는 것: `#myev/일정ID`(기존 일정이 있어야 함), 푸시 알림을 눌러 들어오는 링크(실기기 필요). Phase 1b에서 추가.

## 4. 개인정보·외부 연결 흐름

| 흐름 | 보내는 곳 | 보내는 것 | 보내지 않는 것 | 변경 (privacy-min) |
| --- | --- | --- | --- | --- |
| 방문 통계 | GoatCounter (외부, 쿠키 없음) | 화면 종류, 버튼 이름, 방문 횟수 구간, 유입 출처(`?from=`). 서비스가 IP·브라우저·referrer·화면 크기를 받음 | 아이 별명·학교·학년·알레르기·일정·질문 | 학교·기관·일정·아이 ID → `school/view` 등으로 가림 |
| 오류 보고 | GoatCounter | 오류 종류(TypeError 등)·파일:줄·버전 | 오류 문장 | 오류 문장 제거 |
| 카카오 SDK | t1.kakaocdn.net | SDK 파일 요청(브라우저 기본 정보) | — | 자동 로드 없앰, 공유 버튼 누를 때만 |
| 공유 링크 | 받는 사람 | 사이트 주소 + 공개 화면 주소(행사·병원·유치원·어린이집·도서관 상세) | 아이·일정·질문 | 변경 없음 (원래 공개 정보만) |
| 알림 구독 | 알림 서버(Cloudflare KV) | 브라우저 알림 주소, 도시, 알림 종류, 등록일 | 이름·위치·아이 정보 | 365일 만료(5장) |
| 아이·일정·설정 | 없음 (휴대폰 저장소 edu.*, 점심 알림용 IndexedDB) | — | — | 변경 없음 |
| 공공데이터 | raw.githubusercontent.com | 데이터 파일 요청(도시 단위) | 개인 조건 | 변경 없음 |
| NEXT 미리보기 | — | 방문 통계·카카오 SDK 꺼짐 (next.* 주소) | — | next-v3 |

검증(privacy-min, 가짜 GoatCounter로 실제 보낼 내용 기록):
- 보낸 화면 주소: `/home`, `/school/view`, `/kid/edit`, `/myev/new`, `/hospnow/수지구`, `/hosp`, `/library/view`, `/kinders`, `/acas`
- 오류 보고 제목: `TypeError @x.js:1 v1.0.89` (오류 문장에 넣은 별명·학교명 없음)
- 기록 전체에 시험용 별명 "첫째비밀"·학교코드: 0건
- 카카오 요청: 앱 연 뒤 0건 → 공유 버튼에 손가락 닿은 뒤 1건

## 5. 알림 구독 365일 만료 설계

- 서버(airang-stats `push-expiry`, 배포 안 함):
  - 새 등록·갱신 때 KV 항목에 `expirationTtl` 365일 → 보내기 작업이 없어도 1년 뒤 자동 삭제
  - 알림을 보내기 전, 등록일(d)이 365일 넘은 구독은 삭제하고 보내지 않음. 날짜를 못 읽는 항목은 지우지 않음(일괄 삭제 사고 방지)
  - 기존: 알림 끄기·알림 서비스 404/410 → 즉시 삭제 (그대로)
- 앱(privacy-min): 알림을 켠 상태로 앱을 열면 30일에 한 번 같은 정보로 다시 등록(edu.pushTouch) → 쓰는 사람은 만료되지 않음. 새로 보내는 정보 없음
- 운영 반영 순서(승인 후): 앱 먼저 → 30일 이상 지난 뒤 서버 배포 (기존 사용자가 갱신 기회를 갖도록)

## 6. 남은 일 (Phase 1a 시작 전)

- 사용자 확인: privacy 미리보기 실기기 확인, 카톡 공유 실제 동작(카카오 도메인 등록이 운영·preview 주소만이라 privacy·next 주소에서는 카톡 대신 휴대폰 기본 공유가 뜸)
- 운영 반영: privacy-min은 사용자 승인 후 main에 합치고 배포 (자동 배포 안 함)
