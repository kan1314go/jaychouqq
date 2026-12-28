# -*- coding: utf-8 -*-
# TVBox py 插件：红果成人短剧（hgcrdjwzqk47286.forum）
# 首页最新 + 19 个主分类 + 155 个站内标签，分类名全中文
# 详情页 -> 播放页源码里直接带 m3u8 直链，直连播放，不经过任何解析器
# 用法：把本文件放进 /sdcard/TVBox/spider/，配置里 api 指向它（type=3）
# 换域名不用改代码：配置里 ext 填 {"base":"https://新域名"}

import sys
import json
import re
import time
import ssl
import html
import urllib.parse
import urllib.request

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass

SITE = "https://hgcrdjwzqk47286.forum"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

# ---------------- 站点导航里的 19 个主分类（数字是站内分类 ID） ----------------
CATS = [
    ("223", "国产视频"),
    ("226", "中文情色"),
    ("228", "国产传媒"),
    ("230", "日本有码"),
    ("232", "日本无码"),
    ("234", "欧美无码"),
    ("236", "强奸乱伦"),
    ("238", "制服诱惑"),
    ("240", "直播主播"),
    ("242", "激情动漫"),
    ("244", "明星换脸"),
    ("246", "抖阴视频"),
    ("248", "女优明星"),
    ("254", "网-曝-门"),
    ("260", "AV解说"),
    ("262", "SM调教"),
    ("264", "萝莉少女"),
    ("270", "玩偶姐姐"),
    ("294", "VR视角"),
]

# ---------------- 站内标签（全部实测有片，空的已剔除） ----------------
TAGS = [
    "逼操翻", "跳蛋", "榨精姬", "公厕", "高中生", "熟女", "女仆装", "蕾丝",
    "91传媒", "肉便器", "女仆", "瑜伽裤", "学校", "喷水", "飞机杯", "cosplay",
    "小学生", "人兽", "孕妇", "吞精", "富婆", "江疏影", "莉哥", "小青蛙",
    "大学生", "潮喷", "人妖", "玩偶姐姐", "外婆", "少妇", "老板娘", "大阴唇",
    "白丝袜", "淫语", "真实父女", "阳台", "性药", "巨尻", "夯先生", "妈妈",
    "初中生", "干妈", "办公室", "网红", "骑乘", "教师", "对白", "老婆",
    "震动棒", "户外", "调教", "开大车", "性奴", "网曝门", "激情", "内射",
    "爆乳", "医院", "推特", "大神", "足交", "程小雨", "巨乳", "丁字裤",
    "姐姐", "叫妈妈", "激烈", "抽插", "口爆", "操母", "狂魔", "肉丝",
    "医生", "修女装", "真实姐弟", "小橙子", "SM", "大黑牛", "精灵", "爆网",
    "性爱私拍骚气十足", "白丝美少女淫欲挑逗", "萝莉女神无套内射粉穴", "捆绑爆操内射", "00后白虎母狗", "猛看妹穴反差婊", "内射大屁股女友", "骚穴性爱淫荡女友",
    "纯欲白虎嫩妹", "大奶美女吃鸡啪啪", "大眼萌妹性感蜂腰插到潮喷", "国产小姐姐口交合集", "和大熊人妻疯狂做爱", "变态医生迷奸美艳少妇", "够骚药迷奸后妈", "黑逼屁眼",
    "农村大婶吃鸡巴", "老骚逼车震偷情", "找个大鸡巴操", "带孩子操逼", "已婚老骚逼", "熟女黑蝴蝶", "一面弄一面喷尿", "巨乳后妈我的性奴",
    "骚妈妈母子乱伦", "前列腺高潮", "巨乳美臀喷水网红", "熟女强奸母子乱伦", "不行了屁眼都麻木了", "轮操姐妹花", "肥美鲍鱼道具自慰", "暴力迷玩虐操",
    "迷奸破处实现小护士", "樱桃美乳蜜桃大屁股肉感十足", "黑丝美臀骚屁股后入爆爽", "蕨起屁股秒变骚货", "后入萝莉妹妹极品蜜桃臀", "穿上黑丝白丝的屁股太骚了", "淫叫呻吟不断", "巨根后入爆操小穴",
    "丰满的大屁股配上白虎馒头逼", "黑丝白虎少女", "像母狗一样趴在被后入", "高中生调教白虎骚逼", "宿舍自拍拉上窗帘淫荡自慰", "口爆吞精真爽……", "极品白虎炮架子自慰喷水", "街拍",
    "裸露", "便所蟲", "haze", "巨物", "吻", "太妹", "小姑娘", "爱情",
    "星宫", "吉野", "川上", "奶奶灰", "初次", "游戏", "工口", "终于尼",
    "母子相", "熟", "七七", "刷", "萌崽儿", "专约老", "酒店经理", "小树林",
    "会玩", "门事",
]

CARD_RE = re.compile(
    r'<a[^>]*href="([^"]*display/id/\d+\.html)"[^>]*class="[^"]*athumb[^"]*"[^>]*>(.*?)</a>',
    re.S | re.I)
CARD_RE2 = re.compile(
    r'<a[^>]*class="[^"]*athumb[^"]*"[^>]*href="([^"]*display/id/\d+\.html)"[^>]*>(.*?)</a>',
    re.S | re.I)
IMG_RE = re.compile(r'<img[^>]*?(?:data-original|data-src|src)="([^"]+)"', re.I)
P_RE = re.compile(r'<p[^>]*>(.*?)</p>', re.S | re.I)
TITLE_RE = re.compile(r'<h1[^>]*>(.*?)</h1>', re.S | re.I)
PIC_RE = re.compile(r'<div class="images">\s*<img[^>]*?src="([^"]+)"', re.S | re.I)
PLAY_RE = re.compile(r"var\s+playUrl\s*=\s*'([^']+)'", re.I)
PLAY_RE2 = re.compile(r'var\s+playUrl\s*=\s*"([^"]+)"', re.I)
PAGE_RE = re.compile(r"第\s*(\d+)\s*页")
ID_RE = re.compile(r'/display/id/(\d+)\.html', re.I)
META_RE = re.compile(r'<meta name="description"\s+content="([^"]*)"', re.I)


def _txt(s):
    if not s:
        return ""
    s = re.sub(r"<[^>]+>", "", s)
    s = html.unescape(s).replace("\xa0", " ")
    return re.sub(r"\s+", " ", s).strip()


def _clean_title(t):
    t = _txt(t)
    t = re.sub(r"^\[(直播|视频|原创|独家|自拍)\]\s*", "", t)
    return t.strip()


class Spider(BaseSpider):
    def __init__(self):
        self.base = SITE
        self.extend = ""
        self._nav = None
        self._nav_ts = 0

    # ------------------------------------------------------------------ 基础
    def getName(self):
        return "红果成人短剧"

    def getDependence(self):
        return []

    def init(self, extend=""):
        self.extend = extend or ""
        try:
            ext = json.loads(self.extend) if self.extend.strip().startswith("{") else {}
        except Exception:
            ext = {}
        base = (ext.get("base") or SITE).strip()
        if base and not base.startswith("http"):
            base = "https://" + base
        self.base = base.rstrip("/")
        return None

    def isVideoFormat(self, url):
        return bool(url and re.search(r"\.(m3u8|mp4|flv)(\?|$)", url, re.I))

    def manualVideoCheck(self):
        return False

    def _get(self, url, timeout=20, referer=None):
        headers = {
            "User-Agent": UA,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Accept-Encoding": "identity",
        }
        if referer:
            headers["Referer"] = referer
        last = ""
        for i in range(4):
            try:
                req = urllib.request.Request(url, headers=headers)
                ctx = ssl.create_default_context()
                ctx.check_hostname = False
                ctx.verify_mode = ssl.CERT_NONE
                with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
                    raw = r.read()
                txt = raw.decode("utf-8", "ignore")
                if txt.strip():
                    return txt
                last = ""
            except Exception as e:
                last = str(e)
                # 429 / 频率限制 -> 退避重试
                if "429" in last or "Too Many" in last:
                    time.sleep(2.0 * (i + 1))
                else:
                    time.sleep(0.8 * (i + 1))
        return ""

    def _abs(self, u):
        if not u:
            return ""
        u = html.unescape(u.strip())
        if u.startswith("//"):
            return "https:" + u
        if u.startswith("http"):
            return u
        if u.startswith("/"):
            return self.base + u
        return self.base + "/" + u.lstrip("./")

    # ------------------------------------------------------------------ 解析
    def _cards(self, h):
        out = []
        seen = set()
        items = CARD_RE.findall(h) or CARD_RE2.findall(h)
        for href, body in items:
            m = ID_RE.search(href)
            if not m:
                continue
            vid = m.group(1)
            if vid in seen:
                continue
            seen.add(vid)
            im = IMG_RE.search(body)
            pm = P_RE.search(body)
            title = _clean_title(pm.group(1)) if pm else ""
            pic = self._abs(im.group(1)) if im else ""
            if not title:
                title = vid
            out.append({
                "vod_id": vid,
                "vod_name": title,
                "vod_pic": pic,
                "vod_remarks": "",
            })
        return out

    def _pagecount(self, h):
        nums = [int(x) for x in PAGE_RE.findall(h)]
        if nums:
            return max(nums)
        m = re.search(r"title='Last' href='[^']*/(\d+)\.html'", h)
        if m:
            return int(m.group(1))
        return 1

    def _nav_cats(self, force=False):
        now = time.time()
        if self._nav and not force and now - self._nav_ts < 900:
            return self._nav
        cats = []
        h = self._get(self.base + "/")
        if h:
            for cid, name in re.findall(r'href="/type/id/(\d+)\.html"[^>]*title="([^"]*)"', h):
                cats.append({"type_id": "type:%s" % cid, "type_name": _txt(name)})
        if not cats:
            cats = [{"type_id": "type:%s" % cid, "type_name": name} for cid, name in CATS]
        self._nav = cats
        self._nav_ts = now
        return cats

    # ------------------------------------------------------------------ 首页
    def homeContent(self, filter=False):
        classes = [{"type_id": "home", "type_name": "🔥 首页最新"}]
        for c in self._nav_cats():
            classes.append(c)
        for t in TAGS:
            classes.append({"type_id": "tag:%s" % t, "type_name": "🏷 " + t})
        videos = []
        h = self._get(self.base + "/")
        if h:
            videos = self._cards(h)
        return {"class": classes, "filters": {}, "list": videos}

    def homeVideoContent(self):
        h = self._get(self.base + "/")
        return {"list": self._cards(h) if h else []}

    # ------------------------------------------------------------------ 分类
    def categoryContent(self, tid, pg, filter=False, extend=""):
        page = int(pg or 1)
        tid = str(tid or "")
        if tid == "home":
            h = self._get(self.base + "/")
            return {"list": self._cards(h) if h else [], "page": 1, "pagecount": 1,
                    "limit": 40, "total": 40}
        if tid.startswith("tag:"):
            word = tid[4:]
            q = urllib.parse.quote(word)
            if page <= 1:
                url = "%s/hunt/%s.html" % (self.base, q)
            else:
                url = "%s/hunt/%s/h/%d.html" % (self.base, q, page)
        else:
            cid = tid.split(":", 1)[1] if ":" in tid else tid
            url = "%s/type/id/%s/%d.html" % (self.base, cid, page)
        h = self._get(url)
        vlist = self._cards(h) if h else []
        pc = self._pagecount(h) if h else page
        if pc < page:
            pc = page
        return {"list": vlist, "page": page, "pagecount": pc,
                "limit": 20, "total": pc * 20}

    # ------------------------------------------------------------------ 详情
    def detailContent(self, ids):
        vid = str(ids[0]) if ids else ""
        m = ID_RE.search(vid)
        if m:
            vid = m.group(1)
        vid = re.sub(r"\D", "", vid)
        url = "%s/display/id/%s.html" % (self.base, vid)
        h = self._get(url)
        title = ""
        pic = ""
        desc = ""
        if h:
            mt = TITLE_RE.search(h)
            if mt:
                title = _clean_title(mt.group(1))
            mp = PIC_RE.search(h)
            if mp:
                pic = self._abs(mp.group(1))
            md = META_RE.search(h)
            if md:
                desc = _txt(md.group(1)).split("站点名称")[0].strip().rstrip(",，")
        if not title:
            title = vid
        play_url = "%s/play/id/%s.html" % (self.base, vid)
        vod = {
            "vod_id": vid,
            "vod_name": title,
            "vod_pic": pic,
            "type_name": "",
            "vod_year": "",
            "vod_area": "",
            "vod_remarks": "",
            "vod_actor": "",
            "vod_director": "",
            "vod_content": desc,
            "vod_play_from": "红果",
            "vod_play_url": "正片$%s" % play_url,
        }
        return {"list": [vod]}

    # ------------------------------------------------------------------ 搜索
    def searchContent(self, key, quick=False, pg="1"):
        page = int(pg or 1)
        q = urllib.parse.quote(str(key or "").strip())
        if page <= 1:
            url = "%s/hunt/%s.html" % (self.base, q)
        else:
            url = "%s/hunt/%s/h/%d.html" % (self.base, q, page)
        h = self._get(url)
        vlist = self._cards(h) if h else []
        pc = self._pagecount(h) if h else page
        if pc < page:
            pc = page
        return {"list": vlist, "page": page, "pagecount": pc,
                "limit": 20, "total": pc * 20}

    def searchContentQuick(self, key, quick=False, pg="1"):
        return self.searchContent(key, quick, pg)

    # ------------------------------------------------------------------ 播放
    def _resolve(self, u):
        """master 列表 -> 选码率最高的一路，返回绝对地址；失败就返回原地址"""
        if not u or ".m3u8" not in u.lower():
            return u
        txt = self._get(u, timeout=15)
        if not txt or "#EXTM3U" not in txt:
            return u
        if "#EXT-X-STREAM-INF" not in txt:
            return u
        lines = [x.strip() for x in txt.splitlines() if x.strip()]
        best = None
        bw = -1
        for i, line in enumerate(lines):
            if not line.startswith("#EXT-X-STREAM-INF"):
                continue
            mb = re.search(r"BANDWIDTH=(\d+)", line)
            b = int(mb.group(1)) if mb else 0
            nxt = lines[i + 1] if i + 1 < len(lines) else ""
            if not nxt or nxt.startswith("#"):
                continue
            if b >= bw:
                bw = b
                best = urllib.parse.urljoin(u, nxt)
        return best or u

    def playerContent(self, flag, id, vipFlags=None):
        url = str(id or "")
        if "/play/id/" in url or "display/id/" in url:
            m = re.search(r"id/(\d+)\.html", url)
            vid = m.group(1) if m else url
            p = self._get("%s/play/id/%s.html" % (self.base, vid))
            mu = PLAY_RE.search(p) or PLAY_RE2.search(p)
            if mu:
                url = self._abs(mu.group(1))
        url = self._resolve(url)
        return {
            "parse": 0,
            "playUrl": "",
            "url": url,
            "header": {"User-Agent": UA},
        }


if __name__ == "__main__":
    s = Spider()
    s.init("")
    home = s.homeContent(False)
    print("分类数:", len(home["class"]))
    print("首页条数:", len(home.get("list") or []))
    if home.get("list"):
        print("首条:", home["list"][0]["vod_name"][:40], home["list"][0]["vod_pic"][:60])
    for tid in list(home["class"])[1:3] + [{"type_id": "tag:内射", "type_name": ""}]:
        r = s.categoryContent(tid["type_id"], "1")
        print("分类", tid.get("type_name") or tid["type_id"], "条数", len(r["list"]), "总页", r["pagecount"])
        time.sleep(1)
    r = s.categoryContent("type:223", "2")
    print("国产视频第2页:", len(r["list"]), "总页", r["pagecount"])
    sr = s.searchContent("学生", False, "1")
    print("搜索学生:", len(sr["list"]), "总页", sr["pagecount"])
    if sr["list"]:
        d = s.detailContent([sr["list"][0]["vod_id"]])
        vod = d["list"][0]
        print("详情:", vod["vod_name"][:36], "|", vod["vod_pic"][:60])
        pr = s.playerContent("红果", vod["vod_play_url"].split("$")[-1])
        print("播放:", pr["url"][:110])
