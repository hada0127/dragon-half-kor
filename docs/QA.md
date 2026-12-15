# v1.4.2 검증 기록

2026-12-15, nyarch-pc Linux x86_64 (Arch Linux 7.2.8, AMD Ryzen 9 7940HS)에서 실행했다.
모든 아래 최종 명령의 종료 코드는 **0**이다. 구조화한 결과는 [qa-results.json](qa-results.json)에 있다.

## 검증 대상 revision

- 버전: v1.4.2
- 소스 트리 SHA-256: `ccc413ef0927da84cd64c92b35048242eefff3c463d9985621fbd591cd9c670e`
- 출력 BIN SHA-256: `00c2bd6854c85258e37c8dbc4fc8a06dff16e46a4ca0c56fa1776ca7cae9ef8d`
- core: 공식 libretro/beetle-pce-fast-libretro `2e08e70fdb558ad865b738d48ffab5b03c4716e7`, `nice -n 15 make SYSTEM_ZLIB=1 -j4 SHARED="-shared -Wl,--no-undefined"` (GCC 16.2.1).
  Linux 기본 link.T는 `vdc` 같은 내부 심볼을 숨기므로 test_intro.py의 ctypes 접근을 위해 version script 없이 링크했다
- BIOS: 헤더 없는 일본 System Card 3.0, MD5 `38179df8f4ac870017db21ebcbf53114`
- Python 3.14.7 venv의 NumPy 2.5.5/Pillow 13.0.0과 ctypes headless frontend를 사용했다. 창/브라우저/실기기 QA는 아니다.
- 패키지 도구: xdelta 3.3.0 (Arch extra 패키지 바이너리). chdman은 이 호스트에 없어 CHD 생성·적용 검증은 이번에 하지 않았다.

소스 트리 hash는 tools/text/font/art 직속의 .py/.asm/.tsv/.bdf/.txt/.png 파일을 경로순으로 정렬하고,
각각 `상대 경로 + NUL + 파일 바이트 + NUL`을 SHA-256에 넣어 계산했다.
문서·스크린샷·릴리스 ZIP은 이 소스 hash에 포함하지 않는다.

## 실행 명령과 실제 출력

`CORE=.work/pce-core/mednafen_pce_fast_libretro.so`,
`DISC=.work/ko.cue`, `BIN=.work/ko.bin`, `SYS=.work/system`으로 아래 인자를 사용했다.

```sh
.work/venv/bin/python tools/test_intro.py "$CORE" "$DISC" "$SYS" "$BIN" --shots .work/v142-shots
```

```text
PASS: 87 outlined captions at fixed Y=219 (volcano Y=147) across 136/160/224-line modes
PASS: 17850 output frames matched ink and outline; peak 16/16 sprite units
PASS: full boot; 87 captions matched pixels; zero VRAM/palette collisions; resident fonts preserved; Korean title prompt loaded
```

test_intro.py가 타이틀 RUN의 색 번호 13과 N 오른쪽 세로획 3×8픽셀을 검사했다. 일본판 RUN과의 RGB 대조는 v1.4.1 결과이며 이번에는 다시 하지 않았다.
v1.4.2는 리소스 3의 0xF200~0xFD7F(비나 공주 이름판 여섯 블록)만 v1.4.1과 다르다. [이름판 화면](screenshots/opening-nameplate.png)은 같은 빌드를 새로 부팅해 162초(frame 9720)에 찍었고 격자·테두리 없이 글자만 보인다.

83개는 하단 Y=219, 화산 장면 4개는 인물 위 Y=147에 고정했다. 스프라이트 제한을 켰다. 이전 SATB가 화면에 나오는 한 프레임 차이를 반영해 실제 RGB565의 흰 글자와 검은 테두리를 전수 대조했다. 87개 각각 중간에 끊기지 않았고 자막 줄의 16px 스프라이트 수는 배우 포함 최대 16개였다. 자막이 없는 줄의 원본 자체 초과 여부는 검사 대상에서 제외했다.

일본판과 한글판을 각각 새로 부팅해 182·214·350초 표본의 2배 캡처에서 자막 위 438행의 RGB 데이터를 비교했다. 세 장면 모두 차이가 0이었다. 전체 장면의 원본 픽셀 일치를 뜻하지 않는다.
장면이 바뀌는 동안 같은 자막이 사라졌다가 재등장하지 않도록 표시 시간을 조정했다. 비나 공주 인터뷰 마무리와 피아의 응답은 각각 둘로 나눴다.

새 부팅부터 30,000 frames를 재생했다. 자막 87개 모두 CPU가 만든 sprite pixels와 기준 글꼴을 비교했다.
실제 표시 영역의 BG/배우/palette 충돌은 6-frame 간격, 상주 글꼴은 60-frame 간격으로 확인했고 타이틀 시작 안내의 패턴·색도 검사했다.

```sh
.work/venv/bin/python tools/test_gameplay.py "$CORE" "$DISC" "$SYS" "$BIN" --field-state .work/v142-field.state --shots .work/v142-shots
```

```text
PASS: normal boot -> field; 8px Korean menus; quest/use/discard; SRAM save/load restored 999 -> 300
PASS: field encounter, battle inputs and messages; resident Korean fonts preserved
```

새 부팅 → 파티/설정 → 필드 대사/카드 이동 → 퀘스트/사용/버리기/시스템 → 저장·로드 → 필드 조우 전투를 실행했다.
저장 후 소지금을 RAM 치트로 999로 바꾸고 게임의 불러오기를 실행해 저장값 300으로 복원됨을 검사했다.
8px HUD font도 실제 VRAM에서 비교했다.

```sh
.work/venv/bin/python tools/test_endings.py "$CORE" "$DISC" "$SYS" "$BIN" .work/v142-field.state --shots .work/v142-shots
```

```text
PASS: ending stages 10/11/12/13, credits and final scene; resident Korean fonts preserved for 600 seconds
```

위에서 만든 같은 빌드의 필드 상태에서 CPU/RAM 치트로 네 파티의 엔딩 분기에 진입했다.
기존 IRQ callback을 비운 뒤 원래 CD loader로 엔딩 모듈을 읽었다. 36,000 frames 동안
네 승리 그림, 크레딧과 마지막 장면을 재생하고 120-frame 간격으로 한글 font/code 메모리를 대조했다.
정상 게임 완주나 보스전 통과를 가장한 결과가 아니다.

같은 CUE로 다음 검증도 수행했다. 이번에는 CHD를 만들지 않았다.

```sh
.work/venv/bin/python tools/test_render.py "$CORE" "$DISC" "$SYS/syscard3.pce" .work/jp.bin "$BIN"
```

```text
full boot: six font banks loaded from CD
16x16 542 glyphs executed and matched
12x12 542 glyphs executed and matched
particles: 564 CPU cases matched (all syllables, both suffix forms, spaces, digits)
```

CD에서 글꼴 6 banks를 읽은 뒤, CPU PC/RAM 치트로 모든 542음절을 두 크기로 출력해 1,084개 bitmap을 비교했다.
조사는 모든 음절의 받침, 다섯 조사의 양쪽 형태, 공백과 숫자 독음의 564 cases를 검사했다.

## 디스크·배포 패치 검증

```sh
.work/venv/bin/python tools/release.py .work/jp.bin "$BIN" .work/jp.cue releases/v1.4.2
```

```text
PASS: 5338 matching mirror sectors; 46 original tail differences preserved; 785 changed/extended sectors with valid EDC/ECC; all audio unchanged
PASS: xdelta round trip matched tested disc
```

원본 전체 BIN SHA-256, 미러의 원래 차이, 모든 수정/추가 sector의 EDC/ECC, 오디오/pregap의 바이트 보존을 검사했다.
xdelta를 다시 decode한 BIN은 위의 최종 BIN SHA-256과 일치했다.

```sh
python3 releases/v1.4.2/apply.py .work/jp.bin .work/v142-applied
sha256sum '.work/v142-applied/Dragon Half (Korean v1.4.2).bin'
```

```text
PASS: patch applied and output SHA-256 verified
00c2bd6854c85258e37c8dbc4fc8a06dff16e46a4ca0c56fa1776ca7cae9ef8d  .work/v142-applied/Dragon Half (Korean v1.4.2).bin
```

원본 BIN을 배포 패치 적용 도구에 입력해 원본 해시 검사·패치·출력 검증을 통과했다.
CHD 입력 경로와 CHD 생성·재추출은 chdman이 없어 이번에 검증하지 않았다. 릴리스에는 게임 이미지와 BIOS를 넣지 않았다.

## 화면 증거

[타이틀](screenshots/title.png) · [화산 장면](screenshots/opening-volcano.png) · [비나 소개판](screenshots/opening-banner.png) · [비나 공주 이름판](screenshots/opening-nameplate.png) · [인트로 자막](screenshots/opening-caption.png) · [136줄](screenshots/opening-interview.png) · [160줄](screenshots/opening-field.png) · [타이틀 비교](title-comparison.html) · [배우 보존](screenshots/opening-actor.png) · [먼지구름](screenshots/opening-cloud.png) · [최장 자막](screenshots/opening-long.png) · [방송 안내문](screenshots/broadcast-card.png) ·
[필드 메뉴](screenshots/field-menu.png) · [설정](screenshots/options.png) · [전투](screenshots/battle.png) ·
[밍크 엔딩](screenshots/mink-ending.png) · [마나 엔딩 효과 글자](screenshots/mana-ending.png) · [마지막 장면](screenshots/final-scene.png)

## 범위와 한계

플레이어용 대사/아이템/퀘스트/메뉴/크레딧과 발견한 타이틀·필드·전투·엔딩 그림 글자, 음성 인트로 자막을 반영했다.
일반 문자열 850곳·8px 문자열 16곳·자막 87개라는 수치는 교체 수이며 그 자체가 화면 검증이나 완료율의 근거는 아니다.
문자열의 원래 byte/control 경계를 유지하므로 일부 표현은 짧게 옮겼다.

실제 PC엔진 하드웨어, 다른 에뮬레이터의 인트로 타이밍, 모든 랜덤 의뢰·아이템 조합의 완주는 미검증이다.
원래 일본어 음성과 음악은 보존하며, 브랜드명과 실제 RUN 버튼 이름도 유지한다.
