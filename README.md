# 드래곤하프 한글화

PC엔진 Super CD-ROM² 『드래곤하프』 일본판의 한글 패치 개발 저장소.

**개발 중. 전체 한글화가 완료된 배포판은 아직 없다.**

현재 대사·아이템·설정·전투 메시지·크레딧의 문자열 교체와 한글 출력,
인원/파티 선택 및 설정 화면의 그림 글자를 구현하고 있다.
타이틀, 필드/전투의 작은 글자와 그림, 모든 분기·엔딩의 실행 검증은 작업 중이다.

게임 이미지와 BIOS는 포함하지 않는다. 빌드에는 본인 소유 일본판 원본이 필요하다.

```sh
python3 -m venv .work/venv
.work/venv/bin/pip install -r requirements.txt
chdman extractcd -i 'Dragon Half (Japan).chd' -o .work/jp.cue -ob .work/jp.bin
.work/venv/bin/python tools/build.py .work/jp.bin .work/ko.bin
```

출력 BIN과 함께 쓸 CUE는 원본 CUE의 FILE 이름을 `ko.bin`으로 바꾸면 된다.
같은 이름의 출력 파일을 덮어쓰지 않는다. 최종 패치 생성 도구와 배포 안내는 검증 후 추가한다.

- 번역: `text/ko.tsv`, `text/dialogue.tsv`, `text/credits.tsv`
- 글꼴: 갈무리, SIL OFL 1.1 (`font/Galmuri-LICENSE.txt`)
- 분석·검증 상태: [docs/DESIGN.md](docs/DESIGN.md)
- 참고한 기존 작업: [성야물어](https://github.com/hada0127/seiya-monogatari-kor),
  [GS 미카미](https://github.com/hada0127/gs-mikami-kor)
