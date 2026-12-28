# coding=utf-8
import os
import sys
import base64
import zlib
import re

# ===== 自动找 base 本地包，放哪都能用 =====
_here = os.path.dirname(os.path.abspath(__file__))
for _p in (
    _here,
    os.path.abspath(os.path.join(_here, '..')),
    os.path.abspath(os.path.join(_here, '..', '..')),
    os.path.abspath(os.path.join(_here, '..', '..', '..')),
):
    if _p not in sys.path:
        sys.path.append(_p)

from base.spider import Spider


def _decode(data):
    """解码隐藏数据：zlib + base64"""
    return zlib.decompress(base64.b64decode(data)).decode('utf-8')


def parse_raw(text):
    groups = []
    by_name = {}
    def get_group(gname):
        if gname not in by_name:
            g = {'name': gname, 'channels': []}
            by_name[gname] = g
            groups.append(g)
        return by_name[gname]
    current = None
    pending = None
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith('#EXTINF'):
            m = re.search(r'group-title="([^"]*)"', line)
            gname = m.group(1).strip() if m and m.group(1).strip() and m.group(1).strip() != '-' else '直播'
            name = line.rsplit(',', 1)[-1].strip() or '频道'
            pending = (gname, name)
            continue
        if line.startswith('#'):
            continue
        if '#genre#' in line:
            current = get_group(line.split(',')[0].strip() or '直播')
            continue
        if ',' in line and '://' in line.split(',', 1)[1]:
            name, url = line.split(',', 1)
            (current or get_group('直播'))['channels'].append({'name': name.strip(), 'url': url.strip()})
            continue
        if '://' in line:
            if pending:
                gname, name = pending
                get_group(gname)['channels'].append({'name': name, 'url': line})
                pending = None
            continue
        if ',' in line:
            name, url = line.split(',', 1)
            if url.strip():
                (current or get_group('直播'))['channels'].append({'name': name.strip(), 'url': url.strip()})
    return [g for g in groups if g['channels']]


class Spider(Spider):
    def getName(self):
        return "我的直播源"

    def init(self, extend=""):
        pass

    def isVideoFormat(self, url):
        return True

    def manualVideoCheck(self):
        return False

    def homeContent(self, filter):
        return {'class': CLASSES}

    def categoryContent(self, tid, pg, filter, extend):
        tid = int(tid)
        group = CHANNELS[tid]['channels']
        videos = []
        for idx, ch in enumerate(group):
            videos.append({
                'vod_id': f"{tid}_{idx}",
                'vod_name': ch['name'],
                'vod_pic': '',
                'vod_remarks': CHANNELS[tid]['name'],
                'vod_play_url': ch['name'] + '$' + ch['url']
            })
        return {
            'list': videos,
            'page': pg,
            'pagecount': 1,
            'limit': len(videos),
            'total': len(videos)
        }

    def detailContent(self, ids):
        vid = ids[0]
        tid, idx = vid.split('_')
        tid = int(tid)
        idx = int(idx)
        ch = CHANNELS[tid]['channels'][idx]
        vod = {
            'vod_id': vid,
            'vod_name': ch['name'],
            'vod_pic': '',
            'vod_remarks': CHANNELS[tid]['name'],
            'vod_content': ch['name'],
            'vod_play_from': '直播',
            'vod_play_url': ch['name'] + '$' + ch['url']
        }
        return {'list': [vod]}

    def playerContent(self, flag, id, vipFlags):
        return {
            'parse': 0,
            'playUrl': '',
            'url': id,
            'header': {'User-Agent': 'Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120.0 Mobile Safari/537.36'}
        }


# ========= 隐藏数据，请勿手动修改 =========
_ENCODED = """
eNqdmF1vGjkYhe/5FVZ7W4cASUoj7UUISdMWUpSyWfbSMA7jYuyRP+gQ9cfXnhl21ZvVefciGkU65zn46/U70+u9vVst56M/m+en
x/trPmBbZ2PFgwpa/vGGv3l345UwvTKE6rrfH4wvz65GZ8PLi7PB6MP1+Pz8vF9pceyLIurARdb2lSlkfbYfxfF/cSdiLT1bPoPo
dZbzcIDpZjtxlhRgtuvkgAOc1Ec2k1uhKSHZxXV2oUHaJh3Kb8Q4+cd3u8bRWQ2zo2QP0af/HRwQJS9bC5rixOurdHmV2V10toLn
qTOmDcVlY4QTo5Eh4DmtHKTfClMc8d20yXL8TNxKEyxbseaJRmQtr5sHGDO1biMJZ6Jo9PgwptHvCPSkBsF3zq7qmj1MQbR0tq5r
XhY4P6gNu8TxSc4vafQrGv2KRn9Po7+n0cc0+phGh7dMh4c3ZOITdw1hz9RB+COB3uhheF3noQrC3JwsYMT9zSIX5yGIfxFVLslD
Gn1Eo49o9Asa/YJGvzFC0wKEgXuHLmMy+YsWsV7/oCXc2n2ltAjKGlrS5l8jLXEm/RpvTLs03ZpoSQvhbHGkBVWNh5azlNJ4WkzI
FjRFBuVLlN+IUbKTZlOymT3Avd5LY+E6W8CUj7k/T39gwraTw3RC37UVhK6ra4LxEt61wPgdcUqAf/8pAR7DF2VS47hagfxdkqd7
AoTP0uk3AkTrRgyS51P2k02ij8pC1/++4OtWjU9Nk/E5OoO9BqaI742YmPBFeQ/yd0lKpM+tLuxBsAHC37diPvg/CUNKwpCS8CSF
VkEEKdh8iqS4fwyUmOXzGIGHw5hEla8iOnCBQyMmLPGn2T1eHPZKv6BgqQpp2LMw7MFqnd5G0YzGyA/C8LI1gomPUbiAj8VkOT5R
X0t+U+KF2tYCrXEL4b2ShBJaNQYK3Roq3hqOV+mFNKG00Uv2MZ1ONOZk4ttkIid14yKHdaMj57Ul5EjNawsJ2u0tlNlZfAtXWY6i
k21tCY1M1RrwE7Jw6pAqZm5X4WNStR485EkWbKYqtBd2suA6yXG6Vtsy4ANwnQPvyJ6i9ztxFOzRbtCW23UebpIHzPl2uwTpfhNQ
pqyDZd/SiwX6jdBnh88GNKIUOhp8m/pGj8JjlXrhr0biC+yzhVuD1ttl6aT0do9+BQ4nPch/liaiu/+QtShXHVTB8vGCp+aQLfkE
gBGr1Qwk1zX6FWP1N5uLGsUe9/CtnMGKAFYE8ELDS1gfK/37GvZ6vwBvFldT
"""

RAW = _decode(_ENCODED)
CHANNELS = parse_raw(RAW)
CLASSES = [{'type_name': g['name'], 'type_id': str(i)} for i, g in enumerate(CHANNELS)]