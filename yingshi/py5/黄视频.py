import html
import json
import re
from urllib.parse import quote, urljoin
import requests
try:
    from base.spider import Spider as _BaseSpider
except Exception:
    class _BaseSpider(object):
        pass
SITE = "https://huang.video"
HOSTS = [SITE]
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
BLOCK_MARKERS = ("Attention Required!", "<title>Just a moment", "cf-challenge")
CATEGORIES = [("all", "全部视频"), ("shorts", "最新AI短剧"), ("tangxin", "糖心Vlog"), ("influencers", "网红福利姬"), ("tanhua", "探花大神"), ("pmv", "PMV"), ("asmr", "ASMR"), ("creators", "博主")]
SORTS = [("latest", "最新"), ("popular", "最热门"), ("popular_24h", "24h最热"), ("popular_7d", "7天最热")]
def _diag(msg):
    return [{"vod_id": "diag", "vod_name": "站点暂时无法访问: " + str(msg)[:60], "vod_pic": "", "vod_remarks": "稍后重试"}]
def _diag_detail():
    return {"list": [{"vod_id": "diag", "vod_name": "站点暂时无法访问", "vod_pic": "", "vod_remarks": "稍后重试", "vod_content": "源站暂时无法访问或已变更，请稍后重试。", "vod_play_from": "提示", "vod_play_url": "稍后重试$diag"}]}
def _safe_name(value):
    return str(value or "").replace("#", "＃").replace("$", "＄").strip()
def _clean(value):
    return html.unescape(re.sub(r"<[^>]+>", "", str(value or ""))).strip()
def _validate(text):
    if not text or len(text) < 500:
        return False
    return not any(m in text for m in BLOCK_MARKERS)
def _get(path, timeout=20):
    last = None
    for host in HOSTS:
        url = path if path.startswith("http") else host + path
        for _ in range(2):
            try:
                r = requests.get(url, headers={"User-Agent": UA, "Referer": host + "/", "Accept-Language": "zh-CN,zh;q=0.9"}, timeout=timeout)
                if r.status_code == 200 and _validate(r.text):
                    return r.text
                last = Exception("HTTP %s" % r.status_code)
            except Exception as e:
                last = e
    raise last or Exception("请求失败")
def _cards(page_html, host):
    cards = []
    seen = set()
    for m in re.finditer(r'<article id="(video|series)_(\d+)"[^>]*>(.*?)</article>', page_html, re.S):
        kind, vid, block = m.group(1), m.group(2), m.group(3)
        key = kind + vid
        if key in seen:
            continue
        seen.add(key)
        title = ""
        tm = re.search(r'aria-label="([^"]+)"', block) or re.search(r'class="line-clamp-2"[^>]*>(.*?)</a>', block, re.S)
        if tm:
            title = _clean(tm.group(1))
        pic = ""
        pm = re.search(r'<img[^>]+src="([^"]+)"', block)
        if pm:
            pic = urljoin(host + "/", html.unescape(pm.group(1)))
        dur = ""
        dm = re.search(r'tabular-nums">([^<]+)<', block)
        if dm:
            dur = dm.group(1).strip()
        creator = ""
        cm = re.search(r'href="/creators/[^"]+"[^>]*>(.*?)</a>', block, re.S)
        if cm:
            creator = _clean(cm.group(1))
        cards.append({"vod_id": ("series:" + vid) if kind == "series" else vid, "vod_name": _safe_name(title), "vod_pic": pic, "vod_remarks": dur or creator})
    return cards
def _pagecount(page_html, page):
    pages = [int(x) for x in re.findall(r'page=(\d+)', page_html)]
    return max(pages + [page])
def _result(cards, page, pagecount):
    if not cards:
        return {"page": page, "pagecount": page, "limit": 24, "total": 1, "list": _diag("暂无内容")}
    total = (pagecount - 1) * 24 + len(cards) if page >= pagecount else pagecount * 24
    return {"page": page, "pagecount": pagecount, "limit": 24, "total": total, "list": cards}
class Spider(_BaseSpider):
    def getName(self):
        return "黄视频"
    def init(self, extend=""):
        self.ext = {}
        if isinstance(extend, dict):
            self.ext = extend
        elif extend:
            try:
                self.ext = json.loads(extend)
            except Exception:
                self.ext = {}
        host = str(self.ext.get("host") or "").rstrip("/")
        if host and host not in HOSTS:
            HOSTS.insert(0, host)
    def isVideoFormat(self, url):
        return bool(re.search(r"\.(m3u8|mp4)(\?|$)", str(url or ""), re.I))
    def manualVideoCheck(self):
        return False
    def homeContent(self, filter=False):
        classes = [{"type_id": tid, "type_name": name} for tid, name in CATEGORIES]
        filters = {}
        for tid, _name in CATEGORIES:
            if tid in ("creators",):
                continue
            filters[tid] = [{"key": "sort", "name": "排序", "value": [{"n": "全部", "v": ""}] + [{"n": n, "v": v} for v, n in SORTS]}]
        try:
            lst = self.homeVideoContent().get("list", [])
        except Exception:
            lst = _diag("站点无法访问")
        return {"class": classes, "filters": filters, "list": lst}
    def homeVideoContent(self):
        try:
            return {"list": _cards(_get("/videos"), HOSTS[0]) or _diag("站点无法访问")}
        except Exception:
            return {"list": _diag("站点无法访问")}
    def categoryContent(self, tid, pg=1, filter=False, extend=None):
        try:
            page = max(1, int(pg))
        except Exception:
            page = 1
        tid = str(tid or "all")
        ext = extend if isinstance(extend, dict) else {}
        sort = str(ext.get("sort") or "")
        try:
            if tid.startswith("creator:"):
                slug = tid.split(":", 1)[1]
                path = "/creators/" + quote(slug) + ("?page=%d" % page if page > 1 else "")
                page_html = _get(path)
                return _result(_cards(page_html, HOSTS[0]), page, _pagecount(page_html, page))
            if tid == "creators":
                page_html = _get("/creators")
                cards = []
                seen = set()
                for slug, name in re.findall(r'href="/creators/([^"?/]+)"[^>]*>\s*<div class="card-body[^>]*>\s*<h3[^>]*>(.*?)</h3>', page_html, re.S):
                    if slug in seen:
                        continue
                    seen.add(slug)
                    cards.append({"vod_id": "creator:" + slug, "vod_name": _safe_name(_clean(name)), "vod_pic": "", "vod_remarks": "", "vod_tag": "folder"})
                return {"page": 1, "pagecount": 1, "limit": len(cards), "total": len(cards), "list": cards or _diag("暂无内容")}
            base = "/videos" if tid == "all" else "/c/" + tid
            params = []
            if sort:
                params.append("sort=" + quote(sort))
            if page > 1:
                params.append("page=%d" % page)
            path = base + ("?" + "&".join(params) if params else "")
            page_html = _get(path)
            return _result(_cards(page_html, HOSTS[0]), page, _pagecount(page_html, page))
        except Exception:
            return {"page": page, "pagecount": page, "limit": 24, "total": 1, "list": _diag("站点无法访问")}
    def detailContent(self, ids):
        sid = str(ids[0] if isinstance(ids, (list, tuple)) and ids else ids)
        if sid == "diag":
            return _diag_detail()
        try:
            if sid.startswith("series:"):
                page_html = _get("/series/" + sid.split(":", 1)[1])
                title = _clean((re.search(r'<h1[^>]*>(.*?)</h1>', page_html, re.S) or [None, ""])[1])
                pic = (re.search(r'property="og:image" content="([^"]+)"', page_html) or [None, ""])[1]
                desc = _clean((re.search(r'name="description" content="([^"]+)"', page_html) or [None, ""])[1])
                eps = []
                seen = set()
                for vid in re.findall(r'href="/videos/(\d+)"', page_html):
                    if vid not in seen:
                        seen.add(vid)
                        eps.append("第%d集$%s" % (len(eps) + 1, vid))
                return {"list": [{"vod_id": sid, "vod_name": _safe_name(title), "vod_pic": pic, "vod_remarks": "%d集" % len(eps), "vod_content": desc, "vod_play_from": "黄视频", "vod_play_url": "#".join(eps)}]}
            if sid.startswith("creator:"):
                slug = sid.split(":", 1)[1]
                page_html = _get("/creators/" + quote(slug))
                title = _clean((re.search(r'<h1[^>]*>(.*?)</h1>', page_html, re.S) or [None, slug])[1])
                cards = _cards(page_html, HOSTS[0])
                eps = ["%s$%s" % (_safe_name(c["vod_name"])[:40] or "视频", c["vod_id"]) for c in cards]
                return {"list": [{"vod_id": sid, "vod_name": _safe_name(title), "vod_pic": cards[0]["vod_pic"] if cards else "", "vod_remarks": "", "vod_content": "", "vod_actor": title, "vod_play_from": "黄视频", "vod_play_url": "#".join(eps)}]}
            page_html = _get("/videos/" + quote(sid))
            info = {}
            lm = re.search(r'<script type="application/ld\+json">(.*?)</script>', page_html, re.S)
            if lm:
                try:
                    info = json.loads(lm.group(1))
                except Exception:
                    info = {}
            title = info.get("name") or _clean((re.search(r'<h1[^>]*>(.*?)</h1>', page_html, re.S) or [None, ""])[1])
            thumbs = info.get("thumbnailUrl") or []
            pic = thumbs[0] if thumbs else (re.search(r'property="og:image" content="([^"]+)"', page_html) or [None, ""])[1]
            creator = _clean((re.search(r'href="/creators/[^"]+"[^>]*>(.*?)</a>', page_html, re.S) or [None, ""])[1])
            desc = _clean(info.get("description") or (re.search(r'name="description" content="([^"]+)"', page_html) or [None, ""])[1])
            return {"list": [{"vod_id": sid, "vod_name": _safe_name(title), "vod_pic": pic, "vod_year": str(info.get("uploadDate") or "")[:4], "vod_remarks": "", "vod_actor": creator, "vod_content": desc, "vod_play_from": "黄视频", "vod_play_url": "播放$" + sid}]}
        except Exception:
            return _diag_detail()
    def searchContent(self, key, quick=False, pg="1"):
        try:
            page = max(1, int(pg))
        except Exception:
            page = 1
        try:
            path = "/search?q=" + quote(str(key or "")) + ("&page=%d" % page if page > 1 else "")
            page_html = _get(path)
            return _result(_cards(page_html, HOSTS[0]), page, _pagecount(page_html, page))
        except Exception:
            return {"page": page, "pagecount": page, "limit": 24, "total": 1, "list": _diag("搜索失败")}
    def playerContent(self, flag, id, vipFlags=None):
        vid = str(id or "")
        if vid == "diag":
            return {"parse": 1, "jx": 0, "playUrl": "", "url": "", "header": {}}
        try:
            page_html = _get("/videos/" + quote(vid))
            m = re.search(r'https?://[^"\'\\ ]+?\.m3u8[^"\'\\ ]*', page_html)
            if m:
                return {"parse": 0, "jx": 0, "playUrl": "", "url": html.unescape(m.group(0)), "header": {"User-Agent": UA, "Referer": HOSTS[0] + "/"}}
        except Exception:
            pass
        return {"parse": 1, "jx": 0, "playUrl": "", "url": HOSTS[0] + "/videos/" + vid, "header": {"User-Agent": UA, "Referer": HOSTS[0] + "/"}}
    def localProxy(self, param):
        return [404, "text/plain; charset=utf-8", b"not found"]
    def proxy(self, param):
        return self.localProxy(param)
