# design: 설계 사이트

팀이 차를 조립하고 점검할 때 본 설계 페이지의 원본, 생성 스크립트, 빌드된 페이지입니다.

- 사이트: <https://arclightsforinu.github.io/rc-racing-car/>
- 빌드된 페이지: `index.html`, 사진: `photos/`

## 페이지에 있는 것

| 부분 | 내용 |
| --- | --- |
| 1단계 배선 | 핀 배정, 쉴드 위에서 본 모습(미니 브레드보드와 UNO 소켓), 선 번호와 색, 앞뒤 접지띠 |
| 1단계 부품 | 부품 모양, 차에 다는 자리(덮개가 있을 때와 없을 때) |
| 보드 3D, 차 3D | 차체 스캔과 실측 치수로 만든 three.js 모델. 1단계, 2단계, 2단계 회로 강조를 고릅니다 |
| 1단계 점검 | 기능 하나를 고르면 핀 배선도, 쉴드, 접지띠에서 그 회로만 밝게 보입니다 |
| 코드 받기 | 저장소와 릴리스 링크, 올리는 순서, 마무리 확인 목록 |
| 2단계 | 받은 부품, 만드는 순서(단계마다 되돌리는 방법), 배선, 부품 카드 |
| 2단계 점검 | 부품마다 원리, 그림과 사진, 연결, 꽂는 순서, 차에서 자리와 확인을 한 카드에 모음 |
| 참고 | 차량 환경, 통신, 노트북 프로그램, 펌웨어 기능 목록 |

넓은 화면(1400px 이상)에서는 점검 카드가 왼쪽에 고정되고 그림이 오른쪽에 놓입니다. 좁은 화면에서는 위아래로 놓입니다.

## 만들고 게시하는 흐름

```mermaid
flowchart LR
    src["src/<br>뼈대, 글, 스크립트"] --> build
    scripts["scripts/<br>배선도, 부품, 3D 생성"] --> build
    cover["inputs/cover_v5/<br>덮개 도면 (저장소 밖)"] --> build
    build["build.sh"] --> index["index.html"]
    build --> circuits["RC Cockpit 회로 점검 그림<br>software/WheelMonitor/carlink/circuit_data/"]
    index --> publish["publish_site.sh"]
    publish -->|"gh-pages 브랜치에 push"| pages["GitHub Pages 사이트"]
    classDef input fill:#8a94a3,stroke:#5b6472,color:#fff
    classDef site fill:#7d4cc2,stroke:#5a3592,color:#fff
    classDef sitepart fill:#efe7fa,stroke:#7d4cc2,color:#151a22
    class src,scripts,cover input
    class build,publish site
    class index,circuits,pages sitepart
```

페이지는 손으로 고치지 않고 다시 빌드합니다. `src/`와 `scripts/`를 고친 뒤 빌드하고, main에 커밋한 다음 게시합니다.

```sh
sh design/scripts/build.sh
sh design/scripts/publish_site.sh
```

- 필요한 것: Python 3, numpy, shapely(덮개 3D), `uv`, Google Chrome(Playwright 캡처).
- 덮개 3D는 팀원의 레이저 커팅 도면(`inputs/cover_v5/`)을 읽는데, 이 도면은 팀원 소유라 저장소에 없습니다.
  도면 없이는 `cover.py` 단계에서 멈춥니다. 그래서 GitHub에서 빌드하지 않고, 빌드된 `index.html`과 `photos/`만
  `gh-pages` 브랜치에 올려 게시합니다.

| 파일 | 하는 일 |
| --- | --- |
| `src/base.html` | 페이지 뼈대와 표 데이터(핀, 기능, 버튼, 통신 형식). `<!--@@이름@@-->` 자리에 생성물이 들어갑니다 |
| `src/check.js`, `src/model3d.js` | 1단계, 2단계 점검과 3D 보기 |
| `scripts/bb.py`, `bb2.py` | 1단계, 2단계 브레드보드 계획(구멍, 저항, 선 번호, 기능 표시) |
| `scripts/real.py`, `rail.py`, `shapes.py`, `svgparts.py` | 쉴드, 접지띠, 부품 그림(SVG) |
| `scripts/parts.py`, `parts2.py`, `parts2_wiring.py` | 1단계, 2단계 부품 카드와 자리 |
| `scripts/model3d_data.py`, `cover.py` | 3D 데이터, 덮개 v5 부품 배치 |
| `scripts/demo_keys.py` | 데모 키 표(RC Cockpit의 키 정의에서 생성) |
| `scripts/assemble.py` | 생성물을 `base.html`에 끼워 `index.html`을 만듦 |
| `scripts/export_circuits.py` | 점검 카드와 그림을 RC Cockpit 회로 점검 데이터로 내보냄 |
| `scripts/publish_site.sh` | 빌드된 페이지를 `gh-pages` 브랜치에 올려 사이트에 게시 |
| `scripts/share_copy.py` | 사진을 넣은 한 파일 페이지(`../share/`, git에 넣지 않음) |
