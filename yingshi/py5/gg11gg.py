from __future__ import annotations
import gzip
import html as _html
import json
import os
import re
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import parse_qs, urlencode, urljoin, urlparse
import requests

try:
    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
except Exception:
    pass
try:
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
except ImportError:
    Cipher = algorithms = modes = None
try:
    from Crypto.Cipher import AES as CryptoAES
except ImportError:
    CryptoAES = None
try:
    from base.spider import Spider as _BaseSpider
except Exception:
    try:
        sys.path.append("..")
        from base.spider import Spider as _BaseSpider
    except Exception:
        class _BaseSpider:
            pass

if Cipher is not None:
    AES_BACKEND = "cryptography"
elif CryptoAES is not None:
    AES_BACKEND = "pycryptodome"
else:
    AES_BACKEND = "none"

SITE = "https://www.gg11gg.com"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
MEDIA_UA = UA
CATEGORY_TREE = [{'type_id': '1', 'type_name': '传媒', 'subcategories': {'key': 'sub', 'name': '子分类', 'value': [['91传媒', '6'], ['精东传媒', '7'], ['麻豆传媒', '8'], ['麻豆映画', '9'], ['麻豆猫爪', '10'], ['蜜桃传媒', '11'], ['天美传媒', '12'], ['星空传媒', '13']]}, 'groups': []}, {'type_id': '2', 'type_name': '视频', 'subcategories': {'key': 'sub', 'name': '子分类', 'value': [['偷拍自拍', '14'], ['日韩视频', '15'], ['欧美性爱', '16'], ['智能换脸', '17'], ['经典三级', '18'], ['网红主播', '19'], ['台湾辣妹', '20'], ['onlyfans', '21']]}, 'groups': []}, {'type_id': '3', 'type_name': '电影', 'subcategories': {'key': 'sub', 'name': '子分类', 'value': [['中文字幕', '22'], ['经典素人', '23'], ['高清无码', '24'], ['美颜巨乳', '25'], ['丝袜制服', '26'], ['SM系列', '27'], ['欧美系列', '28'], ['H動畫', '29']]}, 'groups': []}]
LEGACY_TID = {}
QUALITY_ORDER = ("1080", "720", "540", "480", "360")
_CACHE_DIR = None
_CACHE_MAX_FILES = 8
_CACHE_MAX_BYTES = 400 * 1024 * 1024
_CACHE_MAX_AGE = 6 * 3600
_STREAM_PORT = 0


class _PureAES128:
    _S = (
        99,124,119,123,242,107,111,197,48,1,103,43,254,215,171,118,202,130,201,125,250,89,71,240,
        173,212,162,175,156,164,114,192,183,253,147,38,54,63,247,204,52,165,229,241,113,216,49,21,
        4,199,35,195,24,150,5,154,7,18,128,226,235,39,178,117,9,131,44,26,27,110,90,160,82,59,214,
        179,41,227,47,132,83,209,0,237,32,252,177,91,106,203,190,57,74,76,88,207,208,239,170,251,67,
        77,51,133,69,249,2,127,80,60,159,168,81,163,64,143,146,157,56,245,188,182,218,33,16,255,243,
        210,205,12,19,236,95,151,68,23,196,167,126,61,100,93,25,115,96,129,79,220,34,42,144,136,70,
        238,184,20,222,94,11,219,224,50,58,10,73,6,36,92,194,211,172,98,145,149,228,121,231,200,55,
        109,141,213,78,169,108,86,244,234,101,122,174,8,186,120,37,46,28,166,180,198,232,221,116,31,
        75,189,139,138,112,62,181,102,72,3,246,14,97,53,87,185,134,193,29,158,225,248,152,17,105,
        217,142,148,155,30,135,233,206,85,40,223,140,161,137,13,191,230,66,104,65,153,45,15,176,84,
        187,22
    )
    _RCON = (0x00,0x01,0x02,0x04,0x08,0x10,0x20,0x40,0x80,0x1B,0x36)

    def __init__(self, key):
        if len(key) != 16:
            raise ValueError("AES-128 only")
        self._rk = self._expand(key)

    def _expand(self, key):
        s = self._S
        w = list(key)
        for i in range(4, 44):
            t0, t1, t2, t3 = w[-4], w[-3], w[-2], w[-1]
            if i % 4 == 0:
                t0, t1, t2, t3 = s[t1], s[t2], s[t3], s[t0]
                t0 ^= self._RCON[i // 4]
            base = (i - 4) * 4
            w.extend((w[base] ^ t0, w[base + 1] ^ t1, w[base + 2] ^ t2, w[base + 3] ^ t3))
        return w

    @staticmethod
    def _xtime(a):
        return ((a << 1) ^ 0x1B) & 0xFF if (a & 0x80) else ((a << 1) & 0xFF)

    def encrypt_block(self, block):
        s = list(block)
        rk = self._rk
        for i in range(16):
            s[i] ^= rk[i]
        for rnd in range(1, 10):
            s = [self._S[b] for b in s]
            s = [s[0], s[5], s[10], s[15], s[4], s[9], s[14], s[3],
                 s[8], s[13], s[2], s[7], s[12], s[1], s[6], s[11]]
            for c in range(4):
                i = c * 4
                a, b, c0, d = s[i], s[i + 1], s[i + 2], s[i + 3]
                t = a ^ b ^ c0 ^ d
                u = a
                a ^= t ^ self._xtime(a ^ b)
                b ^= t ^ self._xtime(b ^ c0)
                c0 ^= t ^ self._xtime(c0 ^ d)
                d ^= t ^ self._xtime(d ^ u)
                s[i], s[i + 1], s[i + 2], s[i + 3] = a, b, c0, d
            off = rnd * 16
            for i in range(16):
                s[i] ^= rk[off + i]
        s = [self._S[b] for b in s]
        s = [s[0], s[5], s[10], s[15], s[4], s[9], s[14], s[3],
             s[8], s[13], s[2], s[7], s[12], s[1], s[6], s[11]]
        for i in range(16):
            s[i] ^= rk[160 + i]
        return bytes(s)

    def decrypt_block(self, block):
        def mul(a, b):
            p = 0
            for _ in range(8):
                if b & 1:
                    p ^= a
                hi = a & 0x80
                a = (a << 1) & 0xFF
                if hi:
                    a ^= 0x1B
                b >>= 1
            return p

        s = list(block)
        rk = self._rk
        for i in range(16):
            s[i] ^= rk[160 + i]
        for rnd in range(9, 0, -1):
            s = [s[0], s[13], s[10], s[7], s[4], s[1], s[14], s[11],
                 s[8], s[5], s[2], s[15], s[12], s[9], s[6], s[3]]
            s = [self._SI[b] for b in s]
            off = rnd * 16
            for i in range(16):
                s[i] ^= rk[off + i]
            for c in range(4):
                i = c * 4
                a, b, c0, d = s[i], s[i + 1], s[i + 2], s[i + 3]
                s[i] = mul(a, 0x0E) ^ mul(b, 0x0B) ^ mul(c0, 0x0D) ^ mul(d, 0x09)
                s[i + 1] = mul(a, 0x09) ^ mul(b, 0x0E) ^ mul(c0, 0x0B) ^ mul(d, 0x0D)
                s[i + 2] = mul(a, 0x0D) ^ mul(b, 0x09) ^ mul(c0, 0x0E) ^ mul(d, 0x0B)
                s[i + 3] = mul(a, 0x0B) ^ mul(b, 0x0D) ^ mul(c0, 0x09) ^ mul(d, 0x0E)
        s = [s[0], s[13], s[10], s[7], s[4], s[1], s[14], s[11],
             s[8], s[5], s[2], s[15], s[12], s[9], s[6], s[3]]
        s = [self._SI[b] for b in s]
        for i in range(16):
            s[i] ^= rk[i]
        return bytes(s)


_PureAES128._SI = tuple({v: i for i, v in enumerate(_PureAES128._S)}[i] for i in range(256))


def _aes_is_fast():
    return AES_BACKEND in ("cryptography", "pycryptodome")


def _pure_ctr_decrypt(key, counter, data):
    if not data:
        return b""
    counter = counter[:16].ljust(16, b"\0") if len(counter) >= 16 else counter.ljust(16, b"\0")
    aes = _PureAES128(key)
    ctr = int.from_bytes(counter, "big")
    out = bytearray()
    for offset in range(0, len(data), 16):
        ks = aes.encrypt_block(ctr.to_bytes(16, "big"))
        ctr = (ctr + 1) & ((1 << 128) - 1)
        chunk = data[offset:offset + 16]
        out.extend(c ^ k for c, k in zip(chunk, ks))
    return bytes(out)


def _pure_cbc_decrypt(key, iv, data):
    if not data:
        return b""
    if len(data) % 16:
        data = data[:len(data) - (len(data) % 16)]
    aes = _PureAES128(key)
    prev = (iv[:16] if len(iv) >= 16 else iv).ljust(16, b"\0")
    out = bytearray()
    for i in range(0, len(data), 16):
        block = data[i:i + 16]
        dec = aes.decrypt_block(block)
        out.extend(d ^ p for d, p in zip(dec, prev))
        prev = block
    return bytes(out)


def _aes_ctr_decrypt(key, counter, data):
    if AES_BACKEND == "cryptography":
        decryptor = Cipher(algorithms.AES(key), modes.CTR(counter)).decryptor()
        return decryptor.update(data) + decryptor.finalize()
    if AES_BACKEND == "pycryptodome":
        return CryptoAES.new(key, CryptoAES.MODE_CTR, nonce=b"", initial_value=counter).decrypt(data)
    return _pure_ctr_decrypt(key, counter, data)


def _aes_cbc_decrypt(key, iv, data):
    if AES_BACKEND == "cryptography":
        decryptor = Cipher(algorithms.AES(key), modes.CBC(iv)).decryptor()
        return decryptor.update(data) + decryptor.finalize()
    if AES_BACKEND == "pycryptodome":
        return CryptoAES.new(key, CryptoAES.MODE_CBC, iv).decrypt(data)
    return _pure_cbc_decrypt(key, iv, data)


def _cache_dir():
    global _CACHE_DIR
    if _CACHE_DIR and os.path.isdir(_CACHE_DIR):
        return _CACHE_DIR
    roots = (
        "/data/user/0/com.fongmi.android.oktv/cache",
        "/data/data/com.fongmi.android.oktv/cache",
        "/data/user/0/com.fongmi.android.tv/cache",
        "/data/data/com.fongmi.android.tv/cache",
        "/sdcard/Android/data/com.fongmi.android.oktv/cache",
        "/sdcard/Android/data/com.fongmi.android.tv/cache",
        "/sdcard/Download",
    )
    candidates = [os.path.join(root, "spider_cache") for root in roots]
    try:
        candidates.append(os.path.join(tempfile.gettempdir(), "spider_cache"))
    except Exception:
        pass
    try:
        candidates.append(os.path.join(os.getcwd(), "spider_cache"))
    except Exception:
        pass
    for path in candidates:
        try:
            os.makedirs(path, exist_ok=True)
            test = os.path.join(path, ".w")
            with open(test, "wb") as fh:
                fh.write(b"1")
            os.remove(test)
            _CACHE_DIR = path
            return path
        except Exception:
            continue
    _CACHE_DIR = tempfile.mkdtemp(prefix="spider_cache_")
    return _CACHE_DIR


def _resp_bytes(obj):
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
    for name in ("content", "bytes", "body", "text"):
        try:
            got = _resp_bytes(getattr(obj, name, None))
        except Exception:
            got = b""
        if got:
            return got
    return b""


def _resp_status(obj, default=200):
    if isinstance(obj, dict):
        for k in ("code", "status", "statusCode", "status_code"):
            try:
                n = int(obj.get(k) or 0)
            except Exception:
                n = 0
            if n > 0:
                return n
        return default
    for name in ("status_code", "code", "status", "statusCode", "status_code"):
        try:
            n = int(getattr(obj, name))
        except Exception:
            continue
        if n > 0:
            return n
    return default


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
        if str(k).lower() != "set-cookie":
            hs[str(k)] = v
    if cookies:
        hs["Set-Cookie"] = list(cookies)
    return hs


def _decode_bytes(raw, headers=None):
    raw = _resp_bytes(raw)
    enc = ""
    if isinstance(headers, dict):
        enc = str(headers.get("Content-Encoding") or headers.get("content-encoding") or "").lower()
    if raw.startswith(b"\x1f\x8b") or "gzip" in enc:
        try:
            raw = gzip.decompress(raw)
        except Exception:
            pass
    elif "deflate" in enc:
        try:
            raw = zlib.decompress(raw)
        except Exception:
            try:
                raw = zlib.decompress(raw, -zlib.MAX_WBITS)
            except Exception:
                pass
    if not raw:
        return ""
    charset = ""
    if isinstance(headers, dict):
        ctype = str(headers.get("Content-Type") or headers.get("content-type") or "")
        m = re.search(r"charset=([\w-]+)", ctype, re.I)
        charset = m.group(1) if m else ""
    if not charset:
        m = re.search(rb"charset=[\"']?([\w-]+)", raw[:4096], re.I)
        charset = m.group(1).decode("ascii", "ignore") if m else ""
    for enc in (charset, "utf-8", "gb18030"):
        if not enc:
            continue
        try:
            return raw.decode(enc)
        except Exception:
            continue
    return raw.decode("utf-8", "replace")


def _deadline(fn, ms):
    box = {}
    def _run():
        try:
            box["v"] = fn()
        except Exception as exc:
            box["e"] = exc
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


def _page_num(pg):
    try:
        page = int(pg)
    except Exception:
        page = 1
    return page if page >= 1 else 1


def _empty_page(page, limit=24):
    return {"list": [], "page": _page_num(page), "pagecount": 1, "limit": limit, "total": 0}


def _dedup_cards(rows):
    out = []
    seen = set()
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        vid = str(row.get("vod_id") or "")
        if not vid or vid in seen:
            continue
        seen.add(vid)
        out.append(row)
    return out


def _clean_text(value):
    text = re.sub(r"<br\s*/?>", "\n", str(value or ""), flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    text = _html.unescape(text)
    return re.sub(r"[ \t\r\f\v\u3000\u00a0]+", " ", text).strip()


def _play_name(name):
    return _clean_text(name).replace("$", "￥").replace("#", "﹟")


def _fix_url(base, url):
    text = str(url or "").strip().replace("&amp;", "&")
    if not text:
        return ""
    if text.startswith("//"):
        return "https:" + text
    return urljoin(str(base or "").rstrip("/") + "/", text)


def _pagecount(total, limit, page=1):
    try:
        total = max(0, int(total or 0))
        limit = max(1, int(limit or 1))
    except Exception:
        return _page_num(page)
    return max(_page_num(page), (total + limit - 1) // limit, 1)


def _ttl_get(store, key, ttl, stale=False):
    item = (store or {}).get(key)
    if not isinstance(item, tuple) or len(item) != 2:
        return None
    if stale or time.time() - item[0] < ttl:
        return item[1]
    return None


def _ttl_put(store, key, value, max_items=512):
    store[key] = (time.time(), value)
    while len(store) > max(1, int(max_items)):
        store.pop(next(iter(store)), None)
    return value


def _parallel_map(fn, items, workers=8):
    items = list(items or [])
    if not items:
        return []
    def _one(item):
        try:
            return fn(item)
        except Exception:
            return None
    if len(items) == 1 or int(workers or 1) <= 1:
        return [_one(item) for item in items]
    with ThreadPoolExecutor(max_workers=min(int(workers), len(items))) as pool:
        return list(pool.map(_one, items))


def _find_values(obj, keys, depth=8, _seen=None):
    if depth < 0:
        return []
    _seen = _seen if _seen is not None else set()
    if id(obj) in _seen:
        return []
    out = []
    if isinstance(obj, dict):
        _seen.add(id(obj))
        for key, value in obj.items():
            if key in keys:
                out.append(value)
            out.extend(_find_values(value, keys, depth - 1, _seen))
    elif isinstance(obj, (list, tuple)):
        _seen.add(id(obj))
        for value in obj:
            out.extend(_find_values(value, keys, depth - 1, _seen))
    return out


def _nuxt_decode(table, node):
    markers = {"ShallowReactive", "Reactive", "Ref", "EmptyRef", "Set", "Map", "Date", "RegExp", "BigInt", "null", "undefined", "NaN", "-0", "Infinity", "-Infinity"}
    seen = {}
    def inner(value):
        if isinstance(value, int) and not isinstance(value, bool) and 0 <= value < len(table):
            if value in seen:
                return seen[value]
            raw = table[value]
            if isinstance(raw, list) and raw and isinstance(raw[0], str) and raw[0] in markers:
                if raw[0] in ("ShallowReactive", "Reactive", "Ref"):
                    result = inner(raw[1]) if len(raw) > 1 else None
                elif raw[0] in ("Set", "Map") and len(raw) > 1:
                    result = inner(raw[1])
                else:
                    result = None
                seen[value] = result
                return result
            if isinstance(raw, list):
                out = []
                seen[value] = out
                out.extend(inner(item) for item in raw)
                return out
            if isinstance(raw, dict):
                out = {}
                seen[value] = out
                for key, item in raw.items():
                    out[key] = inner(item)
                return out
            seen[value] = raw
            return raw
        if isinstance(value, list):
            return [inner(item) for item in value]
        if isinstance(value, dict):
            return {key: inner(item) for key, item in value.items()}
        return value
    return inner(node)


def _dedup_episodes(episodes):
    out = []
    seen = set()
    for name, episode_id in episodes or []:
        key = str(episode_id or "")
        if not key or key in seen:
            continue
        seen.add(key)
        out.append((_play_name(name) or key, key))
    def _num(pair):
        m = re.search(r"(\d+(?:\.\d+)?)", pair[0])
        return float(m.group(1)) if m else float("inf")
    if out and all(_num(pair) != float("inf") for pair in out):
        out.sort(key=_num)
    return out

def _get(url, headers=None, timeout=30, attempts=3):
    h = {"User-Agent": UA, "Accept-Language": "zh-CN,zh;q=0.9"}
    if headers:
        h.update(headers)
    last = None
    for i in range(max(1, int(attempts))):
        try:
            r = requests.get(url, headers=h, timeout=timeout)
            status = _resp_status(r, 200)
            if status >= 400:
                raise RuntimeError("http %s" % status)
            text = _decode_bytes(_resp_bytes(getattr(r, "content", None)) or _resp_bytes(getattr(r, "text", "")), _header_dict(getattr(r, "headers", {})))
            if not text:
                raise RuntimeError("empty response")
            return text
        except Exception as err:
            last = err
        try:
            req = urllib.request.Request(url, headers=h, method="GET")
            with urllib.request.urlopen(req, timeout=timeout) as r:
                status = _resp_status(r, 200)
                text = _decode_bytes(r.read(), _header_dict(r.headers))
            if status >= 400 or not text:
                raise RuntimeError("http %s empty=%s" % (status, not text))
            return text
        except Exception as err:
            last = err
            time.sleep(0.6 * (i + 1))
    raise RuntimeError("fetch failed: %s %s" % (url, last))


def _remark(remark):
    return re.sub(r"[\s\u3000\u00a0]+", " ", str(remark or "")).strip()


def _item(x):
    x = x or {}
    return {
        "vod_id": str(x.get("vod_id") or ""),
        "vod_name": str(x.get("vod_name") or x.get("vod_id") or ""),
        "vod_pic": str(x.get("vod_pic") or ""),
        "vod_remarks": _remark(x.get("vod_remarks")),
        "vod_content": str(x.get("vod_content") or ""),
        "style": {"type": "rect", "ratio": 0.67},
    }


def _media_total(vid):
    return 0


def _media_range(vid, start, end):
    return b""


def _stream_params(path):
    parsed = urlparse(path)
    q = parse_qs(parsed.query)
    vid = (q.get("vid") or q.get("id") or [""])[0]
    if not vid:
        vid = parsed.path.rsplit("/", 1)[-1].split(".")[0]
    return {"vid": vid, "q": (q.get("q") or [""])[0]}


def _parse_range(value, total):
    text = str(value or "").strip().lower()
    if not text.startswith("bytes=") or not total:
        return None
    spec = text[6:].split(",")[0].strip()
    if "-" not in spec:
        return None
    left, right = spec.split("-", 1)
    if not left:
        if not right.isdigit():
            return None
        length = min(int(right), total)
        return (total - length, total - 1) if length else "unsatisfiable"
    if not left.isdigit():
        return None
    start = int(left)
    end = int(right) if right.isdigit() else total - 1
    end = min(end, total - 1)
    if start >= total or start > end:
        return "unsatisfiable"
    return start, end


class _StreamHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        return None

    def _fail(self, code, message):
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(message)))
        self.send_header("Connection", "close")
        self.end_headers()
        try:
            self.wfile.write(message)
        except OSError:
            pass

    def do_HEAD(self):
        self._serve(False)

    def do_GET(self):
        self._serve(True)

    def _serve(self, body):
        route = urlparse(self.path).path
        if not route.endswith(".mp4"):
            self._fail(404, b"not found")
            return
        params = _stream_params(self.path)
        total = _media_total(params["vid"])
        if not params["vid"] or not total:
            self._fail(502, b"media session failed")
            return
        requested = _parse_range(self.headers.get("Range"), total)
        if requested == "unsatisfiable":
            self.send_response(416)
            self.send_header("Content-Range", "bytes */%d" % total)
            self.send_header("Content-Length", "0")
            self.send_header("Connection", "close")
            self.end_headers()
            return
        start, end = requested if requested else (0, total - 1)
        data = _media_range(params["vid"], start, end) if body else b""
        self.send_response(206 if requested else 200)
        self.send_header("Content-Type", "video/mp4")
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(len(data)))
        if requested:
            self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, total))
        self.end_headers()
        if body and data:
            try:
                self.wfile.write(data)
            except Exception:
                self.close_connection = True


def _start_stream_server():
    global _STREAM_PORT
    if _STREAM_PORT:
        return _STREAM_PORT
    for port in range(9990, 10000):
        try:
            server = ThreadingHTTPServer(("127.0.0.1", port), _StreamHandler)
        except OSError:
            continue
        server.daemon_threads = True
        threading.Thread(target=server.serve_forever, daemon=True).start()
        _STREAM_PORT = port
        return port
    return 0


API = "https://spiderscloudcn2.51111666.com"
_STORE = {}
def _post(path, payload):
    h = {"User-Agent": UA, "Referer": SITE + "/home.html", "Origin": SITE, "Content-Type": "application/json"}
    last = None
    for i in range(4):
        try:
            r = requests.post(API + path, json=payload, headers=h, timeout=25)
            if _resp_status(r, 200) >= 400:
                raise RuntimeError("http %s" % _resp_status(r, 200))
            data = json.loads(_decode_bytes(_resp_bytes(getattr(r, "content", None)), _header_dict(getattr(r, "headers", {}))))
            return data.get("data") or {}
        except Exception as err:
            last = err
        try:
            req = urllib.request.Request(API + path, data=json.dumps(payload).encode("utf-8"), headers=h, method="POST")
            with urllib.request.urlopen(req, timeout=25) as r:
                data = json.loads(_decode_bytes(r.read(), _header_dict(r.headers)))
            return data.get("data") or {}
        except Exception as err:
            last = err
            time.sleep(0.8 * (i + 1))
    raise RuntimeError("api failed: %s" % last)
def _init_data():
    cached = _ttl_get(_STORE, "init", 1800, stale=True)
    if cached:
        return cached
    data = _post("/getDataInit", {"name": "John", "age": 31, "city": "New York"})
    _ttl_put(_STORE, "init", data)
    return data
def _list_data(type_id, page, content="", type_value=None):
    payload = {"command": "WEB_GET_INFO", "pageNumber": page, "RecordsPage": 20, "typeId": int(type_id), "typeMid": 1, "languageType": "CN", "content": content}
    if type_value is not None:
        payload["type"] = type_value
    return _post("/forward", payload)
def _card(row):
    return _item({"vod_id": "%s|%s" % (row.get("id"), row.get("type_Mid") or 1), "vod_name": _clean_text(row.get("vod_name")), "vod_pic": row.get("vod_pic") or "", "vod_remarks": row.get("vod_class") or ""})
def _rows(data):
    return _dedup_cards([_card(r) for r in (data.get("resultList") or []) if isinstance(r, dict) and r.get("id")])
def _detail_data(vid, mid):
    key = "detail:%s:%s" % (vid, mid)
    cached = _ttl_get(_STORE, key, 1800, stale=True)
    if cached:
        return cached
    data = _post("/forward", {"command": "WEB_GET_INFO_DETAIL", "type_Mid": mid, "id": vid, "languageType": "CN"})
    _ttl_put(_STORE, key, data)
    return data
def _parse_vid(raw):
    parts = str(raw or "").split("|")
    vid = parts[0] if parts else ""
    mid = parts[1] if len(parts) > 1 and parts[1] else "1"
    xl = parts[2] if len(parts) > 2 and parts[2] else "1"
    return vid, mid, xl

class Spider(_BaseSpider):
    def getName(self):
        return "gg11gg"

    def isVideoFormat(self, url):
        u = str(url or "").lower()
        return any(k in u for k in (".mp4", ".m3u8", "video_mp4", "mime_type=video"))

    def manualVideoCheck(self):
        return False

    def getDependence(self):
        return []

    def download(self, path, url):
        return ""

    def liveContent(self):
        return {}

    def isVPAYard(self, flag):
        return False

    def action(self, action):
        return ""

    def init(self, extend=""):
        return None

    def destroy(self):
        return None

    def homeContent(self, filter):
        class_list = [
            {"type_id": c["type_id"], "type_name": c["type_name"]}
            for c in CATEGORY_TREE
        ]
        filters = {}
        for c in CATEGORY_TREE:
            groups = []
            source_groups = []
            if c.get("subcategories"):
                source_groups.append(c["subcategories"])
            source_groups.extend(c.get("groups", []))
            for g in source_groups:
                opts = [{"n": n, "v": v} for n, v in g.get("value", [])]
                if not opts:
                    continue
                values = [{"n": "全部", "v": ""}]
                values += opts
                groups.append({"key": g["key"], "name": g["name"], "value": values})
            filters[c["type_id"]] = groups
        return ({"class": class_list, "filters": filters, "list": []})

    def homeVideoContent(self):
        try:
            return ({"list": _rows(_list_data(1, 1))})
        except Exception:
            return ({"list": []})

    def categoryContent(self, tid, pg, filter, extend):
        try:
            page = max(1, int(pg))
        except (TypeError, ValueError):
            page = 1
        raw = str(tid or "").strip()
        sub = ""
        if "/" in raw:
            raw, sub = raw.split("/", 1)
        base = LEGACY_TID.get(raw, raw)
        if isinstance(extend, str) and extend:
            try:
                extend = json.loads(extend)
            except Exception:
                extend = {}
        params = {}
        groups = []
        for c in CATEGORY_TREE:
            if c["type_id"] == base:
                if c.get("subcategories"):
                    groups.append(c["subcategories"])
                groups.extend(c.get("groups", []))
                break
        if isinstance(extend, dict):
            for g in groups:
                value = extend.get(g["key"])
                if value:
                    params[g["key"]] = str(value).strip().strip("/").split("/")[-1]
            for key in ("sub", "category", "cate", "selector"):
                value = extend.get(key)
                if value:
                    sub = str(value).strip().strip("/").split("/")[-1]
                    break
        type_id = params.get("sub") or sub or base
        try:
            data = _list_data(type_id, page)
        except Exception:
            return ({"page": page, "pagecount": page, "limit": 20, "total": 0, "list": []})
        total = int(data.get("count") or 0)
        rows = _rows(data)
        return ({"page": page, "pagecount": int(data.get("pageAllNumber") or _pagecount(total, 20, page)), "limit": 20, "total": total, "list": rows})

    def searchContent(self, key, quick=False, pg="1"):
        page = _page_num(pg)
        if not str(key or "").strip():
            return _empty_page(page, 20)
        try:
            data = _list_data(0, page, content=str(key).strip(), type_value=1)
        except Exception:
            return _empty_page(page, 20)
        total = int(data.get("count") or 0)
        return ({"page": page, "pagecount": int(data.get("pageAllNumber") or _pagecount(total, 20, page)), "limit": 20, "total": total, "list": _rows(data)})

    def detailContent(self, ids):
        sid = str(ids[0] if isinstance(ids, (list, tuple)) else ids)
        vid, mid, _xl = _parse_vid(sid)
        data = _detail_data(vid, mid)
        res = data.get("result") or {}
        links = (_init_data().get("macVodLinkMap") or {}).get(str(res.get("vod_server_id"))) or {}
        pic = str(res.get("vod_pic") or "")
        if pic and not pic.startswith(("http://", "https://")):
            pic = str(links.get("PIC_LINK_1") or "") + pic
        lines = []
        urls = []
        for xl, name in (("1", "国内线路1"), ("2", "国内线路2"), ("3", "海外线路")):
            if links.get("LINK_" + xl) and res.get("vod_url"):
                lines.append(name)
                urls.append(_play_name("播放") + "$" + "%s|%s|%s" % (vid, mid, xl))
        return ({"list": [{
            "vod_id": sid,
            "vod_name": _clean_text(res.get("vod_name")),
            "vod_pic": pic,
            "vod_year": str(res.get("vod_time_add") or "")[:4],
            "vod_area": "",
            "vod_director": "",
            "vod_actor": "",
            "vod_content": _clean_text(res.get("typeName")),
            "vod_remarks": _remark(res.get("vod_class") or res.get("vod_time_add") or ""),
            "vod_play_from": "$$$".join(lines),
            "vod_play_url": "$$$".join(urls),
        }]})

    def _extract_direct(self, flag, vid):
        vid_id, mid, xl = _parse_vid(vid)
        if str(flag or "") in ("国内线路2",):
            xl = "2"
        elif str(flag or "") in ("海外线路",):
            xl = "3"
        elif str(flag or "") in ("国内线路1",):
            xl = "1"
        res = (_detail_data(vid_id, mid).get("result") or {})
        links = (_init_data().get("macVodLinkMap") or {}).get(str(res.get("vod_server_id"))) or {}
        base = str(links.get("LINK_" + xl) or links.get("LINK_1") or "")
        url = base + str(res.get("vod_url") or "") if base and res.get("vod_url") else ""
        if url.startswith(("http://", "https://")):
            return url, {"Referer": SITE + "/"}
        return "", {}

    def playerContent(self, flag, id, vipFlags=None):
        direct = ""
        direct_header = {}
        try:
            direct, direct_header = self._extract_direct(flag, id)
        except Exception:
            direct, direct_header = "", {}
        direct = str(direct or "").strip()
        if direct.startswith(("http://", "https://")):
            header = {"User-Agent": MEDIA_UA}
            if isinstance(direct_header, dict):
                header.update(direct_header)
            return {
                "parse": 0,
                "jx": 0,
                "playUrl": "",
                "url": direct,
                "header": header,
            }
        proxy = ""
        try:
            if hasattr(self, "getProxyUrl"):
                proxy = (self.getProxyUrl() or "").strip()
        except Exception:
            proxy = ""
        if proxy:
            sep = "&" if "?" in proxy else "?"
            return {
                "parse": 0,
                "jx": 0,
                "playUrl": "",
                "url": proxy + sep + urlencode({"id": str(id), "q": "1080"}),
                "header": {"User-Agent": MEDIA_UA},
            }
        port = 0
        try:
            port = _start_stream_server()
        except Exception:
            port = 0
        if port:
            return {
                "parse": 0,
                "jx": 0,
                "playUrl": "",
                "url": "http://127.0.0.1:%d/stream.mp4?%s" % (port, urlencode({"vid": str(id), "q": "1080"})),
                "header": {"User-Agent": UA},
            }
        return {
            "parse": 1,
            "jx": 0,
            "playUrl": "",
            "url": SITE + "/",
            "header": {"User-Agent": UA},
        }

    def proxy(self, param):
        return self.localProxy(param)

    def localProxy(self, param):
        param = param or {}
        vid = str(param.get("vid") or param.get("id") or param.get("mediaId") or "").strip()
        if not vid:
            for key, value in param.items():
                text = str(value or "").strip()
                if text.isdigit() and len(text) >= 10:
                    vid = text
                    break
        if not vid:
            return [400, "text/plain; charset=utf-8", b"missing vid"]
        return [500, "text/plain; charset=utf-8", b"media source not implemented"]

