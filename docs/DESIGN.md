# 구조와 진행 상태

최종 완료 전 작업 기록. 아래 수치는 전체 범위 완료율이 아니다.

## 원본과 CD

- 사용자 제공 `Dragon Half (Japan).chd`, SHA-256
  `987f31f9f57bde9954a8b59acf51f75541c8f2496ae6d19e0be6620e63c2a353`.
- `chdman extractcd` 단일 BIN SHA-256
  `a3936911bc4867a1ad545085837696f0b5a3df4eef82c14da2b82281d9a8e459`.
- MODE1/2352 트랙 2: BIN sector 3590, user sectors 5384.
  그 2048-byte user payload만 연결한 SHA-256:
  `774037ac29b20de04192084197db8e1bc40212b9c5dc6e55c22a57bcb23b038c`.
- 트랙 22: BIN sector 165345, 원본 5235 sectors. 트랙 2의 짧은 미러.
  새 글꼴을 담기 위해 트랙 2와 같은 5384 sectors까지 확장한다.
  마지막 트랙만 확장하므로 기존 오디오 트랙 시작 위치는 바뀌지 않는다.
- 모든 변경 MODE1 sector의 EDC/ECC를 다시 계산한다 (`tools/cdimg.py`).

## 메모리와 한글 출력

- $80: 공통 루틴. 트랙 2 0x11000–0x12FFF → CPU $4000–$5FFF.
- $81–$83: 전환되는 실행 모듈. 설정 모듈은 0x6D800 → CPU $6000.
- $84: 최초 bootstrap. 0x1000 → CPU $C000.
- Super CD RAM $68–$79: 원본 그래픽/리소스. 현재 확인한 부팅·설정·필드에서는
  $7A–$7F를 사용하지 않는다. **모든 게임 모드에서 보존되는지는 추가 검증 필요.**
- 한글은 정렬한 음절 순서 i를 `F0+i//128, 80+i%128`로 인코딩한다.
  큰 글꼴은 $7A–$7C, 작은 글꼴은 $7D–$7F에 32 bytes/음절.
- renderer는 $7C:$DC00, 출력 준비는 $7C:$DE00에 있다.
  이 코드 자리와 겹치지 않도록 최대 음절 수 736. 현재 542음절.
- 글꼴/renderer 전체 48KB를 비어 있던 user sector 5234부터 24 sectors에 넣고
  bootstrap $C600에서 BIOS CD_READ로 한 번 읽는다.
- 원본의 BIOS font 호출 경로 $4F5B/$55C1을 갈아낀다.
  MPR6를 $7C로 임시 전환하고, renderer는 MPR5로 글꼴을 읽는다.
  호출자가 실행 중인 bank를 바꾸지 않도록 구분한다.
- 12px 글꼴은 원본처럼 앞 4 bytes를 비우고 한 비트 오른쪽으로 민다.
- 문장별 원래 바이트 수와 NUL/제어코드 위치를 보존한다. 남는 칸은 전각 공백이다.
  문법상 조사와 줄나눔/공백이 어색한 곳은 실화면에서 계속 교정해야 한다.

## 그래픽 리소스

- `tools/inventory.py`: sector 경계의 pointer table과 압축 헤더를 검사해
  121 packages / 846 resources를 찾았다. 이 중 원본 개발 잔재가 포함될 수 있다.
- 4-byte resource offsets. 각 payload 헤더: packed size 2, decoded size 2, codec 1.
  codec 0은 raw, 3은 MSB-first LZ (12-bit backward distance).
  distance 0은 16–286 bytes의 raw run. `tools/pack.py`.
- 설정 UI package 0x9E1000, 길이 0x3E95. resource 1의 타일 글꼴과
  resources 4–7의 32×28 BAT를 다시 만든다.
  원래 전각 타일 slot 56–59는 숫자 1–4라 코드와 호환하도록 유지한다.
- 설정 값은 $6325, $63E9, $6423, $6649–$69F1의 즉시 타일 쓰기이므로
  정적 BAT뿐 아니라 해당 값들도 함께 바꿔야 한다 (`art.patch_dynamic`).
- 현재 설정 package는 16021 → 14608 bytes로 원래 영역 안에 재압축된다.
- 다음 조사 대상: 0x07A800의 자원 37(초상화 이름), 41(Point), 43/45(8px font/icons),
  99(그림 속 간판), 전투 0x735000, 타이틀/오프닝 0x01D000/0x02E800/0x04D800,
  엔딩 0x9E9000. 원본 브랜드/저작권 표기와 일반 게임 UI는 구분해 기록한다.

## 수행한 검증

- 850곳의 문자열 교체, 542음절. 이름/아이템, 퀘스트, 필드/전투 메시지,
  설정, 크레딧과 디스크 뒤쪽 문자열을 포함한다. 사용되지 않는 코드의 문자열도 있을 수 있다.
- 원본 인트로부터 인원 선택까지 자동 진입.
- 한글 빌드의 전체 부팅 → 인원/파티/설정 → 필드 대사 → 이동 → 전투 메시지 진입.
- 설정의 인원/파티/컴퓨터 참가/가변 옵션 한글 화면 확인.
- `tools/test_render.py`: 새 디스크 부팅에서 글꼴 6 banks가 실제 CD로부터 읽혔음을 대조.
  542×2 glyph calls를 CPU PC/RAM cheat로 실행해 큰/작은 글꼴 모두 정확히 일치.
  출력: `full boot: six font banks loaded from CD`,
  `16x16 542 glyphs executed and matched`, `12x12 542 glyphs executed and matched`.
- QA core: 공식 libretro/beetle-pce-fast-libretro checkout을 `make SYSTEM_ZLIB=1 -j6`로 빌드.
- 부분 화면이 정상이어도 모든 대사/그래픽 및 전체 게임이 검증된 것은 아니다.

## 남은 완료 조건

- 필드/전투 8px 글꼴, 아이콘 설명/영문 장식, 초상화 이름, 타이틀/그림 속 글자 모두 조사·교체.
- 음성만 있는 오프닝/엔딩 대사 여부 확인, 필요한 한국어 자막 구현.
- 실제 쓰는 모든 텍스트 목록의 누락·잔류 일본어·조사·줄넘침 검사.
- 모든 모드/파티/퀘스트/전투/승패/저장·로드/최종 보스/엔딩 자동 QA.
- 모든 과정의 $7A–$7F font/renderer 무결성 검사.
- CD mirror/EDC/ECC/오디오 무변경 검사, xdelta 및 CHD 왕복 검증, 최종 배포 안내.

## 레퍼런스

- hada0127/seiya-monogatari-kor, commit `9394ba92d06609c4ac821d93ec893a1842ddcb25`:
  글꼴 비트맵, HuC6280 assembler, 에뮬레이터를 이용한 검증 방식.
- hada0127/gs-mikami-kor, 확인한 commit `a920e0e`:
  `retro.py`, `hudis.py`, `cdimg.py`, `bdf.py`를 처음 가져와 이 프로젝트에 맞춰 사용.
  원래 작업 트리는 다른 세션이 정리했으며 이 프로젝트의 분석 자료는 `.work/`에 독립 보관.
- [Beetle PCE Fast 공식 저장소](https://github.com/libretro/beetle-pce-fast-libretro)
- [System Card BIOS 자료](https://www.zeograd.com/download/pce_bios.html)
