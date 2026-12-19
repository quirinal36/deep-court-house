"""The folder to hand over: python package.py  ->  out/깊은마당집 전달본/  (web tour, photographs by their titles, film, PowerPoint)."""
import json
import pathlib
import shutil

HERE = pathlib.Path(__file__).parent
OUT = HERE / 'out'
TO = OUT / '깊은마당집 전달본'
TEXT = """깊은마당집 3D 자료

웹 투어      폴더 안의 index.html을 두 번 누르면 열립니다. 인터넷이 필요 없습니다.
사진         2880 x 1800 사진입니다. 낮과 해질녘이 있습니다.
소개 영상    1920 x 1080, 2분 14초, 소리가 없습니다.
파워포인트   다음 페이지를 누를 때마다 드론이 다음 방으로 날아갑니다. 폴더 안의 사용안내.txt를 먼저 읽어 주세요.

모든 장면은 3D로 다시 만든 것이며 실제 사진이 아닙니다.
치수는 공개된 영상에서 추정한 값입니다. 시공, 발주, 허가에 사용할 수 없습니다.
"""

shutil.copytree(OUT / 'web-final', TO / '1. 웹 투어', dirs_exist_ok=True)
(TO / '2. 사진').mkdir(parents=True, exist_ok=True)
titles, n, left = json.loads((HERE / 'web/gallery.json').read_text('utf8')), 0, {p.stem for p in (OUT / 'stills').glob('*.jpg')}
for name, title in titles.items():
    for stem, words in ((name, title), (name + '-dusk', title + ' (해질녘)')):
        if stem in left:
            left.discard(stem)
            n += 1
            shutil.copy2(OUT / 'stills' / (stem + '.jpg'), TO / '2. 사진' / f'{n:02d} {words}.jpg')
shutil.copy2(OUT / 'film.mp4', TO / '3. 소개 영상.mp4')
shutil.copytree(OUT / '깊은마당집 파워포인트', TO / '4. 파워포인트', dirs_exist_ok=True, ignore=shutil.ignore_patterns('~$*'))
(TO / '처음 읽어 주세요.txt').write_text(TEXT, 'utf-8-sig', newline='\r\n')
print(n, 'photographs; without a title:', sorted(left), '; in all', round(sum(f.stat().st_size for f in TO.rglob('*') if f.is_file()) / 1e6), 'MB')
