# -*- coding: utf-8 -*-
"""
AI麻豆影院 · TVBox Python 插件 (type = 3)
站点: dn.zwmd3.top (永久域名 zwmd3.top/md)
作者: Zaka

结构要点(全部实测):
  - 首页    : /md/
  - 分类    : /md/sort/{id}.html        分页 /md/sort/{id}-{pg}.html     24条/页
  - 标签页  : /md/label/{标签}/{pg}     中文标签需 URL 编码           24条/页
  - 详情    : /md/view/{id}.html        单集直出 m3u8
  - 搜索    : /md/query?keyword=词&pg=N                                24条/页
  - 封面    : 列表图带 /_t/360/ 缩略前缀, 去掉即原图(实测 53KB~200KB 真图)
  - 播放    : <video data-src="m3u8直链">  HLS + AES-128, key/IV 写在 m3u8 内, 播放器自解
  - 域名池  : 站点 dn.zwmd3.top / zwmd3.top
              图床 qmjpg21.bar -> qmjpg27~36.cyou
              播放 qmm3u8.vip -> c10.hs100.top

配置示例(ext):
  {"host": "dn.zwmd3.top"}
  {"url": "https://dn.zwmd3.top/md/"}
  ext 留空也行, 会按内置域名池探测
"""

import json
import re
import time
from urllib.parse import quote

try:
    import warnings
    warnings.filterwarnings("ignore")
except Exception:
    pass

try:
    import requests
except Exception:
    requests = None

try:
    import urllib.request as _ur
except Exception:
    _ur = None

UA = ("Mozilla/5.0 (Linux; Android 13; SM-G991B) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0.0.0 Mobile Safari/537.36")

# ---------------- 站点配置区 ----------------
ENTRY = "https://dn.zwmd3.top"
HOSTS = ["dn.zwmd3.top", "zwmd3.top"]
PATH = "/md"
TIMEOUT = 12
PER_PAGE = 24

IMG_CUR = "qmjpg21.bar"
IMG_ALT = ["qmjpg27.cyou", "qmjpg28.cyou", "qmjpg29.cyou", "qmjpg30.cyou",
           "qmjpg31.cyou", "qmjpg32.cyou", "qmjpg33.cyou", "qmjpg34.cyou",
           "qmjpg35.cyou", "qmjpg36.cyou"]
PLAY_CUR = "qmm3u8.vip"
PLAY_ALT = ["c10.hs100.top"]

# 分类: sort id -> 名称 (取自站点导航, 实测有效)
TYPES = [
    ("2654862604", "国产自拍"),
    ("4266264951", "AI短剧"),
    ("2098926440", "日本无码"),
    ("4226555225", "欧美"),
    ("2059216714", "主播"),
]

# 标签页(取自站点标签云, 走 /md/label/ 真实列表页)
TAGS = ["人妻", "熟女", "巨乳", "素人", "痴女", "后宫", "同学", "同事",
        "师生", "大女主", "穿越", "玄幻", "异界", "末日", "荒岛", "冒险",
        "现代", "ntr"]


def log(*a):
    try:
        print("[aimadou]", *a)
    except Exception:
        pass


class Spider(object):
    _instance = None

    @classmethod
    def getInstance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def __init__(self):
        self.base_ok = ""
        self._sess = None
        self.hosts = list(HOSTS)

    def getDependence(self):
        return []

    # ---------------- 网络层 ----------------
    def _session(self):
        if self._sess is None and requests is not None:
            s = requests.Session()
            s.headers.update({
                "User-Agent": UA,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            })
            self._sess = s
        return self._sess

    def _get(self, url, referer=None, timeout=TIMEOUT):
        """带重试 + 二级兜底的 GET, 返回文本"""
        for i in range(2):
            t = self._get_once(url, referer, timeout + i * 4)
            if t:
                return t
            time.sleep(0.4 + i * 0.4)
        return ""

    def _get_once(self, url, referer=None, timeout=TIMEOUT):
        hdr = {"User-Agent": UA,
               "Accept": "text/html,*/*;q=0.8",
               "Accept-Language": "zh-CN,zh;q=0.9"}
        if referer:
            hdr["Referer"] = referer
        s = self._session()
        err = None
        if s is not None:
            try:
                r = s.get(url, headers=hdr, timeout=timeout, verify=False)
                if r.status_code == 200 and r.text:
                    r.encoding = r.apparent_encoding or "utf-8"
                    return r.text
                err = "http %s" % r.status_code
            except Exception as e:
                err = str(e)
        if _ur is not None:
            try:
                req = _ur.Request(url, headers=hdr)
                with _ur.urlopen(req, timeout=timeout) as resp:
                    raw = resp.read()
                for enc in ("utf-8", "gbk", "gb18030"):
                    try:
                        return raw.decode(enc)
                    except Exception:
                        continue
                return raw.decode("utf-8", "ignore")
            except Exception as e:
                err = str(e)
        if err:
            log("GET FAIL", url[:90], err)
        return ""

    # ---------------- 域名池 ----------------
    def _candidates(self, ext_host=None):
        out = []
        if ext_host:
            h = str(ext_host).strip().rstrip("/")
            if not h.startswith("http"):
                h = "https://" + h
            out.append(h)
        for h in self.hosts:
            u = h if h.startswith("http") else "https://" + h
            if u.rstrip("/") not in [x.rstrip("/") for x in out]:
                out.append(u.rstrip("/"))
        return out

    def _probe(self, base):
        html = self._get(base.rstrip("/") + PATH + "/", timeout=8)
        return bool(html) and ('class="card"' in html)

    def _base(self, ext_host=None):
        if ext_host:
            for b in self._candidates(ext_host):
                if self._probe(b):
                    return b.rstrip("/")
        if self.base_ok and self._probe(self.base_ok):
            return self.base_ok
        for b in self._candidates():
            if self._probe(b):
                self.base_ok = b.rstrip("/")
                return self.base_ok
        return (ENTRY.rstrip("/") if not ext_host else self._candidates(ext_host)[0].rstrip("/"))

    @staticmethod
    def _abs(base, href):
        if not href:
            return ""
        href = href.strip()
        if href.startswith("//"):
            return "https:" + href
        if href.startswith("http"):
            return href
        if href.startswith("/"):
            return base + href
        return base + "/" + href

    @staticmethod
    def _txt(s):
        if not s:
            return ""
        s = re.sub(r"<script[\s\S]*?</script>", "", s, flags=re.I)
        s = re.sub(r"<[^>]+>", "", s)
        s = s.replace("&nbsp;", " ").replace("&amp;", "&").replace("&quot;", '"')
        s = s.replace("&lt;", "<").replace("&gt;", ">").replace("&#39;", "'")
        return re.sub(r"\s+", " ", s).strip()

    # ---------------- 图片处理 ----------------
    def _pic(self, url):
        """缩略图 -> 原图"""
        if not url:
            return ""
        u = url.strip()
        if u.startswith("//"):
            u = "https:" + u
        if u.startswith("data:"):
            return ""
        # 去掉缩略前缀 /_t/360/
        u = re.sub(r"/_t/\d+/", "/", u)
        return u

    # ---------------- 列表解析 ----------------
    CARD_SPLIT = re.compile(r'<a class="card" href="([^"]*?/view/(\d+)\.html)"', re.I)

    def _parse_list(self, html, base):
        items = []
        if not html:
            return items
        marks = [(m.start(), m.group(1), m.group(2))
                 for m in self.CARD_SPLIT.finditer(html)]
        seen = set()
        for idx, (pos, href, vid) in enumerate(marks):
            end = marks[idx + 1][0] if idx + 1 < len(marks) else min(len(html), pos + 2500)
            blk = html[pos:end]
            if vid in seen:
                continue
            seen.add(vid)
            name = ""
            m = re.search(r'<div class="tt">([\s\S]*?)</div>', blk)
            if m:
                name = self._txt(m.group(1))
            if not name:
                m = re.search(r'title="([^"]{1,300})"', blk)
                if m:
                    name = self._txt(m.group(1))
            if not name:
                m = re.search(r'<img[^>]+alt="([^"]{1,300})"', blk)
                if m:
                    name = self._txt(m.group(1))
            pic = ""
            m = re.search(r'<img[^>]+(?:src|data-src)="([^"]+)"', blk)
            if m:
                src = m.group(1)
                if src.startswith("data:"):
                    m2 = re.search(r'data-fb="([^"]+)"', blk)
                    src = m2.group(1) if m2 else ""
                pic = self._pic(self._abs(base, src)) if src else ""
            remark = ""
            m = re.search(r'<span class="new">([\s\S]*?)</span>', blk)
            if m:
                remark = self._txt(m.group(1))
            typ = ""
            m = re.search(r'<span class="mt-t">([\s\S]*?)</span>', blk)
            if m:
                typ = self._txt(m.group(1))
            when = ""
            m = re.search(r'<div class="mt">[\s\S]*?<span>([\s\S]*?)</span>', blk)
            if m:
                when = self._txt(m.group(1))
            parts = [x for x in (typ, when, remark) if x]
            items.append({
                "vod_id": vid,
                "vod_name": name or ("视频 " + vid),
                "vod_pic": pic,
                "vod_remarks": " · ".join(parts),
            })
        return items

    def _parse_total_page(self, html, default=1):
        if not html:
            return default
        m = re.search(r'第\s*\d+\s*/\s*(\d+)\s*页', html)
        if m:
            try:
                return max(1, int(m.group(1)))
            except Exception:
                pass
        nums = [int(x) for x in re.findall(r'/sort/\d+-(\d+)\.html', html)]
        nums += [int(x) for x in re.findall(r'/label/[^"/]+/(\d+)', html)]
        nums += [int(x) for x in re.findall(r'[?&]pg=(\d+)', html)]
        return max(nums) if nums else default

    # ---------------- 详情解析 ----------------
    def _parse_detail(self, html, vid, base):
        vod = {
            "vod_id": vid,
            "vod_name": "",
            "vod_pic": "",
            "type_name": "",
            "vod_year": "",
            "vod_area": "",
            "vod_remarks": "",
            "vod_actor": "",
            "vod_director": "",
            "vod_content": "",
            "vod_play_from": "AI麻豆",
            "vod_play_url": "",
        }
        if not html:
            return vod

        m = re.search(r"<h1>([\s\S]*?)</h1>", html)
        if m:
            vod["vod_name"] = self._txt(m.group(1))

        # 封面: info-pic 是原图, og:image 兜底, video poster 再兜底
        m = re.search(r'<div class="info-pic">[\s\S]{0,400}?<img[^>]+src="([^"]+)"', html)
        if m:
            vod["vod_pic"] = self._pic(m.group(1))
        if not vod["vod_pic"]:
            m = re.search(r'<meta property="og:image" content="([^"]+)"', html)
            if m:
                vod["vod_pic"] = self._pic(m.group(1))
        if not vod["vod_pic"]:
            m = re.search(r'<video[^>]+poster="([^"]+)"', html)
            if m:
                vod["vod_pic"] = self._pic(m.group(1))

        # meta 行: 分类 / 更新时间
        m = re.search(r'<div class="meta">([\s\S]*?)</div>', html)
        if m:
            meta = m.group(1)
            mt = re.search(r'<a class="meta-t"[^>]*>([\s\S]*?)</a>', meta)
            if mt:
                vod["type_name"] = self._txt(mt.group(1))
            spans = [self._txt(x) for x in re.findall(r"<span>([\s\S]*?)</span>", meta)]
            spans = [s for s in spans if s]
            for s in spans:
                if re.search(r"\d{4}-\d{2}-\d{2}", s):
                    vod["vod_remarks"] = re.sub(r"\s*更新\s*$", "", s).strip()
                    break
            if not vod["vod_remarks"] and spans:
                vod["vod_remarks"] = spans[0]

        # 简介
        m = re.search(r'<meta property="og:description" content="([^"]*)"', html)
        if m:
            vod["vod_content"] = self._txt(m.group(1))
        if not vod["vod_content"]:
            vod["vod_content"] = vod["vod_name"]

        # 播放地址
        play_url = ""
        m = re.search(r'<video[^>]+data-src="([^"]+)"', html)
        if m:
            play_url = m.group(1).strip()
        if not play_url:
            m = re.search(r"https?://[^\"' <>\\]+\.m3u8[^\"' <>\\]*", html)
            if m:
                play_url = m.group(0)

        if play_url:
            vod["vod_play_url"] = "正片$" + play_url
        return vod

    # ---------------- 对外接口 ----------------
    def init(self, extend=""):
        ext = {}
        if extend:
            try:
                ext = json.loads(extend) if isinstance(extend, str) else (extend or {})
            except Exception:
                ext = {}
        host = ""
        if isinstance(ext, dict):
            host = ext.get("host") or ""
            if not host and ext.get("url"):
                u = str(ext["url"]).strip()
                try:
                    host = u.split("//", 1)[1].split("/", 1)[0]
                except Exception:
                    host = ""
            if ext.get("hosts"):
                try:
                    for h in ext["hosts"]:
                        h = str(h).strip()
                        if h and h.rstrip("/") not in self.hosts:
                            self.hosts.insert(0, h.rstrip("/"))
                except Exception:
                    pass
        self.base_ok = self._base(host)
        log("base:", self.base_ok)

    def _classes(self):
        cs = [{"type_id": "home", "type_name": "🆕 最新更新"}]
        for tid, name in TYPES:
            cs.append({"type_id": "type_" + tid, "type_name": name})
        for t in TAGS:
            cs.append({"type_id": "tag_" + t, "type_name": "🏷 " + t})
        cs.append({"type_id": "check", "type_name": "🩺 线路自检"})
        return cs

    def _url_for(self, base, tid, pg):
        if tid == "home":
            return base + PATH + "/"
        if tid.startswith("type_"):
            t = tid[5:]
            if pg <= 1:
                return "%s%s/sort/%s.html" % (base, PATH, t)
            return "%s%s/sort/%s-%d.html" % (base, PATH, t, pg)
        if tid.startswith("tag_"):
            tag = tid[4:]
            return "%s%s/label/%s/%d" % (base, PATH, quote(tag), pg)
        return base + PATH + "/"

    def homeContent(self, filter=False):
        base = self.base_ok or self._base()
        return {"class": self._classes(), "filters": {}}

    def homeVideoContent(self):
        base = self.base_ok or self._base()
        html = self._get(base + PATH + "/")
        return {"list": self._parse_list(html, base)}

    def categoryContent(self, tid, pg, filter=False, extend=None):
        base = self.base_ok or self._base()
        try:
            pg = int(pg)
        except Exception:
            pg = 1
        pg = max(pg, 1)
        tid = str(tid or "home")

        if tid == "check":
            return self._self_check(base)

        url = self._url_for(base, tid, pg)
        html = self._get(url, referer=base + PATH + "/")
        vlist = self._parse_list(html, base)
        total = self._parse_total_page(html, pg)
        # 没有页码信息时, 拿到满页就认为还能翻
        if total <= 1 and len(vlist) >= PER_PAGE:
            total = pg + 1
        if not vlist:
            total = max(pg, 1)
        return {
            "list": vlist,
            "page": pg,
            "pagecount": max(total, pg),
            "limit": PER_PAGE if vlist else 0,
            "total": max(total, pg) * PER_PAGE,
        }

    def detailContent(self, array):
        if not array:
            return {"list": []}
        vid = str(array[0]).strip()
        base = self.base_ok or self._base()
        url = "%s%s/view/%s.html" % (base, PATH, vid)
        html = self._get(url, referer=base + PATH + "/")
        vod = self._parse_detail(html, vid, base)
        if not vod["vod_name"]:
            vod["vod_name"] = "视频 " + vid
        return {"list": [vod]}

    def searchContent(self, key, quick=False, pg="1"):
        base = self.base_ok or self._base()
        try:
            pg = int(pg)
        except Exception:
            pg = 1
        pg = max(pg, 1)
        url = "%s%s/query?keyword=%s" % (base, PATH, quote(str(key)))
        if pg > 1:
            url += "&pg=%d" % pg
        html = self._get(url, referer=base + PATH + "/")
        vlist = self._parse_list(html, base)
        total = self._parse_total_page(html, pg)
        if total <= 1 and len(vlist) >= PER_PAGE:
            total = pg + 1
        if not vlist:
            total = max(pg, 1)
        return {
            "list": vlist,
            "page": pg,
            "pagecount": max(total, pg),
            "limit": PER_PAGE if vlist else 0,
            "total": max(total, pg) * PER_PAGE,
        }

    def playerContent(self, flag, id, vipFlags=None):
        base = self.base_ok or self._base()
        u = str(id or "").strip()
        if ".m3u8" in u or u.startswith("http") and not u.endswith(".html"):
            return {"parse": 0, "playUrl": "", "url": u,
                    "header": {"User-Agent": UA, "Referer": base + "/"}}
        # 兜底: 传进来的是详情页地址
        if u.startswith("http") and u.endswith(".html"):
            html = self._get(u, referer=base + PATH + "/")
            m = re.search(r'<video[^>]+data-src="([^"]+)"', html) if html else None
            if not m and html:
                m = re.search(r"https?://[^\"' <>\\]+\.m3u8[^\"' <>\\]*", html)
            if m:
                return {"parse": 0, "playUrl": "", "url": m.group(1).strip(),
                        "header": {"User-Agent": UA, "Referer": base + "/"}}
        # 纯 id
        if re.match(r"^\d+$", u):
            html = self._get("%s%s/view/%s.html" % (base, PATH, u),
                             referer=base + PATH + "/")
            m = re.search(r'<video[^>]+data-src="([^"]+)"', html) if html else None
            if m:
                return {"parse": 0, "playUrl": "", "url": m.group(1).strip(),
                        "header": {"User-Agent": UA, "Referer": base + "/"}}
        return {"parse": 0, "playUrl": "", "url": u,
                "header": {"User-Agent": UA}}

    # ---------------- 自检 ----------------
    def _self_check(self, base):
        ok_pic = "https://img.icons8.com/color/96/checked-checkbox.png"
        bad_pic = "https://img.icons8.com/color/96/cancel.png"
        rows = [{
            "vod_id": "check_site",
            "vod_name": "站点: " + base,
            "vod_pic": ok_pic,
            "vod_remarks": "当前线路",
        }]

        total_good = 0
        for tid, name in TYPES:
            t0 = time.time()
            html = self._get("%s%s/sort/%s.html" % (base, PATH, tid), timeout=10)
            n = len(self._parse_list(html, base))
            cost = time.time() - t0
            if n:
                total_good += 1
            rows.append({
                "vod_id": "check_" + tid,
                "vod_name": ("✅ " if n else "❌ ") + name,
                "vod_pic": ok_pic if n else bad_pic,
                "vod_remarks": "%d 条 / %.2fs" % (n, cost),
            })

        # 标签页抽查
        try:
            h = self._get("%s%s/label/%s/1" % (base, PATH, quote("人妻")), timeout=10)
            n = len(self._parse_list(h, base))
            rows.append({
                "vod_id": "check_tag",
                "vod_name": ("✅ 标签页" if n else "❌ 标签页"),
                "vod_pic": ok_pic if n else bad_pic,
                "vod_remarks": "人妻 %d 条" % n,
            })
        except Exception as e:
            rows.append({"vod_id": "check_tag", "vod_name": "❌ 标签页",
                         "vod_pic": bad_pic, "vod_remarks": str(e)[:40]})

        # 封面 + 播放链路
        try:
            home = self._get(base + PATH + "/", timeout=10)
            first = self._parse_list(home, base)
            if first:
                vid = first[0]["vod_id"]
                html = self._get("%s%s/view/%s.html" % (base, PATH, vid), timeout=10)
                m = re.search(r'<video[^>]+data-src="([^"]+)"', html) if html else None
                if m:
                    pl = self._get(m.group(1), timeout=10)
                    good = ("#EXTM3U" in pl)
                    rows.append({
                        "vod_id": "check_play",
                        "vod_name": ("✅ 播放链路" if good else "❌ 播放链路"),
                        "vod_pic": ok_pic if good else bad_pic,
                        "vod_remarks": m.group(1).split("//")[-1].split("/")[0],
                    })
                else:
                    rows.append({"vod_id": "check_play", "vod_name": "❌ 播放链路",
                                 "vod_pic": bad_pic, "vod_remarks": "详情页没取到 m3u8"})
                rows.append({
                    "vod_id": "check_pic",
                    "vod_name": ("✅ 封面" if first[0]["vod_pic"] else "❌ 封面"),
                    "vod_pic": first[0]["vod_pic"] or bad_pic,
                    "vod_remarks": (first[0]["vod_pic"].split("//")[-1].split("/")[0]
                                    if first[0]["vod_pic"] else "无封面"),
                })
        except Exception as e:
            rows.append({"vod_id": "check_play", "vod_name": "❌ 播放链路",
                         "vod_pic": bad_pic, "vod_remarks": str(e)[:40]})

        rows.append({
            "vod_id": "check_sum",
            "vod_name": "主线通过 %d/%d" % (total_good, len(TYPES)),
            "vod_pic": ok_pic if total_good >= 3 else bad_pic,
            "vod_remarks": "点下面看首页",
        })
        return {"list": rows, "page": 1, "pagecount": 1, "limit": len(rows),
                "total": len(rows)}


if __name__ == "__main__":
    sp = Spider()
    sp.init("")
    print("base:", sp.base_ok)
    hc = sp.homeContent()
    print("分类数:", len(hc.get("class", [])))
    hh = sp.homeVideoContent()
    print("首页条数:", len(hh.get("list", [])))
    for v in hh.get("list", [])[:3]:
        print("  ", v["vod_id"], v["vod_name"][:36], "|", v["vod_pic"][:70], "|", v["vod_remarks"])
    for tid in ("type_2654862604", "tag_人妻"):
        cc = sp.categoryContent(tid, "1")
        print(tid, "第1页:", len(cc.get("list", [])), "共", cc.get("pagecount"), "页")
        if cc.get("list"):
            print("   ", cc["list"][0]["vod_name"][:36], "|", cc["list"][0]["vod_pic"][:80])
    cc2 = sp.categoryContent("type_2654862604", "2")
    print("第2页:", len(cc2.get("list", [])), "首条:", cc2["list"][0]["vod_name"][:30] if cc2.get("list") else "-")
    if hh.get("list"):
        vid = hh["list"][0]["vod_id"]
        d = sp.detailContent([vid])["list"][0]
        print("详情:", d["vod_name"][:30], "|", d["type_name"], "|", d["vod_remarks"])
        print("  封面:", d["vod_pic"][:90])
        print("  播放:", d["vod_play_url"][:120])
    ss = sp.searchContent("人妻", False, "1")
    print("搜索 人妻:", len(ss.get("list", [])), "共", ss.get("pagecount"), "页")
    ss2 = sp.searchContent("人妻", False, "2")
    print("搜索第2页:", len(ss2.get("list", [])))
