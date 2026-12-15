# 드래곤하프 한글화

PC엔진 Super CD-ROM² 일본판 『드래곤하프』 한글 패치 v1.4.2.
대사·아이템·퀘스트·메뉴·크레딧, 음성 인트로 자막과 타이틀·설정·필드·전투·엔딩의 그림 글자를 한국어로 바꾼다.
원래 음성·음악과 브랜드 표기는 유지한다. 게임 이미지와 BIOS는 포함하지 않는다.

[패치 묶음](releases/dragon-half-ko-v1.4.2.zip) · [적용 안내](releases/v1.4.2/README.txt) · [검증 기록](docs/QA.md)

v1.4.2에서 오프닝 [비나 공주 이름판](docs/screenshots/opening-nameplate.png)의 격자 상자를 없애고 원본 이름판의 글자색(6)과 1px 테두리(4)로 글자만 남겼다.

v1.4.1에서 [시작 안내](docs/screenshots/title.png)의 잘린 N을 복원하고 일본판 RUN과 같은 색과 굵기로 한글을 그렸다.

v1.4.0에서 자막을 하단으로 내렸다. 화산 장면은 인물 바로 위에 표시한다. 로고 가로획을 얇게 하고 ‘래’의 ㅐ 끝을 다듬었다. 비나 소개판의 ‘완벽한 공주!’도 번역했다.

v1.3.0에서 로고의 세로획을 수직으로 세우고 가로획과 곡선 끝을 다듬었다. 컷신의 인물이 사라지지 않도록 자막을 화면 상단에 고정했다.

v1.2.0에서 자막의 검은 띠를 없애고 글자에 1px 테두리를 넣었다. 세 화면 모드에서 자막 높이를 통일했다. [타이틀 두 장면 비교](docs/title-comparison.html)

v1.1.0에서 [오프닝 자막](docs/screenshots/opening-caption.png)을 8px에서 12px로 키우고 [한글 타이틀](docs/screenshots/title.png)을 새로 그렸다.

## 패치 적용

본인 소유 일본판 BIN 또는 CHD가 필요하다. Python 3, `xdelta3`, CHD 입력에는 `chdman`을 준비한다.
macOS에서는 `brew install xdelta rom-tools`로 설치할 수 있다.

```sh
python3 releases/v1.4.2/apply.py 'Dragon Half (Japan).chd' .work/korean
```

출력 CUE를 Super CD-ROM² 에뮬레이터에서 실행한다. 원본 BIN·패치·출력 BIN의 SHA-256을 자동 검증한다.
지원하는 원본과 출력 해시는 [manifest.json](releases/v1.4.2/manifest.json)에 있다.
이전 에뮬레이터 저장 상태는 새 글꼴 로드를 건너뛰므로 CUE에서 새로 부팅한 뒤 게임 내 저장을 불러온다.

## 소스 빌드

```sh
python3 -m venv .work/venv
.work/venv/bin/pip install -r requirements.txt
chdman extractcd -i 'Dragon Half (Japan).chd' -o .work/jp.cue -ob .work/jp.bin
.work/venv/bin/python tools/build.py .work/jp.bin .work/ko.bin
```

출력 BIN을 참조하도록 원본 CUE의 FILE 이름을 바꾼다. 출력 파일은 덮어쓰지 않는다.
한글 글꼴과 자막을 마지막 데이터 트랙에 넣으며 기존 오디오 트랙의 시작 위치와 내용은 보존한다.

- 번역: [ko.tsv](text/ko.tsv), [dialogue.tsv](text/dialogue.tsv), [credits.tsv](text/credits.tsv), [hud.tsv](text/hud.tsv), [intro.tsv](text/intro.tsv)
- 구조·그림 글자 위치·메모리 계약: [DESIGN.md](docs/DESIGN.md)
- 글꼴: 갈무리, SIL OFL 1.1 ([라이선스](font/Galmuri-LICENSE.txt))

## 자동 검증

검증에는 공식 [Beetle PCE Fast](https://github.com/libretro/beetle-pce-fast-libretro) libretro core와
헤더 없는 일본 System Card 3.0 BIOS가 필요하다. BIOS는 `.work/system/syscard3.pce`에 별도로 둔다.
아래 예시는 `.work/ko.cue`가 `.work/ko.bin`을 참조한다고 가정한다.

```sh
.work/venv/bin/python tools/test_disc.py .work/jp.bin .work/ko.bin
.work/venv/bin/python tools/test_render.py .work/pce-core/mednafen_pce_fast_libretro.dylib .work/ko.cue .work/system/syscard3.pce .work/jp.bin .work/ko.bin
.work/venv/bin/python tools/test_intro.py .work/pce-core/mednafen_pce_fast_libretro.dylib .work/ko.cue .work/system .work/ko.bin
.work/venv/bin/python tools/test_gameplay.py .work/pce-core/mednafen_pce_fast_libretro.dylib .work/ko.cue .work/system .work/ko.bin --field-state .work/field.state
.work/venv/bin/python tools/test_endings.py .work/pce-core/mednafen_pce_fast_libretro.dylib .work/ko.cue .work/system .work/ko.bin .work/field.state
```

인트로와 게임 메뉴 검사는 새 부팅에서 진행한다. 엔딩 검사는 CPU/RAM 치트로 네 분기에 진입한다.
실제 PC엔진 하드웨어와 모든 랜덤 퀘스트·아이템 조합의 완주를 검증한 것은 아니다.

## 레퍼런스

hada0127의 [성야물어](https://github.com/hada0127/seiya-monogatari-kor)와
[GS 미카미](https://github.com/hada0127/gs-mikami-kor)를 참고했다.
HuC6280 조립기, BDF 글꼴 처리, CD 섹터 처리와 headless 에뮬레이터 검증 방식의 출처·적용 범위는 DESIGN.md에 기록했다.
