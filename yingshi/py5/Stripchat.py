# -*- coding: utf-8 -*-
# Stripchat 直播 v1.0.0（凡人修仙 Python Spider，纯直连，2026-12-27 实测）
# 官方免登录 API：/api/front/models 列表、/api/front/v4/models/search/group/username 搜索。
# 取播：edge-hls master 清单 -> 变体清单须带 psch=v2&pkey=<master内PSCH值>，
# 否则回广告清单；变体清单分片 URI 经 Mouflon 混淆，localProxy 解码重写后回播放器。
# 公开房免费直播；群秀/私密房需 token，选集标注锁定，不假装免费。
import re
import json
import time
import base64
import requests
from urllib.parse import quote, parse_qs
from base.spider import Spider

# 模块级共享 session：宿主每调用新建实例也不冷启动（Netdrama 冷连接教训）
_SESSION = requests.Session()
_MASTER_CACHE = {}   # model_id -> (ts, pkey, [(name,url,resolution)])
_DETAIL_CACHE = {}   # username -> (ts, model dict)
_MOUFLON_KEY = base64.b64decode("YzWScuyQRGAGcxx1KIJmiQ7BY9Vi35ftwLqUOVO8uoo=")

CLASSES = [
    {"type_id": "girls", "type_name": "女直播"},
    {"type_id": "couples", "type_name": "情侣"},
    {"type_id": "trans", "type_name": "变性"},
    {"type_id": "men", "type_name": "男直播"},
]
TAG_FILTERS = [
    {"n": "全部", "v": ""},
    {"n": "中国", "v": "tagLanguageChinese"},
    {"n": "亚洲", "v": "ethnicityAsian"},
    {"n": "白人", "v": "ethnicityWhite"},
    {"n": "拉丁", "v": "ethnicityLatino"},
    {"n": "混血", "v": "ethnicityMultiracial"},
    {"n": "印度", "v": "ethnicityIndian"},
    {"n": "阿拉伯", "v": "ethnicityMiddleEastern"},
    {"n": "黑人", "v": "ethnicityEbony"},
    {"n": "新主播", "v": "autoTagNew"},
    {"n": "手机直播", "v": "mobile"},
]
STATUS_LABEL = {
    "public": "直播中",
    "groupShow": "群秀·需token锁定",
    "private": "私密秀·需token锁定",
    "p2p": "私密秀·需token锁定",
    "off": "已下播",
}


class Spider(Spider):
    def __init__(self):
        self.host = "https://zh.stripchat.com"
        self.name = "Stripchat"
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Linux; Android 12; Pixel 6) AppleWebKit/537.36 "
                          "(KHTML, like Gecko) Chrome/122.0 Mobile Safari/537.36",
            "Referer": self.host + "/",
            "Origin": self.host,
        }
        self.session = _SESSION

    def init(self, extend=""):
        return True

    def getName(self):
        return self.name

    def isVideoFormat(self, url):
        return bool(url) and bool(re.search(r"\.(m3u8|mp4)(\?|#|$)", url, re.I))

    def manualVideoCheck(self):
        return False

    # ---------- 请求（重试+SSL兜底，限时） ----------
    def _req(self, url, timeout=12, params=None):
        for attempt in range(3):
            try:
                r = self.session.get(url, headers=self.headers, params=params,
                                     timeout=timeout)
                if r.status_code in (200, 206):
                    r.encoding = "utf-8"
                    return r
            except requests.exceptions.SSLError:
                try:
                    r = self.session.get(url, headers=self.headers, params=params,
                                         timeout=timeout, verify=False)
                    if r.status_code in (200, 206):
                        r.encoding = "utf-8"
                        return r
                except Exception:
                    pass
            except Exception:
                pass
            if attempt < 2:
                time.sleep(0.5 * (attempt + 1))
        return None

    def _json(self, url, params=None, timeout=12):
        r = self._req(url, timeout=timeout, params=params)
        if r is None:
            return None
        try:
            return r.json()
        except Exception:
            return None

    # ---------- 列表 ----------
    def _item(self, m):
        username = str(m.get("username") or "")
        status = str(m.get("status") or "")
        viewers = m.get("viewersCount") or 0
        label = STATUS_LABEL.get(status, status)
        remarks = "%s · %s人" % (label, viewers) if viewers else label
        if m.get("isHd"):
            remarks += " · HD"
        pic = m.get("previewUrlThumbSmall") or m.get("avatarUrl") or ""
        if pic.startswith("/"):
            pic = "https://static-proxy.strpst.com" + pic
        return {"vod_id": username, "vod_name": username, "vod_pic": pic,
                "vod_remarks": remarks}

    def _models(self, tid, page, tag=""):
        limit = 60
        params = {"primaryTag": tid, "limit": limit,
                  "offset": limit * (page - 1), "sortBy": "viewersRating"}
        if tag:
            params["filterGroupTags"] = '[["%s"]]' % tag
        data = self._json(self.host + "/api/front/models", params=params)
        if not data:
            return [], 0
        models = data.get("models") or []
        total = int(data.get("filteredCount") or 0)
        return models, total

    def homeContent(self, filter=False):
        models, _ = self._models("girls", 1)
        filters = {c["type_id"]: [{"key": "tag", "name": "筛选",
                                   "value": TAG_FILTERS}] for c in CLASSES}
        return {"class": CLASSES, "filters": filters,
                "list": [self._item(m) for m in models]}

    def homeVideoContent(self):
        try:
            models, _ = self._models("girls", 1)
            return {"list": [self._item(m) for m in models]}
        except Exception:
            return {"list": []}

    def categoryContent(self, tid, pg="1", filter=False, extend=None):
        page = int(pg) if str(pg).isdigit() and int(pg) > 0 else 1
        tag = ""
        if isinstance(extend, dict):
            tag = str(extend.get("tag") or "")
        models, total = self._models(tid, page, tag)
        # filteredCount 官方封顶 1000，offset 超过仍有数据：满页就允许继续翻
        pagecount = (total + 59) // 60 if total else page
        if len(models) >= 60:
            pagecount = max(pagecount, page + 1)
        return {"list": [self._item(m) for m in models],
                "page": page, "pagecount": pagecount, "limit": 60,
                "total": total}

    # ---------- 详情/取播 ----------
    def _lookup(self, username):
        now = time.time()
        hit = _DETAIL_CACHE.get(username)
        if hit and now - hit[0] < 60:
            return hit[1]
        found = None
        for tid in ("girls", "couples", "trans", "men"):
            data = self._json(
                self.host + "/api/front/v4/models/search/group/username",
                params={"query": username, "limit": 20, "primaryTag": tid})
            for m in (data or {}).get("models") or []:
                if str(m.get("username")) == username:
                    found = m
                    break
            if found:
                break
        if found:
            _DETAIL_CACHE[username] = (now, found)
        return found

    def _master(self, model_id):
        now = time.time()
        hit = _MASTER_CACHE.get(str(model_id))
        if hit and now - hit[0] < 30:
            return hit[1], hit[2]
        url = ("https://edge-hls.doppiocdn.media/hls/%s/master/%s_auto.m3u8"
               % (model_id, model_id))
        r = self._req(url, timeout=8)
        if r is None:
            return "", []
        pkeys = re.findall(r"MOUFLON:PSCH:v2:(\S+)", r.text)
        variants = []
        lines = r.text.splitlines()
        for i, line in enumerate(lines):
            if line.startswith("#EXT-X-STREAM-INF") and i + 1 < len(lines):
                name_m = re.search(r'NAME="([^"]+)"', line)
                res_m = re.search(r"RESOLUTION=(\d+x\d+)", line)
                variants.append((name_m.group(1) if name_m else "auto",
                                 lines[i + 1].strip(),
                                 res_m.group(1) if res_m else ""))
        # 实测：master 的 PSCH 列表里只有特定 pkey 能正确解 Mouflon，其余解出乱码
        pkey = "Fq6m2TO2ZeBkRPm9" if "Fq6m2TO2ZeBkRPm9" in pkeys else (
            pkeys[0] if pkeys else "")
        if variants:
            _MASTER_CACHE[str(model_id)] = (now, pkey, variants)
        return pkey, variants

    def detailContent(self, ids):
        username = str(ids[0]) if ids else ""
        m = self._lookup(username)
        if not m:
            return {"list": []}
        model_id = m.get("id")
        status = str(m.get("status") or "")
        label = STATUS_LABEL.get(status, status)
        pic = m.get("previewUrlThumbBig") or m.get("previewUrlThumbSmall") or ""
        if pic.startswith("/"):
            pic = "https://static-cdn.strpst.com" + pic
        eps = []
        if status == "public" and m.get("isLive"):
            # 详情预取 master（热连接+缓存），内联取播零等待；默认最高档排第一
            _, variants = self._master(model_id)
            for name, _url, res in variants:
                ep_name = "直播·%s%s" % (name, (" " + res) if res else "")
                eps.append("%s$%s|%s" % (ep_name, model_id, name))
            if not eps:
                eps.append("直播$%s|source" % model_id)
        else:
            eps.append("%s$locked|%s" % (label, username))
        content = "状态：%s；观看人数：%s" % (label, m.get("viewersCount") or 0)
        if status != "public":
            content += "。群秀/私密秀需 token 解锁，公开房免费直播。"
        return {"list": [{
            "vod_id": username, "vod_name": username, "vod_pic": pic,
            "vod_remarks": label, "vod_year": "", "vod_area": str(m.get("country") or ""),
            "vod_content": content,
            "vod_play_from": "Stripchat",
            "vod_play_url": "#".join(eps),
        }]}

    def searchContent(self, key, quick=False, pg="1"):
        key = str(key or "").strip()
        if not key or (str(pg).isdigit() and int(pg) > 1):
            return {"list": []}
        out, seen = [], set()
        for tid in ("girls", "couples", "trans", "men"):
            data = self._json(
                self.host + "/api/front/v4/models/search/group/username",
                params={"query": key, "limit": 60, "primaryTag": tid})
            for m in (data or {}).get("models") or []:
                u = str(m.get("username") or "")
                if u and u not in seen:
                    seen.add(u)
                    out.append(self._item(m))
            if out and quick:
                break
        # 直播中的排前面
        out.sort(key=lambda x: 0 if "直播中" in x["vod_remarks"] else 1)
        return {"list": out}

    def _proxy_base(self):
        try:
            if hasattr(self, "getProxyUrl"):
                return self.getProxyUrl() or ""
        except Exception:
            pass
        return ""

    def playerContent(self, flag, id, vipFlags=None):
        raw = str(id or "")
        if raw.startswith("locked|"):
            username = raw.split("|", 1)[1]
            return {"parse": 1, "url": "%s/%s" % (self.host, quote(username)),
                    "header": dict(self.headers),
                    "msg": "该房间为群秀/私密秀，需 token 解锁；公开房可直接播放"}
        model_id, _, want = raw.partition("|")
        want = want or "source"
        pkey, variants = self._master(model_id)
        chosen = None
        for name, url, _res in variants:
            if name == want:
                chosen = url
                break
        if chosen is None and variants:
            chosen = variants[0][1]
        if not chosen:
            return {"parse": 1, "url": self.host + "/",
                    "header": dict(self.headers), "msg": "主播可能已下播"}
        sep = "&" if "?" in chosen else "?"
        full = "%s%spsch=v2&pkey=%s" % (chosen, sep, pkey)
        base = self._proxy_base()
        if base:
            u = base64.urlsafe_b64encode(full.encode("utf-8")).decode("ascii")
            joiner = "&" if "?" in base else "?"
            url = "%s%stype=m3u8&u=%s" % (base, joiner, u)
        else:
            url = full
        return {"parse": 0, "url": url, "format": "hls",
                "header": dict(self.headers)}

    # ---------- localProxy：Mouflon 清单解码重写 ----------
    @staticmethod
    def _norm_param(param):
        if isinstance(param, str):
            s = param.strip()
            if s.startswith("{"):
                try:
                    param = json.loads(s)
                except Exception:
                    param = {}
            else:
                param = parse_qs(s)
        if not isinstance(param, dict):
            return {}
        return {k: (v[0] if isinstance(v, (list, tuple)) and v else v)
                for k, v in param.items()}

    @staticmethod
    def _mouflon_decode(enc_rev):
        enc = enc_rev[::-1]
        enc += "=" * (-len(enc) % 4)
        raw = base64.b64decode(enc)
        plain = bytes(b ^ _MOUFLON_KEY[i % len(_MOUFLON_KEY)]
                      for i, b in enumerate(raw))
        return plain.decode("utf-8")

    def _process_playlist(self, text):
        lines = text.splitlines()
        for i, line in enumerate(lines):
            if line.startswith("#EXT-X-MOUFLON:URI:") and i + 1 < len(lines):
                mouflon = line.split(":", 2)[2].strip()
                try:
                    enc = re.sub(r"(_part\d+)?\.mp4$", "", mouflon).rsplit("_", 2)[1]
                    decoded = self._mouflon_decode(enc)
                    lines[i + 1] = re.sub(
                        r"https://media-hls\.doppiocdn\.\w+/b-hls-\d+/media\.mp4",
                        mouflon.replace(enc, decoded), lines[i + 1])
                except Exception:
                    pass
        return "\n".join(lines) + "\n"

    def localProxy(self, param):
        p = self._norm_param(param)
        if p.get("type") != "m3u8":
            return None
        u = str(p.get("u") or "")
        try:
            raw_url = base64.urlsafe_b64decode(
                u + "=" * (-len(u) % 4)).decode("utf-8")
        except Exception:
            raw_url = u
        if "doppiocdn" not in raw_url:
            return [404, "text/plain", b"", {}]
        r = self._req(raw_url, timeout=8)
        if r is None:
            return [404, "text/plain", b"", {}]
        body = self._process_playlist(r.text)
        return [200, "application/vnd.apple.mpegurl",
                body.encode("utf-8"), {}]
