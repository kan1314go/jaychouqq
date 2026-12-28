# -*- coding: utf-8 -*-
"""
爱美剧 amj48.com → 蚂蚁影视 / TVBox Python Spider

逆向链路（纯标准库实现）：
- 分类：首页 primary-nav，6 个分类 /vodshow/<id>-----------.html
  （1 电影、2 连续剧、126 短剧、4 动漫、3 综艺、124 福利）
  翻页 /vodshow/<id>--------<pg>---.html；搜索 /vodsearch/-------------.html?wd=<kw>
- 列表卡：<article class="film-card"> 内 poster-link / img / h3 / p
- 详情：/voddetail/<id>.html 含多线路 data-source-sid / data-source-count
- 播放：/vodplay/<id>-<sid>-<nid>.html 内
  <script id="amj-player-data" type="application/json">{... "url": "<m3u8>"}</script>
  官方 m3u8 直链明文、无会员限制，实测 HTTP 200。

扩展参数（可选）：{"base": "https://amj48.com", "ua": "..."}
"""
import gzip
import html as _htmlmod
import http.cookiejar
import json
import re
import socket
import ssl
import urllib.error
import urllib.parse
import urllib.request
import zlib

try:
    import socket as _socket
    _NATIVE_GETADDRINFO = _socket.getaddrinfo
except Exception:
    _socket = socket
    _NATIVE_GETADDRINFO = socket.getaddrinfo


def _safe_getaddrinfo(host, port, family=0, type=0, proto=0, flags=0):
    return _NATIVE_GETADDRINFO(host, port, _socket.AF_INET, type, proto, flags)


try:
    socket.getaddrinfo = _safe_getaddrinfo
    _socket.getaddrinfo = _safe_getaddrinfo
except Exception:
    pass

try:
    CTX = ssl._create_unverified_context()
except Exception:
    CTX = ssl.create_default_context()
    CTX.check_hostname = False
    CTX.verify_mode = ssl.CERT_NONE

try:
    from base.spider import Spider as SpiderBase
except ImportError:
    class SpiderBase(object):
        def getCache(self, key):
            return None

        def setCache(self, key, value):
            return "fail"

        def delCache(self, key):
            return "fail"


SITE = 'https://amj48.com'
DEFAULT_UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
              '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
DEFAULT_CLASSES = [{'type_id': '1', 'type_name': '电影'},
                   {'type_id': '2', 'type_name': '连续剧'},
                   {'type_id': '126', 'type_name': '短剧'},
                   {'type_id': '4', 'type_name': '动漫'},
                   {'type_id': '3', 'type_name': '综艺'},
                   {'type_id': '124', 'type_name': '福利'}]
LINE_NAME = '爱美剧'


def _clean(v):
    return re.sub(r'\s+', ' ', str(v)).strip() if v is not None else ''


def _as_int(v, default=0):
    try:
        m = re.search(r'\d+', str(v))
        return int(m.group(0)) if m else default
    except Exception:
        return default


def _decode_body(raw, headers):
    if not raw:
        return b''
    enc = ''
    try:
        enc = (headers.get('Content-Encoding') or '').lower()
    except Exception:
        pass
    if 'gzip' in enc or 'x-gzip' in enc or raw[:2] == b'\x1f\x8b':
        try:
            return gzip.decompress(raw)
        except Exception:
            pass
    if 'deflate' in enc:
        try:
            return zlib.decompress(raw)
        except Exception:
            try:
                return zlib.decompress(raw, -zlib.MAX_WBITS)
            except Exception:
                pass
    return raw


class Spider(SpiderBase):
    def __init__(self):
        self.site = SITE
        self.ua = DEFAULT_UA
        self.cj = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.cj),
            urllib.request.HTTPSHandler(context=CTX))
        self.classes = None
        self.mem = {}

    def getName(self):
        return '爱美剧'

    def init(self, extend=''):
        cfg = {}
        if isinstance(extend, dict):
            cfg = extend
        elif isinstance(extend, str) and extend.strip():
            try:
                obj = json.loads(extend)
                if isinstance(obj, dict):
                    cfg = obj
            except Exception:
                pass
        self.site = _clean(cfg.get('base') or cfg.get('site') or SITE).rstrip('/')
        self.ua = _clean(cfg.get('ua')) or DEFAULT_UA
        self.cj = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.cj),
            urllib.request.HTTPSHandler(context=CTX))
        self.classes = None
        self.mem = {}
        return None

    def destroy(self):
        self.classes = None
        self.mem = {}

    def isVideoFormat(self, url):
        return bool(re.search(r'\.(m3u8|mp4|ts)(\?|$)', str(url or ''), re.I))

    def manualVideoCheck(self):
        return False

    def localProxy(self, param):
        return [404, 'text/plain', b'not found']

    # ---------------- HTTP
    def _req(self, url, data=None, headers=None, timeout=18):
        h = {'User-Agent': self.ua, 'Accept': '*/*',
             'Accept-Language': 'zh-CN,zh;q=0.9', 'Accept-Encoding': 'gzip, deflate'}
        if headers:
            h.update(headers)
        req = urllib.request.Request(url, data=data, headers=h,
                                     method='POST' if data is not None else 'GET')
        try:
            with self.opener.open(req, timeout=timeout) as r:
                return r.status, _decode_body(r.read(), r.headers), dict(r.headers)
        except urllib.error.HTTPError as e:
            return e.code, _decode_body(e.read(), e.headers), dict(e.headers)
        except Exception:
            return 0, b'', {}

    def _page(self, path, timeout=18):
        code, raw, _ = self._req(self.site + path, timeout=timeout)
        if code != 200:
            return ''
        return raw.decode('utf-8', 'ignore')

    # ---------------- 解析
    def _pic(self, u):
        u = _htmlmod.unescape(_clean(u))
        if not u:
            return ''
        if u.startswith('//'):
            return 'https:' + u
        if u.startswith('http'):
            return u
        if u.startswith('mac://'):
            return ''
        if u.startswith('/'):
            return self.site + u
        return self.site + '/' + u

    def _parse_cards(self, text):
        out = []
        seen = set()
        pat = re.compile(r'<article[^>]*class="[^"]*film-card[^"]*"[^>]*>(.*?)</article>', re.S)
        for m in pat.finditer(text or ''):
            block = m.group(1)
            lm = re.search(r'href="[^"]*?/voddetail/(\d+)\.html"', block)
            if not lm:
                continue
            vid = lm.group(1)
            if vid in seen:
                continue
            seen.add(vid)
            pm = re.search(r'<img[^>]+src="([^"]+)"', block)
            pic = self._pic(pm.group(1) if pm else '')
            tm = re.search(r'<h3>\s*<a[^>]*>(.*?)</a>', block, re.S)
            name = _clean(_htmlmod.unescape(re.sub(r'<[^>]+>', '', tm.group(1)))) if tm else ''
            if not name:
                name = '视频' + vid
            rm = re.search(r'<p>(.*?)</p>', block, re.S)
            remarks = _clean(_htmlmod.unescape(re.sub(r'<[^>]+>', '', rm.group(1)))) if rm else ''
            if not remarks:
                sm = re.search(r'class="film-state"[^>]*>(.*?)<', block, re.S)
                remarks = _clean(sm.group(1)) if sm else '正片'
            out.append({'vod_id': vid, 'vod_name': name,
                        'vod_pic': pic, 'vod_remarks': remarks})
        return out

    def _ensure_classes(self):
        if self.classes:
            return self.classes
        self.classes = [dict(x) for x in DEFAULT_CLASSES]
        html = self._page('/', timeout=12)
        rows = []
        for m in re.finditer(r'<a[^>]+href="/vodshow/(\d+)-+\.html"[^>]*>(.*?)</a>', html, re.S):
            cid, name = m.group(1), _clean(re.sub(r'<[^>]+>', '', m.group(2)))
            if cid and name and name not in ('查看更多',) and not any(c['type_id'] == cid for c in rows):
                rows.append({'type_id': cid, 'type_name': name})
        if rows:
            self.classes = rows
        return self.classes

    def _total_pages(self, text):
        nums = [int(x) for x in re.findall(r'/vodshow/\d+-+(\d+)---\.html', text or '')]
        return max(nums) if nums else 1

    # ---------------- 蚂蚁影视标准接口
    def homeContent(self, filter=False):
        classes = self._ensure_classes()
        items = self._parse_cards(self._page('/', timeout=12))
        return {'class': classes, 'filters': {}, 'list': items[:24]}

    def homeVideoContent(self):
        return {'list': self._parse_cards(self._page('/', timeout=12))[:24]}

    def categoryContent(self, tid, pg, filter=False, extend=None):
        page = max(1, _as_int(pg, 1))
        cid = _clean(tid)
        path = '/vodshow/%s-----------.html' % cid
        if page > 1:
            path = '/vodshow/%s--------%d---.html' % (cid, page)
        html = self._page(path)
        items = self._parse_cards(html)
        pages = max(page, self._total_pages(html)) if items else page
        return {'list': items, 'page': page, 'pagecount': pages,
                'limit': len(items), 'total': pages * len(items)}

    def searchContent(self, key, quick=False, pg='1'):
        page = max(1, _as_int(pg, 1))
        kw = _clean(key)
        items = []
        pages = page
        if kw:
            path = '/vodsearch/-------------.html?wd=' + urllib.parse.quote(kw)
            if page > 1:
                path += '&page=%d' % page
            html = self._page(path)
            items = self._parse_cards(html)
            pages = max(page, self._total_pages(html)) if items else page
        return {'list': items, 'page': page, 'pagecount': pages,
                'limit': len(items), 'total': pages * len(items)}

    def detailContent(self, ids):
        vid = _clean(ids[0] if isinstance(ids, (list, tuple)) and ids else (ids or ''))
        if not vid:
            return {'list': []}
        html = self._page('/voddetail/%s.html' % vid)
        tm = re.search(r'<title[^>]*>(.*?)</title>', html, re.S)
        name = _clean(tm.group(1)).split('高清完整版')[0].split('免费在线观看')[0] if tm else ''
        if not name:
            hm = re.search(r'<h1[^>]*>(.*?)</h1>', html, re.S)
            name = _clean(re.sub(r'<[^>]+>', '', hm.group(1))) if hm else ''
        if not name:
            name = '视频' + vid
        pm = re.search(r'<meta property="og:image" content="([^"]+)"', html)
        if not pm:
            pm = re.search(r'<img[^>]+src="([^"]+)"', html)
        pic = self._pic(pm.group(1) if pm else '')
        # 选择集数最多的播放线路
        sources = []
        for m in re.finditer(r'data-source-sid="(\d+)"[^>]*data-source-count="(\d+)"', html):
            sources.append((_as_int(m.group(2), 0), m.group(1)))
        if not sources:
            for m in re.finditer(r'/vodplay/%s-(\d+)-1\.html' % vid, html):
                sources.append((1, m.group(1)))
        sid = max(sources)[1] if sources else '1'
        count = max([c for c, _ in sources]) if sources else 1
        count = min(count, 300)
        parts = ['第%d集$%s-%s-%d' % (i, vid, sid, i) for i in range(1, count + 1)]
        rm = re.search(r'class="film-state"[^>]*>(.*?)<', html, re.S)
        remarks = _clean(rm.group(1)) if rm else ('共%d集' % count)
        vod = {'vod_id': vid, 'vod_name': name, 'vod_pic': pic,
               'vod_remarks': remarks, 'vod_content': name,
               'vod_play_from': LINE_NAME, 'vod_play_url': '#'.join(parts)}
        self.mem[vid] = {'name': name, 'pic': pic}
        return {'list': [vod]}

    def playerContent(self, flag, id, vipFlags=None):
        token = _clean(id).split('$')[-1].split('|')[0]
        header = {'User-Agent': self.ua, 'Referer': self.site + '/', 'Origin': self.site}
        if re.match(r'^\d+-\d+-\d+$', token):
            play_path = '/vodplay/%s.html' % token
            html = self._page(play_path)
            m = re.search(r'<script[^>]*id="amj-player-data"[^>]*>(.*?)</script>', html, re.S)
            if m:
                try:
                    pj = json.loads(m.group(1))
                    u = _clean(pj.get('url'))
                    # encrypt=4（页面显示「正在嗅探」）：必须把 token 交 /amj-play.php 换取真地址
                    if _as_int(pj.get('encrypt'), 0) == 4 or not u.startswith('http'):
                        post_url = self.site + '/amj-play.php'
                        body = 'token=' + urllib.parse.quote(u, safe='')
                        code, raw, _ = self._req(
                            post_url, data=body.encode('utf-8'),
                            headers={'Content-Type': 'application/x-www-form-urlencoded',
                                     'Referer': self.site + play_path,
                                     'Origin': self.site}, timeout=25)
                        if code == 200:
                            res = json.loads(raw.decode('utf-8', 'ignore'))
                            u = _clean(res.get('url'))
                    # 主线路上游解析失败时，尝试同剧其他线路
                    if not u.startswith('http') and token.count('-') == 2:
                        vid, sid, nid = token.split('-')
                        detail = self._page('/voddetail/%s.html' % vid)
                        sids = []
                        for sm in re.finditer(r'data-source-sid="(\d+)"[^>]*data-source-count="(\d+)"', detail):
                            sids.append((_as_int(sm.group(2), 0), sm.group(1)))
                        for _cnt, alt_sid in sorted(sids, reverse=True):
                            if alt_sid == sid:
                                continue
                            alt_path = '/vodplay/%s-%s-%s.html' % (vid, alt_sid, nid)
                            alt_html = self._page(alt_path)
                            am = re.search(r'<script[^>]*id="amj-player-data"[^>]*>(.*?)</script>', alt_html, re.S)
                            if not am:
                                continue
                            try:
                                aj = json.loads(am.group(1))
                                au = _clean(aj.get('url'))
                                if _as_int(aj.get('encrypt'), 0) == 4 or not au.startswith('http'):
                                    abody = 'token=' + urllib.parse.quote(au, safe='')
                                    acode, araw, _ = self._req(
                                        self.site + '/amj-play.php', data=abody.encode('utf-8'),
                                        headers={'Content-Type': 'application/x-www-form-urlencoded',
                                                 'Referer': self.site + alt_path,
                                                 'Origin': self.site}, timeout=20)
                                    if acode == 200:
                                        au = _clean(json.loads(araw.decode('utf-8', 'ignore')).get('url'))
                                if au.startswith('http'):
                                    u = au
                                    break
                            except Exception:
                                continue
                    if u.startswith('http'):
                        return {'parse': 0, 'playUrl': '', 'url': u,
                                'jx': 0, 'header': header}
                except Exception:
                    pass
            # 兜底：页面里转义的 m3u8
            m2 = re.search(r'https:\\/\\/[^\s"\'<>]+\.m3u8', html)
            if m2:
                u = m2.group(0).replace('\\/', '/')
                return {'parse': 0, 'playUrl': '', 'url': u,
                        'jx': 0, 'header': header}
            return {'parse': 1, 'playUrl': '', 'url': '', 'jx': 1, 'header': header}
        return {'parse': 0, 'playUrl': '', 'url': token, 'jx': 0, 'header': header}
