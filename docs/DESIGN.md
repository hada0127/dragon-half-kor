# 디스크·문자·그래픽 구조

## 원본과 CD 레이아웃

원본과 출력의 정확한 SHA-256은 releases/v1.2.0/manifest.json에 있다.
빌드 대상은 사용자 소유 일본판 CHD에서 추출한 단일 BIN이며, build.py는 트랙 2 payload 해시를 검사한다.

- 트랙 2: raw BIN sector 3590, MODE1/2352, 5384 user sectors.
- 트랙 22: raw sector 165345, 원본 5235 sectors. 트랙 2의 짧은 미러다.
- 트랙 22의 user sectors 5142–5187은 원래부터 다른 46 sectors이므로 원본 그대로 보존한다.
- 마지막 트랙을 5384 sectors로 늘린다. 기존 오디오 트랙과 pregap의 위치·바이트는 바뀌지 않는다.
- 수정·추가한 MODE1 sector의 EDC/ECC를 다시 만든다. 출력 BIN은 401554608 bytes다.

아래 오프셋은 모두 **raw sector header를 제외한 트랙 2 user payload 기준**이다.
원본의 첫 sector에 들어 있는 BIOS 저작권/제작진 자료와 0x9A51xx/0x9CD1xx의 개발용 DOS 문서 잔재는
플레이어에게 표시되는 게임 대사가 아니다. 임의로 바꾸지 않는다.

## 메모리와 한글 출력

| 위치 | 용도 |
| --- | --- |
| 0x11000–0x12FFF → bank $80:$4000–$5FFF | 상주 공통 루틴 |
| banks $81–$83:$6000–$BFFF | 교체되는 실행 모듈 |
| 0x1000 → bank $84:$C000 | bootstrap, $C600에 추가 로더 |
| Super CD RAM banks $68–$79 | 원래 게임 리소스, 필드 진입 뒤 자막 데이터가 있던 $78/$79도 재사용 |
| banks $7A–$7C, $7D–$7F | 각각 16px/12px 한글 글꼴과 추가 코드 |
| $7C:$C400–$CBFF | 자막이 잠시 빌려 쓰는 VRAM의 원래 2KB 백업 |
| $7C:$CC00–$D7FF | 자막 코드 공간 |
| $7C:$D800/$DB00 | 받침 lookup / 조사별 두 형태의 글자 코드 |
| $7C:$DC00/$DD00/$DE00 | 한글 renderer / 조사 전처리 / 기존 프린터 출력 준비 |
| $7C:$DF00 이후 | 조사·자막 실행 상태 |
| $7F:$C400–$CBFF | 자막용 스프라이트 패턴 버퍼 |

현재 대사 글꼴은 542음절이다. **최대 544음절**이며 큰/작은 글꼴 모두 음절당 32 bytes를 예약한다.
정렬한 음절 i의 코드는 `F0+i//128, 80+i%128`이다.
글꼴 48KB는 user sector 5234–5257에, 자막 데이터 16KB는 5258–5265에 들어간다.
bootstrap에서 $7A–$7F와 $78/$79로 읽은 뒤에만 자막 hook을 설치한다.

기존 폰트 경로 $4F5B/$55C1이 MPR6를 $7C로 바꾸어 renderer를 호출한다.
renderer는 MPR5로 글꼴을 읽고 복원한다. 실행 중인 $C000 bank 자체를 다른 글꼴 bank로 바꾸면 안 된다.
12px 글꼴은 원래 프린터처럼 앞 네 bytes를 비우고 한 비트 오른쪽으로 이동한다.

문자열의 원래 바이트 길이와 NUL/줄바꿈/제어코드 위치를 보존하고, 남는 자리는 전각 공백으로 채운다.
`{은}/{이}/{을}/{과}/{아}`는 `F6,pair_id`의 두 bytes로 저장한다.
$4F4F의 cache lookup 호출을 $4F70으로 우회하여 cache hit일 때도 먼저 조사와 받침을 처리한다.
공백 뒤에도 받침을 유지하고, 숫자는 한국어 독음의 받침을 사용한다.

## 단일 바이트 8px HUD

이 인코딩은 위의 Shift-JIS 두 바이트 문자열과 별개다. 전각 문자열 검사만으로는 누락된다.

- text/hud.tsv의 퀘스트·시스템·네 파티 이름, 총 16곳을 고정 길이로 바꾼다.
- 이름 테이블은 0x9C400, 0xA3997, 0x72FA36의 연속된 네 이름 묶음이다.
  짧은 `ﾏﾅ` 바이트열은 명령어에도 나타나므로 이름 묶음 안에서만 교체한다.
- 한국어 13글자는 기존 소문자 영역 $60–$7F를 사용한다.
- 고정 그림 글자 $80–$92의 렙/경/힘/방, 가멜, 사용, 버리기, 체력도 다시 그린다.
  HP bar 등 $93 이후의 다른 패턴은 보존한다.
- 필드 package 0x7A800의 resource 43은 7680 bytes, 전투 package 0x735000의 resource 6에도 같은 규칙을 적용한다.

## 인트로 자막

text/intro.tsv에 음성 기록 기준 시작·끝 시각, BG가 사용하지 않는 예비 VRAM 주소와 번역을 둔다.
갈무리11로 83개 자막을 12px 높이, 최대 224px 폭으로 조판한다. 공백과 좁은 문장부호는 4px, 나머지 ASCII는 8px, 한글은 12px다.
각 줄의 8×12 조각을 중복 제거해 $78에 673개 저장한다(최대 682개). $79의 64-byte 레코드는 8-byte 헤더와 조각 포인터 28개로 구성된다. 메인 542음절 사전과 독립적이다.
59.82fps와 검증 core의 부팅 로더 오프셋 80 frames를 사용한다. 실제 하드웨어 타이밍은 미검증이다.

인트로 전체 BAT 조사에서 BG가 사용하지 않는 2KB 창 8개(VRAM byte $B800–$F7FF)를 확인했다.
매 frame의 원래 배우 목록을 보고 사용 중이지 않은 창을 고른다. 모두 사용 중이면 해당 자막의 예비 창도 확인한다.
자막이 바뀌거나 그림을 새로 읽기 전에는 백업을 복원한다. 화면 밖 준비용 배우와 실제 표시 영역은 QA에서 구분한다.

- $40CD: 기존 난수 tick 호출을 보존하면서 자막을 갱신한다.
- $43CB: 원래 VRAM 목적지 설정 전에 자막 패턴을 복원하고 원래 A/X로 BIOS $E0AE를 호출한다.
- $4C37: 원래 스프라이트 업로드도 가로챈다. 새 배우가 자막 창을 사용하면 먼저 복원한다.
- 공통 $4F80 thunk는 P, A, MPR6를 보존한다. dispatcher는 저장한 stack의 caller high byte로 경로를 구분한다.
- 자막 스프라이트 7개를 먼저 쓰고 원래 배우를 뒤로 7칸 옮긴다. 원래 RAM 배우 목록은 수정하지 않는다.
- palette 15는 인트로 배우가 사용하지 않는다. 투명 0 / 검은 테두리 1 / 흰 글자 3을 사용한다.
- $7F:$CB00–$CB1D에 위아래 행을 합친 28바이트와 양끝 0을 둔다. 좌우 비트를 이웃 조각에서 가져와 1px 테두리를 완성한다.
- 16px 스프라이트 안에 12px 글자 칸을 위아래 2px씩 띄워 넣는다. SAT Y는 113 + 화면 높이/2로 계산해 136·160·224줄 모드에서 캡처 기준 Y=172로 맞춘다.
- VRAM 작업 중인 $98 flag를 존중한다. 인트로 모듈에서 나가면 자막을 끄고 필드 리소스의 $78/$79 재사용을 허용한다.

HuC6280의 zero page는 $2000에 있다. `sta $0002`처럼 쓰면 assembler가 ZP store로 줄이므로
영상 I/O는 `sta !$0002` 등 **강제 absolute operand**를 사용한다.

## 압축과 그림 글자

`tools/inventory.py`로 sector 경계의 121 packages / 846 resources를 찾았다. 사용하지 않는 개발 잔재도 포함할 수 있다.
package는 4-byte resource offsets 표로 시작한다. 각 resource는 packed size 2, decoded size 2, codec 1의 헤더를 갖는다.
codec 0은 raw, codec 3은 MSB-first LZ다. 12-bit distance와 짧거나 확장된 length를 사용한다.
`tools/pack.py`는 모든 재압축 payload의 round trip을 확인한다.

BG 8×8은 32 bytes, sprite 16×16은 128 bytes다. 전면 CG에는 **8192-byte 64×64 BAT**가 먼저 들어가는 경우가 많다.
별도 BAT/패턴 resource인 경우도 있으므로 크기만 보고 해석하면 안 된다.
스프라이트 글자는 애니메이션 사본, 다른 palette의 사본, 부분 그림 안에 중복될 수 있다.

| Package | 실제 읽기 영역 끝 | 결과 bytes / 예산 | 변경 |
| --- | --- | --- | --- |
| 0x1D000 | 0x2E000 | 68614 / 69632 | 회사 로고 아래 제공 |
| 0x2E800 | 0x4D000 | 123575 / 124928 | 비나 소개판, 팬들의 외침 두 그림, 방송 안내문 |
| 0x4D800 | 0x6A000 | 115475 / 116736 | 타이틀 세 사본, 저작권 두 사본, 시작 안내, 두근 효과 |
| 0x7A800 | 0x90800 | 89700 / 90112 | 이동/도구/HUD, 위험 간판 |
| 0x735000 | 0x73D000 | 5837 / 32768 | 전투 무대·대결·체력·8px HUD |
| 0x9E1000 | 기존 package 0x3E95 bytes | 14558 / 16021 | 인원·파티·설정·확인 화면 |
| 0x9E9000 | 0x9FF000 | 84155 / 90112 | 네 파티 승리 문구, 밍크 sprite 사본, 휘청 효과 |

예산은 **실제 CD loader의 sector 수**로 정한다. 다음에 알려진 파일의 시작을 빈 공간으로 간주하지 않는다.
설정의 가변 값은 정적 BAT와 별도로 0x6D800 모듈의 즉시 tile 쓰기를 수정한다.
ImageGen으로 원작 로고를 참고해 그린 art/title.png(256×80)를 색 번호 8·12·15로 변환해 세 곳에 넣는다.
타이틀의 `RUN`은 실제 버튼 이름이며, MICRO CABIN/STUDIO HARD 같은 브랜드와 원래 오디오·저작권은 유지한다.

## 검증과 참고

재현 명령·정확한 출력 hash·검증 범위는 [QA.md](QA.md)에 있다.
850곳의 일반 문자열, 16곳의 8px 문자열, 83개 자막이라는 수치는 교체 수이며 완료율 계산식이 아니다.
전체 바이트 검증, CPU glyph 검증, 새 부팅·메뉴·전투·엔딩 화면을 별도로 확인한다.

- hada0127/seiya-monogatari-kor, `9394ba92d06609c4ac821d93ec893a1842ddcb25`:
  HuC6280 assembler, BDF 처리와 headless 검증 방식을 참고했다.
- hada0127/gs-mikami-kor, 확인한 `a920e0e`:
  retro.py, hudis.py, cdimg.py, bdf.py를 가져와 이 프로젝트에 맞게 수정했다.
- QA core: [libretro/beetle-pce-fast-libretro](https://github.com/libretro/beetle-pce-fast-libretro),
  `2e08e70fdb558ad865b738d48ffab5b03c4716e7`.
- BIOS 인터페이스 참고: [System Card 자료](https://www.zeograd.com/download/pce_bios.html).
