# 红果黄剧 FongMi 爬虫 v1.1.0（klxtx，2026-12-23）
#‍​​‌‌​‌‌​​​‌‌​‌​​​​‌‌​​‌​​​‌‌​‌​​​​‌‌​‌‌​​​‌‌​‌‌​​​‌‌​‌​‌​​‌‌​​​​​​‌‌​‌​​​​‌‌​‌​​‍
import base64
import gzip
import json
import re
import time
import urllib.parse
import urllib.error
import urllib.request
import zlib
from urllib.parse import urlsplit

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        def __init__(self):
            pass

TIMEOUT_MS = 8000
PAGE_SIZE = 24

COUNT_PATTERN = re.compile(
    r"(共\s*\d+\s*(集|首|部|个|条|话|片段)|全\s*\d+\s*(集|部)|解析汇聚)"
)


def _resp_status(obj, default=200):
    """从各家返回对象里取状态码。"""
    if isinstance(obj, dict):
        for k in ("code", "status", "statusCode", "status_code"):
            if k in obj:
                try:
                    n = int(obj.get(k) or 0)
                except Exception:
                    n = 0
                if n > 0:
                    return n
        return default
    for name in ("code", "status", "statusCode", "status_code"):
        try:
            v = getattr(obj, name)
        except Exception:
            continue
        if callable(v):
            continue
        try:
            n = int(v)
        except Exception:
            continue
        if n > 0:
            return n
    return default


def _resp_bytes(obj):
    """把 bytes / str / dict / okhttp Response / ResponseBody 统一成 bytes。"""
    if obj is None:
        return b""
    if isinstance(obj, (bytes, bytearray, memoryview)):
        return bytes(obj)
    if isinstance(obj, str):
        return obj.encode("utf-8", "ignore")
    if isinstance(obj, (tuple, list)):
        for it in obj:
            got = _resp_bytes(it)
            if got:
                return got
        return b""
    if isinstance(obj, dict):
        for k in ("content", "body", "text", "data", "bytes"):
            if k in obj:
                got = _resp_bytes(obj.get(k))
                if got:
                    return got
        return b""
    for name in ("content", "bytes", "body", "text", "string", "read", "decode", "toString"):
        try:
            v = getattr(obj, name)
        except Exception:
            continue
        try:
            if callable(v):
                v = v()
        except Exception:
            continue
        got = _resp_bytes(v)
        if got:
            return got
    try:
        return str(obj).encode("utf-8", "ignore")
    except Exception:
        return b""


def _deadline(fn, ms):
    """硬截止：到点没结果就抛，避免 home 卡死拖垮整个引擎调用。"""
    try:
        import threading
    except Exception:
        return fn()
    box = {}

    def _run():
        try:
            box["v"] = fn()
        except Exception as exc:
            box["e"] = exc

    th = None
    try:
        th = threading.Thread(target=_run)
        th.daemon = True
        th.start()
    except Exception:
        return fn()
    th.join(max(0.0, float(ms)) / 1000.0)
    if "v" in box:
        return box["v"]
    if "e" in box:
        raise box["e"]
    raise TimeoutError("deadline")


def _header_dict(raw_headers):
    hs = {}
    if raw_headers is None:
        return hs
    try:
        cookies = raw_headers.get_all("Set-Cookie") or []
    except Exception:
        cookies = []
    try:
        items = raw_headers.items()
    except Exception:
        items = []
    for k, v in items:
        if str(k).lower() == "set-cookie":
            continue
        hs[k] = v
    if cookies:
        hs["Set-Cookie"] = list(cookies)
    return hs

def format_remarks(brand="进吧影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


class Spider(BaseSpider):
    SITE = "https://huangju.net"
    API = "https://api.huangju.net"
    PLAY_PROXY = "https://play.uou.qzz.io"
    UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    MINOR_KEYS = ["萝莉", "幼女", "小学生", "中学生", "高三", "校园", "学生", "loli", "underage", "未成年", "女童", "师生"]
    CATEGORIES = [
        ("all", "全部"), ("adult", "成人"), ("urban", "都市"), ("qing-chun", "青春"),
        ("chuan-yue", "穿越"), ("yuan-chuang", "原创"), ("rebirth", "重生"), ("modern-romance", "现言"),
        ("brain-hole", "脑洞"), ("romance", "爱情"), ("suspense", "悬疑"), ("fantasy", "玄幻"),
        ("sweet-love", "甜宠"), ("family", "家庭"), ("nian-dai", "年代"), ("xian-xia", "仙侠"),
        ("gong-dou", "宫斗"), ("nu-xing-cheng-zhang", "女性成长"), ("qi-huan", "奇幻"), ("fan-zui", "犯罪"),
#‍​​‌‌​‌‌​​​‌‌​‌​​​​‌‌​​‌​​​‌‌​‌​​​​‌‌​‌‌​​​‌‌​‌‌​​​‌‌​‌​‌​​‌‌​​​​​​‌‌​‌​​​​‌‌​‌​​‍
        ("ling-yi", "灵异"), ("xi-ju", "喜剧"), ("qiu-sheng", "求生"), ("ancient-romance", "古言"),
        ("mo-gai", "魔改"), ("zhong-tian", "种田"), ("wu-xia", "武侠"), ("kong-bu", "恐怖"),
        ("revenge", "复仇"), ("liao-zhai-shuang-xiu-ling-yi-jiang-shi", "聊斋，双修，灵异，僵尸"), ("du-jia-yuan-chuang", "独家原创"), ("ke-huan", "科幻"),
        ("costume", "古装"), ("war-god", "战神"), ("jing-song", "惊悚"), ("du-shi-qing-gan", "都市情感"),
        ("shang-zhan", "商战"), ("dong-zuo", "动作"), ("nu-tong", "女同"), ("da-shen-jing-xuan", "大神精选"),
        ("quan-mou", "权谋"), ("counterattack", "逆袭"), ("son-in-law", "赘婿"), ("gu-du-yao-gun", "孤独摇滚"),
        ("cong-jing-cha-dao-ji-nu", "从警察到妓女"), ("xiu-xian", "修仙"), ("zhi-guai", "志怪"), ("kou-jiao", "口交"),
        ("shui-jing-bai", "水晶白"), ("tui-hun", "退婚"), ("fa-lu-xing-zhen", "法律刑侦"), ("min-guo-ai-qing", "民国爱情"),
        ("2600", "2600"), ("jia-ting-zhi-liao", "家庭治疗"), ("nie-xiao-qian", "聂小倩"), ("qu-mo-bu-cheng", "驱魔不成"),
        ("ai-shen-ye-chi-cu", "爱神也吃醋"), ("qing-she-yin-chuan", "青蛇淫传"), ("huang-dao", "荒岛"), ("jian-shi", "奸尸"),
        ("jing-ye-jiu-shi", "精液救世"), ("fu-sheng-nian-zhuan", "浮生辗转"), ("she-jing-chuan-yue", "射精穿越"), ("gao-bie-cuo-ai", "告别错爱"),
        ("lian-yu-shen-kong", "恋与深空"), ("zi-wei-bang", "自慰棒"), ("da-diao-mu", "大屌墓"), ("tong-ju", "同居"),
        ("er-ci-yuan", "二次元"), ("xian-ren", "仙人"), ("you-xi-tong-ren-ti-cai", "游戏同人题材"), ("ding-liu-nan-tuan", "顶流男团"),
        ("lao-shi", "老师"), ("an-hei-tong-hua", "暗黑童话"), ("wai-xing-shi-yan", "外星实验"), ("bi-jing-ke-zhan", "逼精客栈"),
        ("gui-mi", "闺蜜"), ("hun-yin", "婚姻"), ("chi-han-man-zhan", "痴汉，漫展"), ("jing-kang-zhi-bian", "靖康之变"),
        ("wu-di-liu", "无敌流"), ("po-xi-da-zhan", "婆媳大战"), ("shen-kong", "深空"), ("ba-ba-bu-zai-jia", "爸爸不在家"),
        ("da-xiao-jie-de-ri-chang", "大小姐的日常"), ("fan-sha", "反杀"), ("di-di", "滴滴"), ("yu-zhou-shi-kong-zhi-lu", "宇宙时空之旅"),
        ("sheng-cun", "生存"), ("gua-fu", "寡妇"), ("an-lian", "暗恋"), ("shuang-xiang-ben-fu", "双向奔赴"),
        ("md", "MD"), ("ps", "PS"), ("lu-chu", "露出"), ("xiang-cun", "乡村"),
        ("shi-yi", "失忆"), ("zhi-chang", "职场"), ("ren-qi-shu-nu", "人妻熟女"), ("hao-men-en-yuan", "豪门恩怨"),
    ]

    def __init__(self):
        super(Spider, self).__init__()
        self.siteName = "红果黄剧"
        self.siteUrl = self.SITE
        self.brandName = "进吧影视"
        self.brandActor = "TG群: @jin8top"
        self.brandDirector = "进吧影视"
        self.lineName = "进吧专线"
        self.options = {}

    def init(self, extend=""):
        self.siteUrl = self.SITE
        if isinstance(extend, dict):
            self.options = extend
        elif extend:
            text = str(extend).strip()
            if text.startswith("http"):
                self.options = {"host": text}
            else:
                try:
                    parsed = json.loads(text)
                    self.options = parsed if isinstance(parsed, dict) else {}
                except Exception:
                    self.options = {}
        host = str(self.options.get("host") or "").strip()
        if host.startswith("http"):
            self.siteUrl = host.rstrip("/")
        return None

    def isVideoFormat(self, url):
        path = urlsplit(str(url or "")).path.lower()
        return path.endswith((".m3u8", ".mpd", ".mp4", ".mkv", ".flv", ".mp3", ".m4a", ".aac"))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        self.options = {}
        return None

    def _skip_minor(self, name):
        n = str(name or "").lower()
        for k in self.MINOR_KEYS:
            if k in n:
                return True
        return False

    def _decode(self, raw, headers):
        raw = _resp_bytes(raw)
        enc = ""
        if isinstance(headers, dict):
            enc = headers.get("Content-Encoding") or headers.get("content-encoding") or ""
            if isinstance(enc, list):
                enc = enc[0] if enc else ""
        if raw.startswith(b"\x1f\x8b") or enc == "gzip":
            try:
                raw = gzip.decompress(raw)
            except Exception:
                pass
        elif enc == "deflate":
            try:
                raw = zlib.decompress(raw)
            except Exception:
                try:
                    raw = zlib.decompress(raw, -zlib.MAX_WBITS)
                except Exception:
                    pass
        return raw.decode("utf-8", "replace") if raw else ""

    def _sleep(self, ms):
        net = getattr(self, "net", None)
        fn = getattr(net, "sleep", None) if net is not None else None
        if callable(fn):
            try:
                fn(ms)
                return
            except Exception:
                pass
        try:
            time.sleep(max(0.0, float(ms)) / 1000.0)
        except Exception:
            pass

    def _raw(self, url, headers=None, timeout_ms=TIMEOUT_MS, method="GET", body=None):
        h = {}
        for k, v in (headers or {}).items():
            if v is not None:
                h[str(k)] = str(v)
        secs = max(2, int(timeout_ms / 1000))
        net = getattr(self, "net", None)
        fn = getattr(net, "req", None) if net is not None else None
        if callable(fn):
            options = {"headers": h, "timeout": timeout_ms, "buffer": 3}
            if str(method).upper() != "GET":
                options["method"] = str(method).upper()
                if body is not None:
                    options["body"] = body
            resp = None
            try:
                resp = fn(url, options)
            except TypeError:
                try:
                    resp = fn(url, h)
                except Exception:
                    resp = None
            except Exception:
                resp = None
            if isinstance(resp, dict) and not resp.get("error"):
                try:
                    code = int(resp.get("code") or 0)
                except Exception:
                    code = 0
                content = _resp_bytes(resp.get("content"))
                if content and code <= 0:
                    return 200, content, resp.get("headers") or {}
                if code > 0:
                    return code, content, resp.get("headers") or {}
        for name in ("fetch", "get", "getHtml"):
            fn = getattr(self, name, None)
            if not callable(fn):
                continue
            out = None
            try:
                out = fn(url, headers=h, timeout=secs)
            except TypeError:
                try:
                    out = fn(url, h, secs)
                except Exception:
                    out = None
            except Exception:
                out = None
            if isinstance(out, tuple) and len(out) >= 2:
                try:
                    return int(out[0]), _resp_bytes(out[1]), {}
                except Exception:
                    out = out[1]
            if out is not None:
                body = _resp_bytes(out)
                if body:
                    return _resp_status(out, 200), body, {}
        try:
            import requests
            r = requests.request(str(method).upper(), url, headers=h, data=body, timeout=secs)
            hs = {}
            for k, v in r.headers.items():
                if k.lower() != "set-cookie":
                    hs[k] = v
            try:
                multi = r.raw.headers.getlist("Set-Cookie")
            except Exception:
                multi = []
            if multi:
                hs["Set-Cookie"] = list(multi)
            return r.status_code, r.content, hs
        except Exception:
            pass
        try:
            data = None
            if body is not None:
                data = body.encode("utf-8") if isinstance(body, str) else body
            req = urllib.request.Request(url, data=data, headers=h, method=str(method).upper())
            with urllib.request.urlopen(req, timeout=secs) as r:
                return r.status, r.read(), _header_dict(r.headers)
        except urllib.error.HTTPError as e:
            try:
                return e.code, e.read(), (_header_dict(e.headers) if e.headers else {})
            except Exception:
                return e.code, b"", {}
        except Exception:
            return 0, b"", {}

    def _fetch(self, url, site_ref=True, timeout_ms=6000, tries=1):
        headers = {"User-Agent": self.UA, "Accept": "application/json", "Accept-Language": "zh-CN,zh;q=0.9"}
        if site_ref:
            headers["Referer"] = self.siteUrl + "/"
            headers["Origin"] = self.siteUrl
        for attempt in range(max(1, int(tries))):
            code, content, resp_headers = self._raw(url, headers, timeout_ms)
            if code:
                return code, self._decode(content, resp_headers), resp_headers
            if attempt == 0 and tries > 1:
                self._sleep(500)
        return 0, "", {}

    def _get_json(self, url, timeout_ms=6000, tries=1):
        status, text, _ = self._fetch(url, timeout_ms=timeout_ms, tries=tries)
        if status != 200 or not text:
            return None
        try:
            return json.loads(text)
        except Exception:
            return None

    def _card(self, it):
        if not isinstance(it, dict) or it.get("id") is None:
            return None
        title = str(it.get("title") or "")
        if self._skip_minor(title):
            return None
        slug = str(it.get("slug") or "")
        vid = (slug + "-" + str(it.get("id"))) if slug else str(it.get("id"))
        total = it.get("totalEpisodes")
        meta = "更新至" + str(total) + "集" if total else ""
        return {
            "vod_id": vid,
            "vod_name": title or vid,
            "vod_pic": str(it.get("coverUrl") or ""),
            "vod_remarks": format_remarks(self.brandName, meta),
            "style": {"type": "rect", "ratio": 0.67},
        }

    def _page_num(self, pg):
        try:
            page = int(pg)
        except Exception:
            page = 1
        return page if page >= 1 else 1

    def _empty(self, page):
        return {"list": [], "page": page, "pagecount": 1, "limit": PAGE_SIZE, "total": 0}

    def _list_page(self, query, page, timeout_ms=6000, tries=1):
        parts = ["page=" + str(page), "pageSize=" + str(PAGE_SIZE)]
        for k, v in query.items():
            parts.append(urllib.parse.quote(str(k), safe="") + "=" + urllib.parse.quote(str(v), safe=""))
        data = self._get_json(self.API + "/dramas?" + "&".join(parts), timeout_ms=timeout_ms, tries=tries)
        arr = data.get("items") if isinstance(data, dict) and isinstance(data.get("items"), list) else []
        total = 0
        if isinstance(data, dict):
            try:
                total = int(data.get("total") or 0)
            except Exception:
                total = 0
        out = []
        seen = set()
        for it in arr:
            card = self._card(it)
            if card and card["vod_id"] not in seen:
                seen.add(card["vod_id"])
                out.append(card)
        if not out:
            return self._empty(page)
        if total > 0:
            pagecount = (total + PAGE_SIZE - 1) // PAGE_SIZE
            return {"list": out, "page": page, "pagecount": pagecount, "limit": PAGE_SIZE, "total": total}
        pagecount = page + 1 if len(arr) >= PAGE_SIZE else page
        return {"list": out, "page": page, "pagecount": pagecount, "limit": PAGE_SIZE, "total": 0}

    def homeContent(self, filter):
        return {"class": [{"type_id": cid, "type_name": name} for cid, name in self.CATEGORIES]}

    def homeVideoContent(self):
        try:
            result = _deadline(lambda: self._list_page({}, 1, timeout_ms=3000, tries=1), 3200)
        except Exception:
            return {"list": []}
        if not isinstance(result, dict):
            return {"list": []}
        return {"list": result.get("list", [])}

    def categoryContent(self, tid, pg, filter, extend):
        page = self._page_num(pg)
        q = {}
        if tid and str(tid) != "all":
            q["category"] = str(tid)
        return self._list_page(q, page)

    def searchContent(self, key, quick, pg="1"):
        page = self._page_num(pg)
        if not str(key or "").strip():
            return self._empty(page)
        return self._list_page({"q": str(key)}, page)
#‍​​‌‌​‌‌​​​‌‌​‌​​​​‌‌​​‌​​​‌‌​‌​​​​‌‌​‌‌​​​‌‌​‌‌​​​‌‌​‌​‌​​‌‌​​​​​​‌‌​‌​​​​‌‌​‌​​‍

    def _brand_block(self):
        rule = ""
        for _ in range(28):
            rule += "━"
        return [
            "进吧影视交流群: @jin8top",
            "当前主站: %s" % self.siteUrl,
            rule
        ]

    def _summary_field(self, value):
        text = re.sub(r"\s+", " ", str(value or "")).strip()
        return text.replace("导演", "导·演")

    def _clean_intro(self, raw):
        kept = []
        for line in str(raw or "").split("\n"):
            text = re.sub(r"\s+", " ", line).strip()
            if not text:
                continue
            if "导演" in text:
                continue
            if COUNT_PATTERN.search(text):
                continue
            kept.append(text)
        body = " ".join(kept).strip()
        if not body:
            return ""
        if "导演" in body or COUNT_PATTERN.search(body):
            return ""
        return body

    def _structured_body(self, title, category, source_name, number, related_names):
        segments = []
        segments.append("标题：" + self._summary_field(title))
        if category:
            segments.append("分类：" + self._summary_field(category))
        segments.append("片源：" + self._summary_field(source_name))
        segments.append("编号：" + self._summary_field(number))
        if related_names:
            names = [self._summary_field(name) for name in related_names[:6]]
            names = [name for name in names if name]
            if names:
                segments.append("相关推荐：" + "、".join(names))
        kept = []
        for seg in segments:
            if COUNT_PATTERN.search(seg):
                continue
            kept.append(seg)
        body = " · ".join(kept)
        if "导演" in body or COUNT_PATTERN.search(body):
            return ""
        return body

    def _detail(self, video_id):
        vid = str(video_id or "").strip()
        if not vid:
            raise ValueError("empty video id")
        status, text, _ = self._fetch(self.API + "/dramas/" + urllib.parse.quote(vid, safe=""))
        data = None
        if text:
            try:
                data = json.loads(text)
            except Exception:
                data = None
        if status == 404:
            raise ValueError("未找到该视频")
        if not isinstance(data, dict) or not data.get("id"):
            raise RuntimeError("详情接口异常：HTTP %s" % status)
        title = str(data.get("title") or vid)
        desc = str(data.get("description") or data.get("seoDescription") or "")
        if self._skip_minor(title) or self._skip_minor(desc):
            raise ValueError("未找到该视频")
        raw_eps = data.get("episodes") if isinstance(data.get("episodes"), list) else []

        def ep_no(e):
            try:
                return float(e.get("epNo") or 0)
            except Exception:
                return 0

        episodes = []
        for e in sorted([e for e in raw_eps if isinstance(e, dict)], key=ep_no):
            if e.get("playable") is False or e.get("id") is None:
                continue
            name = str(e.get("title") or ("第" + str(e.get("epNo") or (len(episodes) + 1)) + "集"))
            name = name.replace("$", "").replace("#", "").strip() or ("第" + str(len(episodes) + 1) + "集")
            val = json.dumps({"episodeId": str(e.get("id"))}, ensure_ascii=False)
            episodes.append(name + "$" + val)
        if not episodes:
            raise RuntimeError("详情无可播选集，接口异常")
        total = data.get("totalEpisodes") or len(episodes)
        category = data.get("category") if isinstance(data.get("category"), dict) else {}
        cat_name = str(category.get("name") or "").strip()
        cover = str(data.get("coverUrl") or data.get("coverHUrl") or "")
        content_lines = self._brand_block()
        body = self._clean_intro(desc)
        if not body:
            body = self._structured_body(title, cat_name, self.lineName, vid, [])
        if body:
            content_lines.append(body)
        vod = {
            "vod_id": vid,
#‍​​‌‌​‌‌​​​‌‌​‌​​​​‌‌​​‌​​​‌‌​‌​​​​‌‌​‌‌​​​‌‌​‌‌​​​‌‌​‌​‌​​‌‌​​​​​​‌‌​‌​​​​‌‌​‌​​‍
            "vod_name": title,
            "vod_pic": cover,
            "vod_bg": cover,
            "vod_background": cover,
            "vod_banner": cover,
            "vod_remarks": format_remarks(self.brandName, "共" + str(total) + "集"),
            "vod_actor": self.brandActor,
            "vod_director": self.brandDirector,
            "vod_content": "\n".join(content_lines),
            "vod_play_from": self.lineName,
            "vod_play_url": "#".join(episodes),
            "style": {"type": "rect", "ratio": 0.67},
        }
        if cat_name:
            vod["type_name"] = cat_name
            vod["vod_tag"] = cat_name
        if data.get("year"):
            vod["vod_year"] = str(data.get("year"))
        return {"list": [vod]}

    def detailContent(self, ids):
        if not ids:
            return {"list": []}
        try:
            responses = [self._detail(video_id) for video_id in ids]
        except Exception as e:
            return {"list": [], "msg": str(e)}
        merged = []
        for response in responses:
            merged.extend(response.get("list", []))
        result = dict(responses[0])
        result["list"] = merged
        return result

    def _device(self):
        dev = getattr(self, "_device_id", "")
        if dev:
            return dev
        try:
            import uuid
            dev = str(uuid.uuid4())
        except Exception:
            dev = "android-%d-%d" % (int(time.time()), int(time.time() * 1000) % 1000000)
        self._device_id = dev
        return dev

    def _token(self):
        tok = getattr(self, "_tk", "")
        exp = getattr(self, "_tk_exp", 0) or 0
        if tok and time.time() < exp - 120:
            return tok
        headers = {
            "User-Agent": self.UA,
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Origin": self.siteUrl,
            "Referer": self.siteUrl + "/",
        }
        body = json.dumps({"deviceId": self._device()})
        code, content, resp_headers = self._raw(
            self.API + "/auth/guest", headers, 5000, method="POST", body=body)
        text = self._decode(content, resp_headers)
        token = ""
        if code in (200, 201) and text:
            try:
                data = json.loads(text)
                token = str(data.get("token") or "")
            except Exception:
                token = ""
        if not token:
            self._tk = ""
            self._tk_exp = 0
            return ""
        exp = time.time() + 3600
        try:
            seg = token.split(".")[1]
            seg += "=" * (-len(seg) % 4)
            info = json.loads(base64.urlsafe_b64decode(seg.encode("utf-8")))
            exp = float(info.get("exp") or exp)
        except Exception:
            pass
        self._tk = token
        self._tk_exp = exp
        return token

    def _pick_cookie(self, headers):
        if not isinstance(headers, dict):
            return ""
        raw = headers.get("Set-Cookie") or headers.get("set-cookie")
        if not raw:
            return ""
        values = raw if isinstance(raw, list) else [raw]
        parts = []
        for v in values:
            first = str(v).split(";")[0].strip()
            if "=" in first:
                parts.append(first)
        return "; ".join(parts)

    def _play_result(self, url, headers):
        path = urlsplit(str(url or "")).path.lower()
        result = {"parse": 0, "playUrl": "", "url": url, "header": headers}
        if not path.endswith((".m3u8", ".mp4", ".flv", ".ts")):
            result["format"] = "hls"
        return result

    def _resolve_via_proxy(self, eid):
        url = self.PLAY_PROXY + "/?episodeId=" + urllib.parse.quote(eid, safe="")
        code, content, resp_headers = self._raw(
            url, {"User-Agent": self.UA, "Referer": self.siteUrl + "/"}, 4000)
        status = code
        text = self._decode(content, resp_headers)
        if status != 200 or not text:
            return None
        try:
            data = json.loads(text)
        except Exception:
            return None
        if not isinstance(data, dict) or not data.get("ok") or not data.get("url"):
            return None
        signed = str(data["url"])
        qpos = signed.find("?")
        raw_url = signed[:qpos] if qpos >= 0 else signed
        kv = {}
        if qpos >= 0:
            for item in signed[qpos + 1:].split("&"):
                eq = item.find("=")
                if eq > 0:
                    kv[item[:eq]] = item[eq + 1:]
        headers = {"User-Agent": self.UA, "Referer": self.siteUrl + "/"}
        if kv.get("Policy") and kv.get("Signature") and kv.get("Key-Pair-Id"):
            headers["Cookie"] = ("CloudFront-Policy=" + kv["Policy"] +
                                 "; CloudFront-Signature=" + kv["Signature"] +
                                 "; CloudFront-Key-Pair-Id=" + kv["Key-Pair-Id"])
        return self._play_result(raw_url, headers)

    def _resolve_direct(self, eid):
        url = self.API + "/play/" + urllib.parse.quote(eid, safe="")
        base_headers = {
            "User-Agent": self.UA,
            "Accept": "application/json",
            "Referer": self.siteUrl + "/",
            "Origin": self.siteUrl,
        }
        status = 0
        resp_headers = {}
        data = None
        for attempt in range(2):
            headers = dict(base_headers)
            token = self._token()
            if token:
                headers["Authorization"] = "Bearer " + token
            status, content, resp_headers = self._raw(url, headers, 5000)
            text = self._decode(content, resp_headers)
            data = None
            if status == 200 and text:
                try:
                    data = json.loads(text)
                except Exception:
                    data = None
            if isinstance(data, dict) and data.get("url"):
                break
            if status in (401, 403) and attempt == 0:
                self._tk = ""
                self._tk_exp = 0
                continue
            return None
        if not isinstance(data, dict):
            return None
        play_url = str(data.get("url") or "")
        if not play_url:
            return None
        headers = {"User-Agent": self.UA, "Referer": self.siteUrl + "/"}
        cookie = self._pick_cookie(resp_headers)
        if cookie:
            headers["Cookie"] = cookie
        return self._play_result(play_url, headers)

    def _playable(self, result):
        if not isinstance(result, dict):
            return False
        url = str(result.get("url") or "")
        if "Policy=" in url and "Signature=" in url:
            return True
        cookie = str((result.get("header") or {}).get("Cookie") or "")
        return "CloudFront-" in cookie

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        eid = ""
        try:
            data = json.loads(id)
            if isinstance(data, dict):
                eid = str(data.get("episodeId") or "").strip()
        except Exception:
            pass
        headers = {"User-Agent": self.UA, "Referer": self.siteUrl + "/"}
        if not eid:
            return {"parse": 1, "playUrl": "", "url": "", "header": headers}
        direct = self._resolve_direct(eid)
        if self._playable(direct):
            return direct
        if time.time() >= getattr(self, "_proxy_retry_at", 0):
            result = self._resolve_via_proxy(eid)
            if result:
                return result
            self._proxy_retry_at = time.time() + 600
        if direct:
            return direct
        return {"parse": 1, "playUrl": "", "url": "", "header": headers}

    def action(self, action):
        return {"msg": "ok"}

    def liveContent(self, url=""):
        return ""

    def proxy(self, params):
        return [404, "text/plain; charset=utf-8", "Proxy not configured"]

# --- System Signature ---
#‍​​‌‌​‌‌​​​‌‌​‌​​​​‌‌​​‌​​​‌‌​‌​​​​‌‌​‌‌​​​‌‌​‌‌​​​‌‌​‌​‌​​‌‌​​​​​​‌‌​‌​​​​‌‌​‌​​‍
