# 蓝果短剧 FongMi 爬虫 v1.0.0（Kavi，2026-12-25）
import base64
import gzip
import html as html_lib
import json
import re
import urllib.parse
import uuid
import zlib

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass

TIMEOUT_MS = 8000

_AES_SBOX = (
    0x63, 0x7c, 0x77, 0x7b, 0xf2, 0x6b, 0x6f, 0xc5, 0x30, 0x01, 0x67, 0x2b, 0xfe, 0xd7, 0xab, 0x76,
    0xca, 0x82, 0xc9, 0x7d, 0xfa, 0x59, 0x47, 0xf0, 0xad, 0xd4, 0xa2, 0xaf, 0x9c, 0xa4, 0x72, 0xc0,
    0xb7, 0xfd, 0x93, 0x26, 0x36, 0x3f, 0xf7, 0xcc, 0x34, 0xa5, 0xe5, 0xf1, 0x71, 0xd8, 0x31, 0x15,
    0x04, 0xc7, 0x23, 0xc3, 0x18, 0x96, 0x05, 0x9a, 0x07, 0x12, 0x80, 0xe2, 0xeb, 0x27, 0xb2, 0x75,
    0x09, 0x83, 0x2c, 0x1a, 0x1b, 0x6e, 0x5a, 0xa0, 0x52, 0x3b, 0xd6, 0xb3, 0x29, 0xe3, 0x2f, 0x84,
    0x53, 0xd1, 0x00, 0xed, 0x20, 0xfc, 0xb1, 0x5b, 0x6a, 0xcb, 0xbe, 0x39, 0x4a, 0x4c, 0x58, 0xcf,
    0xd0, 0xef, 0xaa, 0xfb, 0x43, 0x4d, 0x33, 0x85, 0x45, 0xf9, 0x02, 0x7f, 0x50, 0x3c, 0x9f, 0xa8,
    0x51, 0xa3, 0x40, 0x8f, 0x92, 0x9d, 0x38, 0xf5, 0xbc, 0xb6, 0xda, 0x21, 0x10, 0xff, 0xf3, 0xd2,
    0xcd, 0x0c, 0x13, 0xec, 0x5f, 0x97, 0x44, 0x17, 0xc4, 0xa7, 0x7e, 0x3d, 0x64, 0x5d, 0x19, 0x73,
    0x60, 0x81, 0x4f, 0xdc, 0x22, 0x2a, 0x90, 0x88, 0x46, 0xee, 0xb8, 0x14, 0xde, 0x5e, 0x0b, 0xdb,
    0xe0, 0x32, 0x3a, 0x0a, 0x49, 0x06, 0x24, 0x5c, 0xc2, 0xd3, 0xac, 0x62, 0x91, 0x95, 0xe4, 0x79,
    0xe7, 0xc8, 0x37, 0x6d, 0x8d, 0xd5, 0x4e, 0xa9, 0x6c, 0x56, 0xf4, 0xea, 0x65, 0x7a, 0xae, 0x08,
    0xba, 0x78, 0x25, 0x2e, 0x1c, 0xa6, 0xb4, 0xc6, 0xe8, 0xdd, 0x74, 0x1f, 0x4b, 0xbd, 0x8b, 0x8a,
    0x70, 0x3e, 0xb5, 0x66, 0x48, 0x03, 0xf6, 0x0e, 0x61, 0x35, 0x57, 0xb9, 0x86, 0xc1, 0x1d, 0x9e,
    0xe1, 0xf8, 0x98, 0x11, 0x69, 0xd9, 0x8e, 0x94, 0x9b, 0x1e, 0x87, 0xe9, 0xce, 0x55, 0x28, 0xdf,
    0x8c, 0xa1, 0x89, 0x0d, 0xbf, 0xe6, 0x42, 0x68, 0x41, 0x99, 0x2d, 0x0f, 0xb0, 0x54, 0xbb, 0x16,
)
_AES_INV_SBOX = [0] * 256
for _i, _v in enumerate(_AES_SBOX):
    _AES_INV_SBOX[_v] = _i
_AES_INV_SBOX = tuple(_AES_INV_SBOX)
_AES_RCON = (0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0x1b, 0x36)


def _aes_xtime(a):
    if a & 0x80:
        return ((a << 1) ^ 0x1b) & 0xff
    return (a << 1) & 0xff


def _aes_gmul(a, b):
    p = 0
    while b:
        if b & 1:
            p ^= a
        a = _aes_xtime(a)
        b >>= 1
    return p


_AES_M09 = tuple(_aes_gmul(i, 0x09) for i in range(256))
_AES_M0B = tuple(_aes_gmul(i, 0x0b) for i in range(256))
_AES_M0D = tuple(_aes_gmul(i, 0x0d) for i in range(256))
_AES_M0E = tuple(_aes_gmul(i, 0x0e) for i in range(256))


def _aes_expand_key(key):
    ek = list(key)
    for i in range(10):
        t = ek[-4:]
        t = t[1:] + t[:1]
        t = [_AES_SBOX[b] for b in t]
        t[0] ^= _AES_RCON[i]
        for _j in range(4):
            t = [t[k] ^ ek[-16 + k] for k in range(4)]
            ek += t
    return [ek[i:i + 16] for i in range(0, 176, 16)]


def _aes_decrypt_block(blk, rk):
    s = [a ^ b for a, b in zip(blk, rk[10])]
    for r in range(9, 0, -1):
        s = [
            s[0], s[13], s[10], s[7],
            s[4], s[1], s[14], s[11],
            s[8], s[5], s[2], s[15],
            s[12], s[9], s[6], s[3],
        ]
        s = [_AES_INV_SBOX[b] for b in s]
        s = [a ^ b for a, b in zip(s, rk[r])]
        o = [0] * 16
        for c in range(4):
            a0 = s[c * 4]
            a1 = s[c * 4 + 1]
            a2 = s[c * 4 + 2]
            a3 = s[c * 4 + 3]
            o[c * 4] = _AES_M0E[a0] ^ _AES_M0B[a1] ^ _AES_M0D[a2] ^ _AES_M09[a3]
            o[c * 4 + 1] = _AES_M09[a0] ^ _AES_M0E[a1] ^ _AES_M0B[a2] ^ _AES_M0D[a3]
            o[c * 4 + 2] = _AES_M0D[a0] ^ _AES_M09[a1] ^ _AES_M0E[a2] ^ _AES_M0B[a3]
            o[c * 4 + 3] = _AES_M0B[a0] ^ _AES_M0D[a1] ^ _AES_M09[a2] ^ _AES_M0E[a3]
        s = o
    s = [
        s[0], s[13], s[10], s[7],
        s[4], s[1], s[14], s[11],
        s[8], s[5], s[2], s[15],
        s[12], s[9], s[6], s[3],
    ]
    s = [_AES_INV_SBOX[b] for b in s]
    return bytes(a ^ b for a, b in zip(s, rk[0]))


class FastAesCbc(object):
    def __init__(self, key, iv):
        self.rk = _aes_expand_key(key)
        self.iv = bytes(iv)

    def decrypt(self, data):
        out = bytearray()
        prev = self.iv
        for i in range(0, len(data) - 15, 16):
            blk = _aes_decrypt_block(data[i:i + 16], self.rk)
            out += bytes(a ^ b for a, b in zip(blk, prev))
            prev = data[i:i + 16]
        return bytes(out)


def format_remarks(meta=""):
    clean = str(meta or "").strip()
    clean = re.sub(r"[\r\n\t]+", " ", clean).strip()
    if clean:
        return "蝴蝶影视 | %s" % clean
    return "蝴蝶影视"


class Spider(BaseSpider):
    def __init__(self):
        super(Spider, self).__init__()
        self.siteUrl = "https://languodrama.com"
        self.apiBase = "https://api1.languotv.com"
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self._ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
        self._visitor = uuid.uuid4().hex
        self._crypto = None
        self._aes = None
        self.options = {}

    def init(self, extend=""):
        if isinstance(extend, dict):
            self.options = extend
        elif extend:
            try:
                parsed = json.loads(extend)
            except Exception:
                parsed = {}
            if isinstance(parsed, dict):
                self.options = parsed
        host = str(self.options.get("host") or "").strip()
        if host.startswith("http"):
            self.siteUrl = host.rstrip("/")
        api = str(self.options.get("apiBase") or "").strip()
        if api.startswith("http"):
            self.apiBase = api.rstrip("/")
        return None

    def isVideoFormat(self, url):
        low = str(url or "").lower()
        if ".m3u8" in low:
            return True
        if ".mp4" in low:
            return True
        return False

    def manualVideoCheck(self):
        return False

    def destroy(self):
        self.options = {}

    def _headers(self, referer=""):
        headers = {
            "User-Agent": self._ua,
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Referer": referer or (self.siteUrl + "/"),
        }
        return headers

    def _fetch(self, url, referer="", binary=False):
        headers = self._headers(referer)
        options = {
            "headers": headers,
            "timeout": TIMEOUT_MS,
            "buffer": 3,
        }
        last_err = ""
        for attempt in range(2):
            try:
                resp = self.net.req(url, options)
            except Exception as exc:
                last_err = str(exc)
                if attempt == 0:
                    continue
                raise RuntimeError(last_err)
            if resp.get("error"):
                last_err = str(resp.get("error"))
                if attempt == 0:
                    continue
                raise RuntimeError(last_err)
            code = resp.get("code", 0)
            raw = resp.get("content", b"")
            if isinstance(raw, str):
                raw = raw.encode("utf-8")
            if code in (403, 429, 451) and attempt == 0:
                continue
            resp_headers = resp.get("headers") or {}
            enc = ""
            if isinstance(resp_headers, dict):
                enc = resp_headers.get("Content-Encoding", "") or ""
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
            if binary:
                return code, raw
            try:
                text = raw.decode("utf-8")
            except Exception:
                text = raw.decode("latin1", errors="ignore")
            return code, text
        raise RuntimeError(last_err or "request failed")

    def _api_json(self, path, referer=""):
        url = self.apiBase + path
        headers = self._headers(referer)
        headers["Accept"] = "application/json"
        headers["X-LL-Visitor"] = self._visitor
        options = {
            "headers": headers,
            "timeout": TIMEOUT_MS,
        }
        data = self.net.json(url, options)
        return data

    def _classes(self):
        classes = [
            {
                "type_id": "original",
                "type_name": "蓝果原创",
            },
            {
                "type_id": "duanju",
                "type_name": "男同短剧",
            },
        ]
        duanju_tags = [
            ("ai-drama", "AI短剧"),
            ("urban", "都市"),
            ("xiaoyuan", "校园"),
            ("qihuan", "奇幻"),
            ("zhichang", "职场"),
            ("sm", "sm"),
            ("gufeng", "古风"),
            ("xianxia", "仙侠"),
            ("rural", "乡村"),
            ("youth", "青春"),
            ("mystery", "悬疑"),
            ("dananzhu", "大男主"),
        ]
        for slug, name in duanju_tags:
            classes.append({
                "type_id": "duanju/tags/" + slug,
                "type_name": "短剧·" + name,
            })
        classes.append({
            "type_id": "gv",
            "type_name": "男同GV",
        })
        gv_tags = [
            ("xiaoxianrou", "鲜肉直男"),
            ("jirounan", "肌肉男"),
            ("shuaigeziwei", "帅哥自慰"),
            ("zhengzhuangxizhuang", "正装西装"),
            ("xiongnanbear", "熊男Bear"),
            ("oumeinanshen", "欧美男神"),
            ("tsweiniang", "TS伪娘"),
            ("zhunutiaojiao", "主奴调教"),
            ("shunan", "熟男"),
        ]
        for slug, name in gv_tags:
            classes.append({
                "type_id": "gv/tags/" + slug,
                "type_name": "GV·" + name,
            })
        classes.append({
            "type_id": "ranking",
            "type_name": "排行榜",
        })
        return classes

    def _sort_filter(self):
        return {
            "key": "sort",
            "name": "排序",
            "init": "",
            "value": [
                {
                    "n": "最新更新",
                    "v": "",
                },
                {
                    "n": "当前热播",
                    "v": "hot",
                },
                {
                    "n": "随机推荐",
                    "v": "random",
                },
            ],
        }

    def homeContent(self, filter):
        result = {
            "class": self._classes(),
        }
        if filter:
            filters = {}
            for item in self._classes():
                tid = item["type_id"]
                if tid == "ranking":
                    filters[tid] = [
                        {
                            "key": "period",
                            "name": "周期",
                            "init": "",
                            "value": [
                                {
                                    "n": "日榜",
                                    "v": "",
                                },
                                {
                                    "n": "周榜",
                                    "v": "week",
                                },
                                {
                                    "n": "月榜",
                                    "v": "month",
                                },
                            ],
                        },
                        {
                            "key": "board",
                            "name": "榜单",
                            "init": "comp",
                            "value": [
                                {
                                    "n": "综合榜",
                                    "v": "comp",
                                },
                                {
                                    "n": "飙升榜",
                                    "v": "rise",
                                },
                                {
                                    "n": "双榜合并",
                                    "v": "all",
                                },
                            ],
                        },
                    ]
                else:
                    filters[tid] = [self._sort_filter()]
            result["filters"] = filters
        return result

    def _pick_pic(self, src):
        src = str(src or "").strip()
        if not src:
            return ""
        if "#fb=" in src:
            main, fb = src.split("#fb=", 1)
            try:
                fb_url = urllib.parse.unquote(fb)
            except Exception:
                fb_url = ""
            if fb_url.startswith("http"):
                return fb_url
            return main
        return src

    def _proxy_pic(self, src):
        pic = self._pick_pic(src)
        if not pic:
            return ""
        if not pic.startswith("http"):
            pic = urllib.parse.urljoin(self.siteUrl + "/", pic)
        return self.proxyUrl({
            "type": "img",
            "url": pic,
        })

    def _clean_text(self, value):
        text = re.sub(r"<[^>]+>", " ", str(value or ""))
        text = html_lib.unescape(text)
        text = re.sub(r"\s+", " ", text).strip()
        return text

    def _parse_cards(self, text):
        items = []
        chunks = re.split(r'<article[^>]+class="ll-card', text)
        for chunk in chunks[1:]:
            end = chunk.find("</article>")
            if end >= 0:
                chunk = chunk[:end]
            wide = chunk.startswith(" ll-card--wide")
            link = re.search(r'href="/video/(\d+)/"', chunk)
            if not link:
                continue
            vid = link.group(1)
            title = ""
            title_match = re.search(r"<h3[^>]*>(.*?)</h3>", chunk, re.S)
            if title_match:
                title = self._clean_text(title_match.group(1))
            if not title:
                alt = re.search(r'alt="([^"]*)"', chunk)
                if alt:
                    title = html_lib.unescape(alt.group(1)).strip()
            pic = ""
            pic_match = re.search(r'data-src="([^"]+)"', chunk)
            if pic_match:
                pic = html_lib.unescape(pic_match.group(1))
            ep = ""
            ep_match = re.search(r'll-card__ep">([^<]+)<', chunk)
            if ep_match:
                ep = self._clean_text(ep_match.group(1))
            score = ""
            score_match = re.search(r'll-card__score">([^<]+)<', chunk)
            if score_match:
                score = self._clean_text(score_match.group(1))
            tags = []
            tags_match = re.search(r'll-card__tags">(.*?)</div>', chunk, re.S)
            if tags_match:
                for tag in re.findall(r"<span[^>]*>([^<]+)</span>", tags_match.group(1)):
                    tag = self._clean_text(tag)
                    if tag:
                        tags.append(tag)
            meta = ep
            if not meta and score:
                meta = score
            if not meta and tags:
                meta = " ".join(tags)
            ratio = 1.78 if wide else 0.75
            items.append({
                "vod_id": vid,
                "vod_name": title,
                "vod_pic": self._proxy_pic(pic),
                "vod_remarks": format_remarks(meta),
                "style": {
                    "type": "rect",
                    "ratio": ratio,
                },
            })
        return items

    def _pagecount(self, text, base_path, page):
        best = page
        pattern = re.escape(base_path) + r"(\d+)/"
        for match in re.finditer(r'href="(' + pattern + r')"', text):
            num = int(match.group(2))
            if num > best:
                best = num
        return best

    def _list_page(self, path, page):
        url = self.siteUrl + path
        code, text = self._fetch(url)
        if code == 404:
            return [], 1
        if not 200 <= code < 300:
            raise RuntimeError("HTTP %s %s" % (code, path))
        items = self._parse_cards(text)
        base_path = path
        suffix = "/" + str(page) + "/"
        if page > 1 and path.endswith(suffix):
            base_path = path[:len(path) - len(suffix) + 1]
        pagecount = self._pagecount(text, base_path, page)
        if items and pagecount < page:
            pagecount = page
        return items, pagecount

    def homeVideoContent(self):
        items, _pagecount = self._list_page("/duanju/hot/", 1)
        return {
            "list": items,
        }

    def _ranking(self, extend):
        period = str((extend or {}).get("period") or "").strip()
        board = str((extend or {}).get("board") or "comp").strip()
        if period not in ("", "week", "month"):
            period = ""
        path = "/ranking/"
        if period:
            path = "/ranking/" + period + "/"
        code, text = self._fetch(self.siteUrl + path)
        if not 200 <= code < 300:
            raise RuntimeError("HTTP %s %s" % (code, path))
        boards = re.split(r'<section[^>]+class="llb-board', text)
        parsed = []
        for chunk in boards[1:]:
            name_match = re.search(r"<h2[^>]*>(.*?)</h2>", chunk, re.S)
            board_name = ""
            if name_match:
                board_name = self._clean_text(name_match.group(1))
            rows = []
            item_chunks = re.split(r'<li[^>]+class="llb-rank-item', chunk)
            rank = 0
            for row in item_chunks[1:]:
                link = re.search(r'href="/video/(\d+)/"', row)
                if not link:
                    continue
                rank += 1
                title = ""
                title_match = re.search(r"<h3[^>]*>.*?<a[^>]*>(.*?)</a>", row, re.S)
                if title_match:
                    title = self._clean_text(title_match.group(1))
                pic = ""
                pic_match = re.search(r'data-src="([^"]+)"', row)
                if pic_match:
                    pic = html_lib.unescape(pic_match.group(1))
                ep = ""
                ep_match = re.search(r"<small>([^<]+)</small>", row)
                if ep_match:
                    ep = self._clean_text(ep_match.group(1))
                meta = "%s第%d名" % (board_name, rank)
                if ep:
                    meta = meta + " " + ep
                rows.append({
                    "vod_id": link.group(1),
                    "vod_name": title,
                    "vod_pic": self._proxy_pic(pic),
                    "vod_remarks": format_remarks(meta),
                    "style": {
                        "type": "rect",
                        "ratio": 0.75,
                    },
                })
            parsed.append(rows)
        if board == "rise" and len(parsed) > 1:
            items = parsed[1]
        elif board == "all":
            items = []
            seen = set()
            for rows in parsed:
                for row in rows:
                    if row["vod_id"] in seen:
                        continue
                    seen.add(row["vod_id"])
                    items.append(row)
        else:
            items = parsed[0] if parsed else []
        return {
            "list": items,
            "page": 1,
            "pagecount": 1,
            "limit": len(items),
            "total": len(items),
        }

    def categoryContent(self, tid, pg, filter, extend):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        tid = str(tid or "").strip("/")
        extend = extend if isinstance(extend, dict) else {}
        if tid == "ranking":
            return self._ranking(extend)
        sort = str(extend.get("sort") or "").strip()
        if sort not in ("", "hot", "random"):
            sort = ""
        path = "/" + tid + "/"
        if sort:
            path = path + sort + "/"
        if page > 1:
            path = path + str(page) + "/"
        items, pagecount = self._list_page(path, page)
        if not items:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": 20,
                "total": 0,
            }
        return {
            "list": items,
            "page": page,
            "pagecount": pagecount,
            "limit": len(items),
            "total": len(items),
        }

    def searchContent(self, key, quick, pg="1"):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        keyword = str(key or "").strip()
        if not keyword:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": 20,
                "total": 0,
            }
        quoted = urllib.parse.quote(keyword, safe="")
        merged = []
        seen = set()
        pagecount = 1
        errors = []
        got = False
        for kind in ("video", "gv"):
            path = "/search/" + kind + "/" + quoted + "/"
            if page > 1:
                path = path + str(page) + "/"
            try:
                items, count = self._list_page(path, page)
            except Exception as exc:
                errors.append(str(exc))
                continue
            got = True
            if count > pagecount:
                pagecount = count
            for item in items:
                if item["vod_id"] in seen:
                    continue
                seen.add(item["vod_id"])
                merged.append(item)
        if not got and errors:
            raise RuntimeError(errors[-1])
        if not merged:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": 20,
                "total": 0,
            }
        return {
            "list": merged,
            "page": page,
            "pagecount": pagecount,
            "limit": len(merged),
            "total": len(merged),
        }

    def _related(self, vid):
        path = "/api/videos/" + str(vid) + "/related"
        referer = self.siteUrl + "/video/" + str(vid) + "/"
        data = self._api_json(path, referer)
        items = []
        if isinstance(data, dict):
            payload = data.get("data") or {}
            if isinstance(payload, dict):
                items = payload.get("items") or []
        rows = []
        for item in items:
            if not isinstance(item, dict):
                continue
            rid = str(item.get("id") or "").strip()
            title = str(item.get("title") or "").strip()
            if not rid or not title:
                continue
            title = title.replace("$", "").replace("#", "")
            rows.append((rid, title))
        return rows

    def _detail_one(self, video_id):
        vid = str(video_id or "").strip()
        if not re.match(r"^\d+$", vid):
            raise RuntimeError("未找到该影片: " + vid)
        path = "/video/" + vid + "/"
        code, text = self._fetch(self.siteUrl + path)
        if code == 404:
            raise RuntimeError("未找到该影片: " + vid)
        if not 200 <= code < 300:
            raise RuntimeError("HTTP %s %s" % (code, path))
        init = {}
        init_match = re.search(
            r'<script[^>]+id="videoInitialData"[^>]*>(.*?)</script>',
            text,
            re.S,
        )
        if init_match:
            try:
                parsed = json.loads(init_match.group(1).strip())
            except Exception:
                parsed = {}
            if isinstance(parsed, dict):
                init = parsed
        title = str(init.get("title") or "").strip()
        if not title:
            title_match = re.search(r"<h1[^>]*>(.*?)</h1>", text, re.S)
            if title_match:
                title = self._clean_text(title_match.group(1))
        if not title:
            raise RuntimeError("详情解析失败: " + vid)
        description = str(init.get("description") or "").strip()
        cover = str(init.get("coverSrc") or init.get("posterSrc") or "").strip()
        pic = self._proxy_pic(cover)
        tags = init.get("tags") or []
        tag_names = []
        if isinstance(tags, list):
            for tag in tags:
                tag = str(tag or "").strip()
                if tag:
                    tag_names.append(tag)
        breadcrumb = init.get("breadcrumb") or []
        type_name = ""
        if isinstance(breadcrumb, list) and breadcrumb:
            first = breadcrumb[0]
            if isinstance(first, dict):
                type_name = str(first.get("name") or "").strip()
        time_text = str(init.get("time") or "").strip()
        year = ""
        year_match = re.match(r"(\d{4})", time_text)
        if year_match:
            year = year_match.group(1)
        ep_nums = []
        for num in re.findall(r'data-lw-ep="(\d+)"', text):
            value = int(num)
            if value not in ep_nums:
                ep_nums.append(value)
        ep_nums.sort()
        if not ep_nums:
            ep_nums = [1]
        is_gv = str(init.get("videoType") or "") == "2"
        episodes = []
        for num in ep_nums:
            if is_gv and len(ep_nums) == 1:
                name = "正片"
            else:
                name = "第%d集" % num
            episodes.append("%s$%s:%d" % (name, vid, num))
        play_from = ["蝴蝶专线"]
        play_url = ["#".join(episodes)]
        related = []
        try:
            related = self._related(vid)
        except Exception:
            related = []
        if related:
            rel_eps = []
            for rid, rel_title in related:
                rel_eps.append("%s$rel:%s" % (rel_title, rid))
            play_from.append("相关推荐")
            play_url.append("#".join(rel_eps))
        if is_gv:
            remarks_meta = " ".join(tag_names)
        elif len(ep_nums) > 1:
            remarks_meta = "更新至 %d 集" % max(ep_nums)
        else:
            remarks_meta = " ".join(tag_names)
        brand_lines = [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: " + self.siteUrl,
            "━" * 28,
        ]
        if description:
            body = description
        else:
            lines = [
                "标题：" + title,
                "分类：" + (type_name or " ".join(tag_names)),
                "片源：" + self.siteUrl,
                "编号：" + vid,
            ]
            if related:
                names = []
                for _rid, rel_title in related[:6]:
                    names.append(rel_title)
                lines.append("相关推荐：" + "、".join(names))
            body = "\n".join(lines)
        content = "\n".join(brand_lines) + "\n" + body
        vod = {
            "vod_id": vid,
            "vod_name": title,
            "vod_pic": pic,
            "vod_bg": pic,
            "vod_background": pic,
            "vod_banner": pic,
            "type_name": type_name,
            "vod_year": year,
            "vod_area": "",
            "vod_remarks": format_remarks(remarks_meta),
            "vod_actor": self.brandActor,
            "vod_director": self.brandDirector,
            "vod_content": content,
            "vod_play_from": "$$$".join(play_from),
            "vod_play_url": "$$$".join(play_url),
        }
        return vod

    def detailContent(self, ids):
        if not ids:
            return {
                "list": [],
            }
        try:
            items = []
            for video_id in ids:
                items.append(self._detail_one(video_id))
        except Exception as exc:
            return {
                "list": [],
                "msg": str(exc),
            }
        return {
            "list": items,
        }

    def playerContent(self, flag, id, vipFlags):
        raw = str(id or "").strip()
        vid = ""
        ep = 1
        if raw.startswith("rel:"):
            vid = raw[4:].strip()
            ep = 1
        elif ":" in raw:
            left, right = raw.rsplit(":", 1)
            vid = left.strip()
            try:
                ep = int(right)
            except Exception:
                ep = 1
        elif re.match(r"^\d+$", raw):
            vid = raw
            ep = 1
        if not re.match(r"^\d+$", vid or ""):
            return {
                "parse": 0,
                "url": "",
                "msg": "未找到播放地址",
            }
        path = "/api/videos/" + vid + "/play?ep=" + str(ep)
        referer = self.siteUrl + "/video/" + vid + "/"
        try:
            data = self._api_json(path, referer)
        except Exception as exc:
            return {
                "parse": 0,
                "url": "",
                "msg": "播放接口请求失败: " + str(exc),
            }
        payload = {}
        if isinstance(data, dict):
            inner = data.get("data")
            if isinstance(inner, dict):
                payload = inner
        url = str(payload.get("video_url") or "").strip()
        if not url:
            msg = ""
            if isinstance(data, dict):
                msg = str(data.get("msg") or "").strip()
            return {
                "parse": 0,
                "url": "",
                "msg": msg or "未找到播放地址",
            }
        headers = {
            "User-Agent": self._ua,
            "Referer": referer,
            "Origin": self.siteUrl,
        }
        result = {
            "parse": 0,
            "url": url,
            "header": headers,
        }
        if ".m3u8" not in url.lower() and ".mp4" not in url.lower():
            joiner = "&" if "?" in url else "?"
            result["url"] = url + joiner + "format=.m3u8"
        return result

    def _is_image(self, raw):
        if raw.startswith(b"\xff\xd8\xff"):
            return "image/jpeg"
        if raw.startswith(b"\x89PNG"):
            return "image/png"
        if raw.startswith(b"GIF8"):
            return "image/gif"
        if len(raw) > 12 and raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
            return "image/webp"
        return ""

    def _trim_image(self, raw, mime):
        if mime == "image/jpeg":
            end = raw.rfind(b"\xff\xd9")
            if end > 0:
                return raw[:end + 2]
        if mime == "image/webp" and len(raw) > 8:
            size = int.from_bytes(raw[4:8], "little") + 8
            if 0 < size <= len(raw):
                return raw[:size]
        if mime == "image/png":
            end = raw.rfind(b"IEND")
            if end > 0:
                return raw[:end + 8]
        return raw

    def _decrypt_image(self, raw):
        key = b"f5d965df75336270"
        iv = b"97b60394abc2fbe1"
        if self._crypto is None:
            try:
                from java import jclass
                self._crypto = jclass("com.github.catvod.utils.Crypto")
            except Exception:
                self._crypto = False
        if self._crypto:
            try:
                encoded = base64.b64encode(raw).decode("ascii")
                res = self._crypto.aes(
                    "AES/CBC",
                    False,
                    encoded,
                    True,
                    key.decode("ascii"),
                    iv.decode("ascii"),
                    True,
                )
                if isinstance(res, str) and not res.startswith("String:"):
                    plain = base64.b64decode(res)
                    if self._is_image(plain):
                        return plain
            except Exception:
                pass
        if self._aes is None:
            self._aes = FastAesCbc(key, iv)
        return self._aes.decrypt(raw)

    def proxy(self, params):
        params = params if isinstance(params, dict) else {}
        url = str(params.get("url") or "").strip()
        if not url:
            return [404, "text/plain", b"missing url"]
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme != "https":
            return [403, "text/plain", b"bad scheme"]
        if parsed.username or parsed.password:
            return [403, "text/plain", b"bad url"]
        if not parsed.hostname or parsed.hostname in ("localhost", "127.0.0.1"):
            return [403, "text/plain", b"bad host"]
        path_low = parsed.path.lower()
        allowed = False
        for suffix in (".webp", ".jpeg", ".jpg", ".png"):
            if path_low.endswith(suffix):
                allowed = True
        if not allowed:
            return [403, "text/plain", b"bad image path"]
        try:
            code, raw = self._fetch(url, binary=True)
        except Exception as exc:
            return [502, "text/plain", str(exc).encode("utf-8")]
        if not 200 <= code < 300:
            return [502, "text/plain", ("HTTP %s" % code).encode("utf-8")]
        if len(raw) > 20 * 1024 * 1024:
            return [502, "text/plain", b"image too large"]
        mime = self._is_image(raw)
        if not mime:
            plain = self._decrypt_image(raw)
            mime = self._is_image(plain)
            if not mime:
                return [502, "text/plain", b"image decrypt failed"]
            raw = plain
        raw = self._trim_image(raw, mime)
        return [200, mime, raw]

    def liveContent(self, url=""):
        return ""

    def action(self, action):
        return {
            "msg": "ok",
        }
