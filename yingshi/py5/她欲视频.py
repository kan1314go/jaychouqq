import html as _html
import json
import re
import ssl
import urllib.parse
import urllib.request

try:
    from base.spider import BaseSpider
except Exception:
    class BaseSpider:
        pass

HOSTS = [
    "https://tayu1.com",
    "https://tklykberkm.cc",
    "https://yyszeofnvzhf.cc",
    "https://vlvrzkumws.cc",
    "https://d553.ajqreobt.cc",
]
HOST = "https://tayu1.com"
UA = "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36"
SIZE = 24
CATS = [
    ("av-update", "最新更新", "/av/update"),
    ("video-new", "女性向视频", "/video/new_update"),
    ("month-hot", "热门排行榜", "/video/now_month_hot"),
    ("now-hot", "今日热门", "/video/now_hot"),
    ("original", "编辑精选", "/video/original"),
    ("tag-15056", "年下狼狗", "/tag/15056"),
    ("tag-15054", "霸道总裁", "/tag/15054"),
    ("tag-400", "禁忌之恋", "/tag/400"),
    ("tag-210", "制服诱惑", "/tag/210"),
    ("tag-20", "网黄精选", "/tag/20"),
]
CAT_PATH = dict((cid, path) for cid, _name, path in CATS)


def _clean(text):
    text = _html.unescape(str(text or ""))
    text = re.sub(r"[­​-‏﻿]", "", text)
    return re.sub(r"\s+", " ", text).strip()


class Spider(BaseSpider):
    def __init__(self):
        self.host = HOSTS[0]
        self.ext = {}

    def getName(self):
        return "她欲视频"

    def getDependence(self):
        return []

    def init(self, extend=""):
        try:
            if isinstance(extend, str) and extend.strip().startswith("{"):
                self.ext = json.loads(extend) or {}
            elif isinstance(extend, dict):
                self.ext = extend
        except Exception:
            self.ext = {}
        return None

    def destroy(self):
        return None

    def _fetch(self, path):
        last = ""
        hosts = [self.host] + [h for h in HOSTS if h != self.host]
        for host in hosts[:4]:
            try:
                headers = {
                    "User-Agent": UA,
                    "Accept": "text/html,application/xhtml+xml,*/*",
                    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
                    "Referer": host + "/",
                }
                req = urllib.request.Request(host + path, headers=headers)
                ctx = ssl._create_unverified_context()
                with urllib.request.urlopen(req, timeout=20, context=ctx) as r:
                    text = r.read().decode("utf-8", "ignore")
                    final = r.geturl()
                if "Just a moment" in text and len(text) < 15000:
                    last = "shield"
                    continue
                if "video-item" not in text and 'id="mse"' not in text and "id='mse'" not in text:
                    last = "unexpected page"
                    continue
                m = re.match(r"(https?://[^/]+)", final or "")
                self.host = m.group(1) if m else host
                return text
            except Exception as e:
                last = str(e)
        raise RuntimeError(last or "fetch failed")

    def _cards(self, text):
        out = []
        seen = set()
        starts = [m.start() for m in re.finditer(r'<div\s+class="video-item[^"]*"', text or "")]
        for i, start in enumerate(starts):
            end = starts[i + 1] if i + 1 < len(starts) else min(len(text), start + 8000)
            block = text[start:end]
            link = re.search(r'href="([^"]*/(av|video)/detail/(\d+))"', block)
            if not link:
                continue
            key = link.group(2) + "-" + link.group(3)
            if key in seen:
                continue
            seen.add(key)
            alt = re.search(r'alt="([^"]*)"', block)
            name = _clean(alt.group(1)) if alt else ""
            if not name:
                at = re.search(r'<a[^>]*class="[^"]*block[^"]*"[^>]*>([\s\S]*?)</a>', block)
                name = _clean(re.sub(r"<[^>]+>", " ", at.group(1))) if at else ""
            img = re.search(r'data-src="([^"]+)"', block) or re.search(r'<img\b[^>]*src="([^"]+)"', block)
            pic = _html.unescape(img.group(1)) if img else ""
            if pic.startswith("//"):
                pic = "https:" + pic
            if "poster_loading" in pic:
                pic = ""
            dur = re.search(r">\s*(\d{1,2}:\d{2}(?::\d{2})?)\s*<", block)
            out.append({
                "vod_id": key,
                "vod_name": name or ("视频 " + link.group(3)),
                "vod_pic": pic,
                "vod_remarks": dur.group(1) if dur else "",
            })
        return out

    def _list_page(self, text, pg):
        cards = self._cards(text)
        page = pg
        total = 0
        per = SIZE
        m = re.search(r'<ul[^>]*class="[^"]*pager[^"]*"[^>]*>', text or "", re.S)
        if m:
            attr = m.group(0)
            pm = re.search(r'data-page="(\d+)"', attr)
            tm = re.search(r'data-rec-total="(\d+)"', attr)
            nm = re.search(r'data-rec-per-page="(\d+)"', attr)
            if pm:
                page = int(pm.group(1))
            if tm:
                total = int(tm.group(1))
            if nm and int(nm.group(1)):
                per = int(nm.group(1))
        pages = (total + per - 1) // per if total else page
        if pages < page:
            pages = page
        return {"list": cards, "page": page, "pagecount": pages, "limit": per, "total": total or len(cards)}

    def _diag(self, msg):
        return [{"vod_id": "diag", "vod_name": "站点暂时无法访问: " + str(msg)[:60], "vod_pic": "", "vod_remarks": "稍后重试"}]

    def homeContent(self, filter=False):
        result = {"class": [{"type_id": cid, "type_name": name} for cid, name, _p in CATS], "filters": {}}
        try:
            result["list"] = self._cards(self._fetch("/video/new_update"))
        except Exception:
            result["list"] = []
        return result

    def homeVideoContent(self):
        try:
            return {"list": self._cards(self._fetch("/video/new_update"))}
        except Exception as e:
            return {"list": self._diag(e)}

    def categoryContent(self, tid, pg=1, filter=False, extend=None):
        try:
            pg = int(pg or 1)
        except Exception:
            pg = 1
        try:
            path = CAT_PATH.get(str(tid or ""), "/video/new_update")
            if pg > 1:
                path = path + "/" + str(pg)
            return self._list_page(self._fetch(path), pg)
        except Exception as e:
            return {"list": self._diag(e), "page": pg, "pagecount": pg, "limit": SIZE, "total": 0}

    def detailContent(self, ids):
        vid = str(ids[0] if isinstance(ids, (list, tuple)) else ids)
        m = re.match(r"^(av|video)-(\d+)$", vid.strip())
        typ = m.group(1) if m else "video"
        num = m.group(2) if m else re.sub(r"\D+", "", vid)
        key = typ + "-" + num
        try:
            text = self._fetch("/%s/detail/%s" % (typ, num))
            blk = re.search(r'<div\s+id=["\']mse["\']([\s\S]*?)>', text)
            seg = blk.group(1) if blk else ""
            um = re.search(r'data-url=["\']([^"\']+)["\']', seg)
            pm = re.search(r'data-poster=["\']([^"\']+)["\']', seg)
            hm = re.search(r"<h1[^>]*>([\s\S]*?)</h1>", text)
            name = _clean(re.sub(r"<[^>]+>", " ", hm.group(1))) if hm else ""
            play = _html.unescape(um.group(1)) if um else ""
            play = re.sub(r"([?&])preview=\d+&?", r"\1", play).rstrip("?&")
            pic = _html.unescape(pm.group(1)) if pm else ""
            if pic.startswith("//"):
                pic = "https:" + pic
            vod = {
                "vod_id": key,
                "vod_name": name or ("视频 " + num),
                "vod_pic": pic,
                "vod_content": "",
                "vod_remarks": "",
                "vod_play_from": "她欲视频",
                "vod_play_url": "播放$" + play,
            }
            return {"list": [vod]}
        except Exception as e:
            return {"list": [{"vod_id": key, "vod_name": "详情加载失败: " + str(e)[:60], "vod_pic": "", "vod_play_from": "她欲视频", "vod_play_url": ""}]}

    def searchContent(self, key, quick=False, pg=1):
        try:
            pg = int(pg or 1)
        except Exception:
            pg = 1
        try:
            kw = str(key or "").strip()
            if pg <= 1:
                path = "/video/search?keyword=" + urllib.parse.quote(kw)
            else:
                path = "/video/search/%s/%d" % (urllib.parse.quote(kw), pg)
            return self._list_page(self._fetch(path), pg)
        except Exception as e:
            return {"list": self._diag(e), "page": pg, "pagecount": pg, "limit": SIZE, "total": 0}

    def playerContent(self, flag, id, vipFlags=None):
        return {"parse": 0, "url": str(id or ""), "header": {"User-Agent": UA, "Referer": self.host + "/"}}

    def localProxy(self, param):
        try:
            if isinstance(param, str):
                param = dict(urllib.parse.parse_qsl(param))
            url = (param or {}).get("url") or (param or {}).get("u") or ""
            if not url:
                return [404, "text/plain", "not found"]
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": self.host + "/"})
            ctx = ssl._create_unverified_context()
            with urllib.request.urlopen(req, timeout=25, context=ctx) as r:
                raw = r.read()
                ctype = r.headers.get("Content-Type") or "application/octet-stream"
            return [200, ctype, raw]
        except Exception:
            return [502, "text/plain", "proxy error"]

    def isVideoFormat(self, url):
        return bool(re.search(r"\.(m3u8|mp4|flv|mkv|ts)(\?|$)", str(url), re.I))

    def manualVideoCheck(self):
        return False

    def action(self, action):
        return {}
