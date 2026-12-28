# -*- coding: utf-8 -*-
# TVBox py 插件：人妻AIAV（xn--pss0g.cqznm.top/nm）
# 全站 5 个主分类 + 247 个站内标签 + 首页最新 + 正在热播，分类名全中文
# 详情页源码里直接带 m3u8 直链，直连播放，不经过任何解析器
# 用法：TVBox -> 配置中心 -> 加一条 type=3 的源 -> api 指向本文件
# 换域名不用改代码：配置里 ext 填 {"base":"https://新域名","dir":"/nm"}

import sys
import json
import re
import time
import ssl
import urllib.parse
import urllib.request

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass

SITE = "https://xn--pss0g.cqznm.top"
DIR = "/nm"
UA = ("Mozilla/5.0 (Linux; Android 12; Pixel 6) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36")

# ---------------- 全站分类（站点导航里的 5 个主分类，数字是站内分类 ID） ----------------
CATS = [
    ("3129263666", "国产自拍"),
    ("2821284755", "AI短剧"),
    ("4162332222", "日本无码"),
    ("139189821", "欧美"),
    ("1480237288", "主播"),
]

# 站内标签（247 个，全部实测有片，走 /subject/<词>/<页>）
TAGS = [
    "AI短剧", "短剧", "现代", "都市", "中出", "熟女",
    "无套", "欧美", "美臀", "艺术", "情色", "AV女优",
    "素人", "美腿", "口交", "大男主", "人妻", "巨乳",
    "后宫", "乱伦", "口内射精", "白虎", "苗条", "古风",
    "绿帽", "手交", "女同", "美乳", "69", "奇幻",
    "舔阴", "职场", "男同", "脑洞", "甜宠", "震动棒",
    "大女主", "痴女", "无码", "自慰", "系统", "校园",
    "玩具", "FC2", "日本Uncensored", "逆袭", "穿越", "剃毛",
    "乳交", "母子", "深喉", "玄幻", "年下", "白虎·剃毛",
    "sm", "虐恋", "ntr", "辣妹", "犯罪", "超能力",
    "仙侠", "乡村", "权谋", "骑乘", "霸总", "原创视频",
    "游戏", "武侠", "灵异", "科幻", "娱乐圈", "萝莉",
    "金发", "同事", "乱交", "微乳", "修仙", "白虎・剃毛",
    "豪门", "重生", "颜射", "OL", "悬疑", "姐弟",
    "自拍", "后入", "红发", "角色扮演", "蕾丝", "互舔",
    "同学", "制服", "情侣", "医院", "性转", "末日",
    "振动棒", "明星", "潮吹", "女上位", "荒岛", "浴衣・和服",
    "网红", "宫廷", "激情", "高潮", "兄妹", "泳装",
    "吞精", "癖好恋物", "接吻", "扩阴器", "高清", "艺术情色",
    "指交", "围裙", "捆绑", "窥阴器", "传教士", "公媳",
    "生插·生奸", "丝袜", "磨豆腐", "互相爱抚", "亲吻", "冒险",
    "民国", "萌宅", "按摩", "润滑液", "骑乘位", "父女",
    "叔嫂", "浴衣·和服", "异界", "户外", "复仇", "丰满",
    "主观视角", "护士", "搭讪", "内射", "恐怖", "初里",
    "厨房", "女女", "性感内衣", "手指插入", "浴衣和服", "淋浴",
    "直播", "眼镜", "赘婿", "侧入", "女教师", "情趣内衣",
    "清纯", "足交", "御姐", "温柔", "街访", "沙发",
    "3P", "丧尸", "初无码", "泳池", "剪刀式", "女仆",
    "癖好", "肛门", "野外露出", "长发", "黑丝", "SM",
    "剃光阴部", "口爆", "师生", "搞笑", "模特系", "爱抚",
    "磨镜", "精选・合集", "肛交", "颜面骑乘", "和服", "指奸",
    "浴室", "浴缸", "浴衣", "私拍", "蕾丝内衣", "棕发",
    "69式", "互摸", "卧室", "外国人", "性感", "浓密阴毛",
    "浪漫", "温柔性爱", "男女", "白虎剃毛", "精油", "美足",
    "蒙眼", "高跟", "激情缠绵", "精油按摩", "纹身", "蕾丝边",
    "酒店", "高挑", "足部按摩", "酒吧", "黑人", "丝质内衣",
    "互磨", "健身房", "内衣", "办公室", "双飞", "口内发射",
    "外射", "女学生", "奴隶", "学校泳装", "射精", "性爱",
    "放尿", "晨间", "热吻", "自拍做爱", "自拍性爱", "日本",
    "洋物", "温柔爱抚", "湿润阴部", "百合", "纤细", "美胸",
    "调情", "野外", "野战", "恋物癖", "教室", "缠绵",
    "阴舔",
]

CARD_SPLIT = '<a class="card" href="'
SHIPIN_RE = re.compile(r'shipin/(\d+)\.htm', re.I)
PLAY_RE = re.compile(r'<video[^>]*?data-src="([^"]+)"', re.I)
PLAY_RE2 = re.compile(r'(?:data-src|data-url|"url"\s*:)\s*[=:]\s*"(https?://[^"]+?\.(?:m3u8|mp4)[^"]*)"', re.I)
PGINFO_RE = re.compile(r'第\s*(\d+)\s*/\s*(\d+)\s*页\s*·\s*共\s*(\d+)\s*部')
TAG_RE = re.compile(r'<span class="tag">([^<]*)</span>', re.I)
TITLE_TAG_RE = re.compile(r'<title>([^<]*)</title>', re.I)


def _txt(s):
    if not s:
        return ""
    s = re.sub(r"<[^>]+>", "", s)
    s = s.replace("&nbsp;", " ").replace("&amp;", "&").replace("&quot;", '"')
    s = s.replace("&lt;", "<").replace("&gt;", ">").replace("&#39;", "'")
    return re.sub(r"\s+", " ", s).strip()


class Spider(BaseSpider):
    def __init__(self):
        self.base = SITE
        self.dir = DIR
        self.extend = ""
        self._nav_cache = None
        self._nav_ts = 0

    # ------------------------------------------------------------------ 基础
    def getName(self):
        return "人妻AIAV"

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
        d = (ext.get("dir") or DIR).strip()
        if d and not d.startswith("/"):
            d = "/" + d
        self.dir = d.rstrip("/") or DIR
        return None

    def _get(self, url, timeout=15, referer=None):
        headers = {
            "User-Agent": UA,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Accept-Encoding": "identity",
        }
        if referer:
            headers["Referer"] = referer
        for i in range(3):
            try:
                req = urllib.request.Request(url, headers=headers)
                ctx = ssl.create_default_context()
                ctx.check_hostname = False
                ctx.verify_mode = ssl.CERT_NONE
                with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
                    raw = r.read()
                for enc in ("utf-8", "gbk", "gb18030"):
                    try:
                        return raw.decode(enc)
                    except Exception:
                        continue
                return raw.decode("utf-8", "ignore")
            except Exception:
                if i == 2:
                    return ""
                time.sleep(0.6 * (i + 1))
        return ""

    def _abs(self, u):
        u = (u or "").strip()
        if not u:
            return ""
        if u.startswith("//"):
            return "https:" + u
        if u.startswith("http"):
            return u
        if u.startswith("/"):
            return self.base + u
        return self.base + self.dir + "/" + u

    # ------------------------------------------------------------ 列表解析
    def _parse_cards(self, html):
        out = []
        if not html:
            return out
        parts = html.split(CARD_SPLIT)[1:]
        for p in parts:
            chunk = p.split("</a>")[0]
            m = SHIPIN_RE.search(chunk)
            if not m:
                continue
            vid = m.group(1)
            tattr = re.search(r'title="([^"]*)"', chunk)
            img = re.search(r'<img src="([^"]+)"', chunk)
            tt = re.search(r'<div class="tt">([\s\S]*?)</div>', chunk)
            tag = TAG_RE.search(chunk)
            mtt = re.search(r'<span class="mt-t">([^<]*)</span>', chunk)
            name = _txt(tattr.group(1)) if tattr else ""
            if not name and tt:
                name = _txt(tt.group(1))
            if not name:
                continue
            row = {
                "vod_id": vid,
                "vod_name": name,
                "vod_pic": self._abs(img.group(1)) if img else "",
                "vod_remarks": _txt(tag.group(1)) if tag else "",
            }
            if mtt:
                row["vod_tag"] = _txt(mtt.group(1))
            out.append(row)
            if len(out) >= 60:
                break
        return out

    def _pageinfo(self, html):
        m = PGINFO_RE.search(html or "")
        if m:
            return int(m.group(1)), int(m.group(2)), int(m.group(3))
        return 1, 1, len(self._parse_cards(html))

    # ------------------------------------------------------------ 首页
    def _nav_cats(self):
        now = time.time()
        if self._nav_cache and now - self._nav_ts < 600:
            return self._nav_cache
        cats = []
        h = self._get(self.base + self.dir + "/")
        if h:
            nav = re.search(r'<nav class="nav">([\s\S]*?)</nav>', h)
            if nav:
                for cid, name in re.findall(
                        r'href="' + re.escape(self.dir) + r'/vodtype/(\d+)\.htm"[^>]*>([^<]+)</a>',
                        nav.group(1)):
                    name = _txt(name)
                    if name and (cid, name) not in cats:
                        cats.append((cid, name))
        if not cats:
            cats = list(CATS)
        self._nav_cache = cats
        self._nav_ts = now
        return cats

    def _home_parts(self, html):
        hot_html, day_html = "", ""
        m = re.search(r'<section class="sec zq-hotsec">([\s\S]*?)</section>', html or "")
        if m:
            hot_html = m.group(1)
        d = re.search(r'<div class="tl-line">([\s\S]*?)(?:</main>|<footer)', html or "")
        if d:
            day_html = d.group(1)
        return hot_html, day_html

    def homeContent(self, filter=False):
        classes = [
            {"type_id": "home", "type_name": "🔥 首页最新"},
            {"type_id": "hot", "type_name": "🔥 正在热播"},
        ]
        for cid, name in self._nav_cats():
            classes.append({"type_id": "cat_" + cid, "type_name": name})
        for t in TAGS:
            classes.append({"type_id": "tag_" + t, "type_name": t})
        result = {"class": classes}
        html = self._get(self.base + self.dir + "/")
        if html:
            hot_html, day_html = self._home_parts(html)
            vlist = self._parse_cards(day_html) if day_html else self._parse_cards(html)
            if not vlist:
                vlist = self._parse_cards(hot_html)
            result["list"] = vlist
        return result

    def homeVideoContent(self):
        html = self._get(self.base + self.dir + "/")
        hot_html, day_html = self._home_parts(html)
        vlist = self._parse_cards(day_html) if day_html else self._parse_cards(html)
        return {"list": vlist}

    # ------------------------------------------------------------ 分类
    def categoryContent(self, tid, pg, filter=False, extend=""):
        try:
            page = int(pg)
        except Exception:
            page = 1
        tid = (tid or "").strip()
        url = ""
        if tid == "home":
            if page > 1:
                return {"list": [], "page": page, "pagecount": page, "limit": 60, "total": 0}
            return self.categoryContent("home_first", page, filter, extend)
        if tid == "home_first":
            html = self._get(self.base + self.dir + "/")
            hot_html, day_html = self._home_parts(html)
            vlist = self._parse_cards(day_html) if day_html else self._parse_cards(html)
            return {"list": vlist, "page": 1, "pagecount": 1, "limit": len(vlist) or 60,
                    "total": len(vlist)}
        if tid == "hot":
            html = self._get(self.base + self.dir + "/")
            hot_html, day_html = self._home_parts(html)
            vlist = self._parse_cards(hot_html) if hot_html else self._parse_cards(html)
            return {"list": vlist, "page": 1, "pagecount": 1, "limit": len(vlist) or 60,
                    "total": len(vlist)}
        if tid.startswith("cat_"):
            cid = tid[4:]
            if page <= 1:
                url = "%s%s/vodtype/%s.htm" % (self.base, self.dir, cid)
            else:
                url = "%s%s/vodtype/%s_%d.htm" % (self.base, self.dir, cid, page)
        elif tid.startswith("tag_"):
            word = tid[4:]
            q = urllib.parse.quote(word, safe="")
            if page <= 1:
                url = "%s%s/subject/%s" % (self.base, self.dir, q)
            else:
                url = "%s%s/subject/%s/%d" % (self.base, self.dir, q, page)
        else:
            return {"list": [], "page": page, "pagecount": page, "limit": 60, "total": 0}

        html = self._get(url)
        vlist = self._parse_cards(html)
        cur, total_pg, total = self._pageinfo(html)
        if total_pg <= 1 and vlist:
            total_pg = cur
        return {
            "list": vlist,
            "page": page,
            "pagecount": max(total_pg, page),
            "limit": len(vlist) or 60,
            "total": total or len(vlist),
        }

    # ------------------------------------------------------------ 详情
    def detailContent(self, ids):
        vid = ids[0] if isinstance(ids, (list, tuple)) else str(ids)
        vid = str(vid).split(",")[0].strip()
        url = "%s%s/shipin/%s.htm" % (self.base, self.dir, vid)
        html = self._get(url)
        if not html:
            return {"list": []}

        title = ""
        ep_tail = ""
        m = re.search(r'<h1>([\s\S]*?)</h1>', html)
        if m:
            raw = m.group(1)
            sm = re.search(r"<small[^>]*>([\s\S]*?)</small>", raw)
            if sm:
                ep_tail = _txt(sm.group(1))
            raw = re.sub(r"<small[^>]*>[\s\S]*?</small>", "", raw)
            title = _txt(raw)
        if not title:
            m = re.search(r'og:title" content="([^"]*)"', html)
            if m:
                title = _txt(m.group(1)).split(" - ")[0]
        if not title:
            m = TITLE_TAG_RE.search(html)
            title = _txt(m.group(1)).split(" - ")[0] if m else vid

        pic = ""
        m = re.search(r'<div class="info-pic"><img[^>]*src="([^"]+)"', html)
        if not m:
            m = re.search(r'og:image" content="([^"]+)"', html)
        if m:
            pic = self._abs(m.group(1))

        cate, status, year, area, lang, upd = "", "", "", "", "", ""
        m = re.search(r'<div class="meta">([\s\S]*?)</div>', html)
        if m:
            block = m.group(1)
            mt = re.search(r'<a class="meta-t"[^>]*>([^<]*)</a>', block)
            if mt:
                cate = _txt(mt.group(1))
            spans = [_txt(x) for x in re.findall(r'<span>([^<]*)</span>', block)]
            spans = [x for x in spans if x]
            if spans:
                status = spans[0]
            for s in spans[1:]:
                if re.match(r"^\d{4}$", s) and not year:
                    year = s
                elif re.search(r"更新|小时|天前|昨天|刚刚|前$", s):
                    upd = s
                elif re.search(r"语|普通话|粤语|日语|英语", s) and not lang:
                    lang = s
                elif not area:
                    area = s

        blurb = ""
        m = re.search(r'<p class="blurb"[^>]*>([\s\S]*?)</p>', html)
        if m:
            blurb = _txt(m.group(1))

        chips = []
        for c in re.findall(r'<a class="chip"[^>]*>([^<]*)</a>', html):
            c = _txt(c)
            if c and c not in chips:
                chips.append(c)

        play = ""
        m = PLAY_RE.search(html) or PLAY_RE2.search(html)
        if m:
            play = self._abs(m.group(1))

        info = []
        if cate:
            info.append("分类：" + cate)
        if status:
            info.append("状态：" + status)
        if year:
            info.append("年份：" + year)
        if area:
            info.append("地区：" + area)
        if lang:
            info.append("语言：" + lang)
        if ep_tail and ep_tail not in status:
            info.append("本集：" + ep_tail)
        if chips:
            info.append("标签：" + " / ".join(chips))
        if upd:
            info.append("更新：" + upd)
        content = ("\n".join(info) + "\n\n" + blurb).strip() if (info or blurb) else title

        vod = {
            "vod_id": vid,
            "vod_name": title,
            "vod_pic": pic,
            "vod_year": year,
            "vod_area": area,
            "vod_lang": lang,
            "vod_remarks": status,
            "type_name": cate,
            "vod_content": content,
            "vod_play_from": "直连m3u8",
            "vod_play_url": ("正片$" + play) if play else "",
        }
        return {"list": [vod]}

    # ------------------------------------------------------------ 搜索
    def searchContent(self, key, quick=False, pg="1"):
        try:
            page = int(pg)
        except Exception:
            page = 1
        q = urllib.parse.quote((key or "").strip(), safe="")
        url = "%s%s/q?wd=%s" % (self.base, self.dir, q)
        if page > 1:
            url += "&page=%d" % page
        html = self._get(url)
        vlist = self._parse_cards(html)
        cur, total_pg, total = self._pageinfo(html)
        return {
            "list": vlist,
            "page": page,
            "pagecount": max(total_pg, page) if vlist else page,
            "limit": len(vlist) or 60,
            "total": total or len(vlist),
        }

    # ------------------------------------------------------------ 播放
    def playerContent(self, flag, id, vipFlags=None):
        u = self._abs(id)
        header = {"User-Agent": UA, "Referer": self.base + "/"}
        return {
            "parse": 0,
            "playUrl": "",
            "url": u,
            "header": header,
            "jia": True,
        }

    def isVideoFormat(self, url):
        return bool(url and re.search(r"\.(m3u8|mp4|flv|mkv)(\?|$)", url, re.I))

    def manualVideoCheck(self):
        return False

    def localProxy(self, param):
        return [200, "text/plain", "", ""]

    def destroy(self):
        return "ok"


if __name__ == "__main__":
    s = Spider()
    s.init("")
    hc = s.homeContent(False)
    print("分类数:", len(hc.get("class", [])))
    print("首页条数:", len(hc.get("list", [])))
    if hc.get("list"):
        print("首页首条:", hc["list"][0]["vod_name"], hc["list"][0]["vod_id"])
    c1 = s.categoryContent("cat_2821284755", "1", False, "")
    print("AI短剧第1页:", len(c1["list"]), "总页:", c1["pagecount"], "总数:", c1["total"])
    c2 = s.categoryContent("cat_2821284755", "2", False, "")
    print("AI短剧第2页:", len(c2["list"]))
    c3 = s.categoryContent("tag_巨乳", "1", False, "")
    print("标签巨乳:", len(c3["list"]), c3["pagecount"])
    sc = s.searchContent("学生", False, "1")
    print("搜索学生:", len(sc["list"]), "页数", sc["pagecount"])
    if c1["list"]:
        d = s.detailContent([c1["list"][0]["vod_id"]])
        v = d["list"][0]
        print("详情:", v["vod_name"][:30], "|", v["vod_play_url"][:70])
        p = s.playerContent("", v["vod_play_url"].split("$")[-1], None)
        print("播放:", p["url"][:70], "| parse", p["parse"])
