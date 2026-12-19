# 깊은마당집 3D

전주 "깊은마당집"을 Blender와 three.js로 다시 만든 작업의 소스입니다. 사진, 360° 투어, 드론 비행, 자유 보행, 소개 영상, 파워포인트를 모두 여기서 만듭니다.

공개 페이지: https://deep-court-house.turboguy36.workers.dev

## 들어 있는 것

| 위치 | 내용 |
|---|---|
| `house/` | 집, 가구, 정원, 조명, 카메라 (Blender 파이썬) |
| `made/` | 직접 만든 질감과 그림 |
| `web/` | 웹 투어. 쓰는 법은 `web/README.md` |
| `web/slides/` | 파워포인트와 애드인 |
| `final.py`, `develop.py` | 사진 |
| `film.py` | 소개 영상 |
| `export.py`, `bake.py`, `soup.py`, `heal.py` | 웹에 쓰는 모형과 빛 |
| `package.py` | 전달할 폴더 만들기 |
| `SPEC.md`, `PROGRESS.md` | 만든 방법과 작업 기록 |
| `전달안내.md` | 팔거나 보내기 전에 확인할 것 |

## 들어 있지 않은 것

- `assets/`: Poly Haven의 CC0 자료(약 690MB). `python fetch_assets.py`로 다시 받습니다.
- `out/`: 완성된 사진, 영상, 웹 투어, 계산된 빛, 완성 모형 `.blend`(약 13GB). 작업한 컴퓨터에만 있으므로 따로 백업하세요. 없으면 다시 만들 수 있지만 10시간 안팎이 걸립니다.

## 다시 만들기

필요한 것: Blender 5.2, Python 3.12(numpy, Pillow), Node 22, RTX 2060 이상의 그래픽카드.

    python fetch_assets.py
    npm install
    node web/make.mjs final

설계는 일상건축사사무소 최정인 건축사의 것입니다. 공개하거나 팔기 전에 `전달안내.md`의 2장을 확인하세요.
