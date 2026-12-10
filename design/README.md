# design: 설계 페이지

팀이 차를 조립하고 점검할 때 본 설계 페이지의 원본과 생성 스크립트, 빌드된 페이지입니다.

- 공개 페이지: <https://claude.ai/artifact/Hm8XYMpYf65RgekkQyTgw2>
- 빌드된 페이지: `index.html`(사진은 `photos/`). 2단계 부품별 페이지: `modules/<부품>/index.html`

## 페이지에 있는 것

- 1단계 배선: 핀 배정, 미니 브레드보드 구멍, 선 번호와 색, 앞뒤 접지띠
- 1단계 부품: 부품 모양, 차에 다는 자리(덮개가 있을 때와 없을 때)
- 보드 3D, 차 3D: 차체 스캔과 실측 치수로 만든 three.js 모델. 1단계, 2단계, 2단계 회로 강조를 고를 수 있습니다.
- 1단계 점검: 기능 하나를 고르면 그 회로만 같은 그림 위에 밝게 보여 줍니다.
- 코드 내려받기와 올리기, 마무리 확인 목록
- 2단계: 받은 부품, 만드는 순서(단계마다 되돌리는 방법), 배선, 부품별 페이지
- 참고: 차량 환경, 통신, 노트북 프로그램, 펌웨어 기능 목록

## 만드는 방법

페이지는 손으로 고치지 않고 다시 빌드합니다. `src/`와 `scripts/`를 고친 뒤 실행합니다.

```sh
sh design/scripts/build.sh
```

필요한 것: Python 3, numpy, shapely(덮개 3D), `uv`, Google Chrome(Playwright 캡처). 덮개 3D는 팀원의 레이저 커팅
도면(`inputs/cover_v5/`)을 읽는데, 이 도면은 팀원 소유라 저장소에 없습니다. 도면 없이는 `cover.py` 단계에서 멈춥니다.

| 파일 | 하는 일 |
| --- | --- |
| `src/base.html` | 페이지 뼈대와 표 데이터(핀, 기능, 버튼, 통신 형식). `<!--@@이름@@-->` 자리에 생성물이 들어갑니다 |
| `src/check.js`, `src/model3d.js`, `src/code.js` | 1단계 점검, 3D 보기, 내려받기 |
| `scripts/bb.py`, `bb2.py` | 1단계, 2단계 브레드보드 계획(구멍, 저항, 선 번호, 기능 표시) |
| `scripts/real.py`, `rail.py`, `shapes.py`, `svgparts.py` | 브레드보드, 쉴드, 접지띠, 부품 그림(SVG) |
| `scripts/parts.py`, `parts2.py`, `parts2_wiring.py` | 1단계, 2단계 부품 카드와 자리 |
| `scripts/model3d_data.py`, `cover.py` | 3D 데이터, 덮개 v5 부품 배치 |
| `scripts/demo_keys.py` | 데모 키 표(RC Cockpit의 키 정의에서 생성) |
| `scripts/assemble.py` | 생성물을 `base.html`에 끼워 `index.html`을 만듦 |
| `scripts/export_circuits.py` | 점검 카드와 그림을 RC Cockpit 회로 점검 데이터로 내보냄 |
| `scripts/module_pages.py` | 2단계 부품별 페이지 |
| `scripts/code_bundle.py`, `share_copy.py` | 내려받기 zip(`code/`), 사진을 넣은 한 파일 페이지(`../share/`). 둘 다 git에 넣지 않음 |
