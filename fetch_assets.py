"""Downloads the CC0 scans the house is finished with (polyhaven.com, listed in assets.json)
into studio/assets, which git ignores.   python studio/fetch_assets.py"""
import json
import pathlib
import urllib.request
from concurrent.futures import ThreadPoolExecutor

here = pathlib.Path(__file__).resolve().parent
root = here / 'assets'


def get(job):
    url, size, path = job
    target = (root / path).resolve()
    if not url.startswith('https://dl.polyhaven.org/') or root.resolve() not in target.parents:
        raise ValueError('unexpected entry: ' + path)
    if target.exists() and target.stat().st_size == size:
        return 0
    target.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(4):
        try:
            request = urllib.request.Request(url, headers={'User-Agent': 'asset-fetch'})
            data = urllib.request.urlopen(request, timeout=120).read()
            if len(data) != size:
                raise IOError('size %d, expected %d' % (len(data), size))
            target.write_bytes(data)
            return size
        except Exception as error:
            if attempt == 3:
                raise IOError(path + ': ' + str(error))


jobs = [f for a in json.load(open(here / 'assets.json')) for f in a['files']]
with ThreadPoolExecutor(8) as pool:
    print('%d files, %.0f MB fetched' % (len(jobs), sum(pool.map(get, jobs)) / 1e6))
