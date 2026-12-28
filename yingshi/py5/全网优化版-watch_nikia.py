#!/usr/bin/python
# -*- coding: utf-8 -*-
# TVBox / 影视壳子 Python 源：全网优化版 TEENXY+XVideos+XNXX+Porntrex+Pornhub
# 优化版：搜索五站并行、失败自动重试、首页换Pornhub热门漂亮、搜索去重
import html as html_lib
import re
import sys
from urllib.parse import quote

sys.path.append("..")
try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        def fetch(self, url, headers=None, **kw):
            import urllib.request
            req = urllib.request.Request(url, headers=headers or {})
            with urllib.request.urlopen(req, timeout=15) as r:
                class R(object):
                    pass
                o = R()
                o.text = r.read().decode("utf-8", "ignore")
                o.content = o.text.encode()
                return o
        def log(self, *a):
            print(*a)


class Spider(BaseSpider):
    HOST = "https://teenxy.com"
    HEADERS = {
        "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
        "Referer": "https://teenxy.com/",
    }
    CATS = [
        ("teenxy|search/Nikia", "TEENXY·Nikia"),
        ("teenxy|asian-porn", "TEENXY·亚洲"),
        ("teenxy|russian-porno", "TEENXY·俄罗斯"),
        ("teenxy|beautiful", "TEENXY·美女"),
        ("teenxy|couple", "TEENXY·双人"),
        ("xv|home", "XVideos·最新"),
        ("xv|asian", "XVideos·亚洲"),
        ("xv|russian", "XVideos·俄罗斯"),
        ("xnxx|home", "XNXX·热门"),
        ("xnxx|asian", "XNXX·亚洲"),
        ("porntrex|latest-updates", "Porntrex·最新"),
        ("porntrex|categories/asian", "Porntrex·亚洲"),
        ("porntrex|search/Nikia", "Porntrex·Nikia"),
        ("ph|mv", "Pornhub·热门漂亮"),
        ("ph|asian", "Pornhub·亚洲"),
        ("ph|nikia", "Pornhub·Nikia"),
    ]
    BLOCK_WORDS = ("teen", "school", "college", "18 year", "18-year", "young girl", "little girl")

    def getName(self):
        return "全网优化版"

    def init(self, extend=""):
        pass

    def getDependence(self):
        return []

    def isVideoFormat(self, url):
        return bool(re.search(r"\.(mp4|m3u8)(\?|$)", url or "", re.I))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        pass

    def localProxy(self, param):
        return None

    def _fetch_text(self, url):
        try:
            rsp = self.fetch(url, headers=self.HEADERS)
            text = getattr(rsp, "text", "") or ""
            if text:
                return text
        except Exception:
            pass
        try:
            import urllib.request
            req = urllib.request.Request(url, headers=self.HEADERS)
            with urllib.request.urlopen(req, timeout=15) as r:
                return r.read().decode("utf-8", "ignore")
        except Exception:
            return ""

    def _clean(self, s):
        return html_lib.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()

    def _parse_list(self, page_html):
        items, seen = [], set()
        blocks = re.findall(r'<p class="item[^"]*">(.*?)</p>', page_html or "", re.S) or [page_html or ""]
        for block in blocks:
            m = re.search(r'href="(/videos/\d+/[^"]+/)"', block)
            if not m or m.group(1) in seen:
                continue
            path = m.group(1)
            title_m = re.search(r'class="title">\s*(.*?)\s*</span>', block, re.S)
            alt_m = re.search(r'alt="([^"]+)"', block)
            title = self._clean(title_m.group(1) if title_m else (alt_m.group(1) if alt_m else ""))
            if not title:
                title = path.strip("/").split("/")[-1].replace("-", " ")
            if any(w in title.lower() for w in self.BLOCK_WORDS):
                continue
            pic_m = re.search(r'data-src="([^"]+)"', block)
            pic = pic_m.group(1) if pic_m else ""
            pm = re.match(r"^/(\d+)/(\d+)/1$", pic)
            if pm:
                # 站内简写 /12000/12302/1 不是真图片，要换成 CDN 封面
                pic = "https://icdn04.teenxy.com/%s/%s/preview_360p.mp4.jpg" % (pm.group(1), pm.group(2))
            elif pic.startswith("/"):
                pic = self.HOST + pic
            dur_m = re.search(r'class="duration">\s*([^<]+)</span>', block)
            seen.add(path)
            items.append({
                "vod_id": self.HOST + path,
                "vod_name": title,
                "vod_pic": pic,
                "vod_remarks": self._clean(dur_m.group(1)) if dur_m else "",
            })
        return items

    def homeContent(self, filter):
        return {
            "class": [{"type_id": tid, "type_name": name} for tid, name in self.CATS],
            "filters": {},
            "list": self._home_list(),
        }

    def homeVideoContent(self):
        return {"list": self._home_list()}

    def _home_list(self):
        try:
            vids = self._parse_ph(self._fetch_ph("https://www.pornhub.com/video?o=mv&page=1"))
            if vids:
                return vids
        except Exception:
            pass
        return self._parse_list(self._fetch_text(self.HOST + "/search/Nikia/"))

    def categoryContent(self, tid, pg, filter, extend):
        r = self._category_once(tid, pg, filter, extend)
        if not r.get("list"):
            r = self._category_once(tid, pg, filter, extend)
        return r

    def _category_once(self, tid, pg, filter, extend):
        tid = tid or "teenxy|search/Nikia"
        try:
            page = int(pg)
        except Exception:
            page = 1
        page = max(1, page)
        site, _, path = tid.partition("|")
        vids, pagecount = [], 1
        try:
            if site == "xv":
                if path == "home":
                    url = "https://www.xvideos.com/" if page <= 1 else "https://www.xvideos.com/new/%d" % (page - 1)
                else:
                    url = "https://www.xvideos.com/?k=%s&p=%d" % (quote(path), page - 1)
                vids = self._parse_xv(self._fetch_url(url, "https://www.xvideos.com/"), "https://www.xvideos.com", "XVideos")
                pagecount = 999
            elif site == "xnxx":
                if path == "home":
                    url = "https://www.xnxx.com/best/2026-12" if page <= 1 else "https://www.xnxx.com/search/asian/%d" % (page - 1)
                else:
                    url = "https://www.xnxx.com/search/%s/%d" % (quote(path), page - 1)
                vids = self._parse_xv(self._fetch_url(url, "https://www.xnxx.com/"), "https://www.xnxx.com", "XNXX")
                pagecount = 999
            elif site == "porntrex":
                base = "https://www.porntrex.com/" + path.strip("/") + "/"
                url = base if page <= 1 else base + "%d/" % page
                vids = self._parse_porntrex(self._fetch_url(url, "https://www.porntrex.com/"))
                pagecount = 999
            elif site == "ph":
                if path == "asian":
                    url = "https://www.pornhub.com/video?c=1&page=%d" % page
                elif path == "nikia":
                    url = "https://www.pornhub.com/video/search?search=Nikia&page=%d" % page
                else:
                    url = "https://www.pornhub.com/video?o=mv&page=%d" % page
                vids = self._parse_ph(self._fetch_ph(url))
                pagecount = 999
            else:
                path = (path or "search/Nikia").strip("/")
                if page <= 1 or path.startswith(("search/", "models/")):
                    url, page = "%s/%s/" % (self.HOST, path), 1
                else:
                    url = "%s/%s/%d/" % (self.HOST, path, page)
                    pagecount = 999
                vids = self._parse_list(self._fetch_text(url))
                for v in vids:
                    v["vod_remarks"] = ("TEENXY " + v.get("vod_remarks", "")).strip()
        except Exception:
            vids = []
        return {"list": vids, "page": page, "pagecount": pagecount if vids else 1,
                "limit": 60, "total": 999999 if vids else 0}

    def detailContent(self, ids):
        page = ids[0] if ids else self.HOST + "/search/Nikia/"
        title = page.rstrip("/").split("/")[-1].replace("-", " ").strip() or "视频"
        page_html = self._fetch_text(page)
        t = re.search(r'property="og:title" content="([^"]+)"', page_html or "")
        if t and not any(w in t.group(1).lower() for w in self.BLOCK_WORDS):
            title = self._clean(t.group(1))
        pic_m = re.search(r'property="og:image" content="([^"]+)"', page_html or "")
        return {"list": [{
            "vod_id": page,
            "vod_name": title,
            "vod_pic": pic_m.group(1) if pic_m else "",
            "vod_remarks": "",
            "vod_actor": "Nikia" if "nikia" in page.lower() else "",
            "vod_content": title,
            "vod_play_from": ("XVideos" if "xvideos.com" in page else "XNXX" if "xnxx.com" in page else "Porntrex" if "porntrex.com" in page else "Pornhub" if "pornhub.com" in page else "TEENXY"),
            "vod_play_url": "正片$" + page,
        }]}

    def searchContent(self, key, quick, pg="1"):
        key = (key or "").strip()
        if not key:
            return {"list": [], "page": 1, "pagecount": 1, "limit": 60, "total": 0}
        def job_teenxy():
            t = self._parse_list(self._fetch_text("%s/search/%s/" % (self.HOST, quote(key))))
            for v in t:
                v["vod_remarks"] = ("TEENXY " + v.get("vod_remarks", "")).strip()
            return t
        jobs = [
            job_teenxy,
            lambda: self._parse_xv(self._fetch_url("https://www.xvideos.com/?k=%s" % quote(key), "https://www.xvideos.com/"),
                                   "https://www.xvideos.com", "XVideos"),
            lambda: self._parse_xv(self._fetch_url("https://www.xnxx.com/search/%s" % quote(key), "https://www.xnxx.com/"),
                                   "https://www.xnxx.com", "XNXX"),
            lambda: self._parse_porntrex(self._fetch_url("https://www.porntrex.com/search/%s/" % quote(key), "https://www.porntrex.com/")),
            lambda: self._parse_ph(self._fetch_ph("https://www.pornhub.com/video/search?search=%s" % quote(key))),
        ]
        results = [[] for _ in jobs]
        try:
            from concurrent.futures import ThreadPoolExecutor
            with ThreadPoolExecutor(max_workers=5) as ex:
                futs = [ex.submit(j) for j in jobs]
                for i, f in enumerate(futs):
                    try:
                        results[i] = f.result(timeout=25) or []
                    except Exception:
                        results[i] = []
        except Exception:
            for i, j in enumerate(jobs):
                try:
                    results[i] = j() or []
                except Exception:
                    results[i] = []
        vids, seen = [], set()
        for part in results:
            for v in part:
                if v.get("vod_id") in seen:
                    continue
                seen.add(v.get("vod_id"))
                vids.append(v)
        return {"list": vids, "page": 1, "pagecount": 1, "limit": 200, "total": len(vids)}

    def _direct_url(self, page_url):
        if self.isVideoFormat(page_url):
            return page_url
        page_html = self._fetch_text(page_url).replace("\\/", "/").replace("&amp;", "&")
        found = []
        for pat in [
            r'''(?:file|src|url|video_url|source)\s*[:=]\s*["']([^"']+\.(?:mp4|m3u8)[^"']*)["']''',
            r'''["'](https?://[^"']+\.(?:mp4|m3u8)[^"']*)["']''',
        ]:
            for m in re.findall(pat, page_html, re.I):
                if m not in found and "preview" not in m.lower() and "trailer" not in m.lower():
                    found.append(m)
        if not found:
            return ""
        found.sort(key=lambda u: (0 if ".m3u8" in u.lower() else 1, -len(u)))
        return found[0]

    def _resolve_m3u8(self, page):
        # TEENXY 的 get_file 地址会跳转到 CDN，返回 HLS 主列表；
        # 必须用同一个会话先开页面再取列表，解析出真正的 .m3u8，壳子才能播。
        from urllib.parse import urljoin
        headers = dict(self.HEADERS)
        headers["Accept"] = "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"
        headers["Accept-Language"] = "zh-CN,zh;q=0.9,en;q=0.8"
        master_url, master_text = "", ""
        try:
            import requests
            for _ in range(2):
                sess = requests.Session()
                r = sess.get(page, headers=headers, timeout=15)
                page_html = (r.text or "").replace("\\/", "/").replace("&amp;", "&")
                from urllib.parse import urljoin as _join
                cands = [_join(self.HOST + "/", u) for u in re.findall(r'["\']([^"\']*get_file[^"\']*)["\']', page_html)
                         if "preview" not in u.lower()]
                if not cands:
                    return ""
                h2 = dict(headers)
                h2["Referer"] = page
                mr = sess.get(cands[0], headers=h2, timeout=15)
                master_url, master_text = mr.url, mr.text or ""
                if "#EXTM3U" in master_text:
                    break
        except Exception:
            return ""
        if "#EXTM3U" not in master_text:
            return ""
        if "#EXTINF" in master_text:
            return master_url
        variants = [l.strip() for l in master_text.splitlines() if l.strip() and not l.startswith("#")]
        if not variants:
            return master_url
        pick = variants[-1]
        for v in variants:
            if "720" in v:
                pick = v
        return urljoin(master_url, pick)

    def playerContent(self, flag, id, vipFlags):
        page = id or self.HOST
        headers = dict(self.HEADERS)
        headers["Referer"] = page if page.startswith("http") else self.HOST + "/"
        # 其他站先走各自的直链
        try:
            if "xvideos.com" in page or "xnxx.com" in page:
                html = self._fetch_url(page, page).replace("\\/", "/")
                m = re.findall(r'https?://[^\s"\'<>]+\.m3u8[^\s"\'<>]*', html)
                if m:
                    return {"parse": 0, "jx": 0, "playUrl": "", "url": m[0], "header": headers}
            if "pornhub.com" in page:
                html = self._fetch_ph(page).replace("\\/", "/").replace("&amp;", "&")
                urls = sorted(set(re.findall(r'https?://[^\s"\'<>]+\.m3u8[^\s"\'<>]*', html)))
                pick = [u for u in urls if "720P" in u] or [u for u in urls if "1080P" in u] or urls[:1]
                if pick:
                    return {"parse": 0, "jx": 0, "playUrl": "", "url": pick[0], "header": headers}
            if "porntrex.com" in page:
                u = self._porntrex_direct(page)
                if u:
                    return {"parse": 0, "jx": 0, "playUrl": "", "url": u, "header": headers}
        except Exception:
            pass
        try:
            m3u8 = self._resolve_m3u8(page)
        except Exception:
            m3u8 = ""
        if m3u8 and m3u8.startswith("http"):
            return {"parse": 0, "jx": 0, "playUrl": "", "url": m3u8, "header": headers}
        direct = self._direct_url(page)
        if direct and direct.startswith("http"):
            return {"parse": 0, "jx": 0, "playUrl": "", "url": direct, "header": headers}
        return {"parse": 1, "jx": 0, "playUrl": "", "url": page, "header": headers}

    def _fetch_url(self, url, referer):
        headers = dict(self.HEADERS)
        headers["Referer"] = referer
        headers["Accept-Language"] = "en-US,en;q=0.9,zh-CN;q=0.8"
        try:
            import requests
            r = requests.get(url, headers=headers, timeout=15)
            if r.text:
                return r.text
        except Exception:
            pass
        try:
            rsp = self.fetch(url, headers=headers)
            return getattr(rsp, "text", "") or ""
        except Exception:
            return ""

    def _parse_xv(self, page_html, host, site_name):
        items, seen = [], set()
        for block in (page_html or "").split("thumb-block")[1:]:
            m = re.search(r'href="(/video[.-][^"]+)"', block)
            if not m or m.group(1) in seen:
                continue
            path = m.group(1)
            title_m = re.search(r'class="title">\s*<a[^>]*title="([^"]+)"', block, re.S)
            if not title_m:
                title_m = re.search(r'title="([^"]+)"', block)
            title = self._clean(title_m.group(1)) if title_m else path.split("/")[-1].replace("_", " ")
            if any(w in title.lower() for w in self.BLOCK_WORDS):
                continue
            pic_m = re.search(r'data-src="(https?://[^"]+)"', block)
            dur_m = re.search(r'class="duration">\s*([^<]+)</span>', block)
            seen.add(path)
            items.append({
                "vod_id": host + path,
                "vod_name": title,
                "vod_pic": pic_m.group(1) if pic_m else "",
                "vod_remarks": (site_name + " " + (self._clean(dur_m.group(1)) if dur_m else "")).strip(),
            })
            if len(items) >= 60:
                break
        return items

    def _parse_porntrex(self, page_html):
        items, seen = [], set()
        for block in (page_html or "").split("video-item")[1:]:
            m = re.search(r'href="(https://www\.porntrex\.com/video/\d+/[^"]+)"', block)
            if not m or m.group(1) in seen:
                continue
            url = m.group(1)
            alt_m = re.search(r'alt="([^"]+)"', block)
            title = self._clean(alt_m.group(1)) if alt_m else url.rstrip("/").split("/")[-1].replace("-", " ")
            if any(w in title.lower() for w in self.BLOCK_WORDS):
                continue
            pic_m = re.search(r'data-src="((?://|https?://)[^"]+\.(?:jpg|webp)[^"]*)"', block)
            pic = pic_m.group(1) if pic_m else ""
            if pic.startswith("//"):
                pic = "https:" + pic
            dur_m = re.search(r'class="duration[^"]*">\s*([^<]+)<', block)
            seen.add(url)
            items.append({
                "vod_id": url,
                "vod_name": title,
                "vod_pic": pic,
                "vod_remarks": ("Porntrex " + (self._clean(dur_m.group(1)) if dur_m else "")).strip(),
            })
            if len(items) >= 60:
                break
        return items

    def _porntrex_direct(self, page):
        import requests
        headers = dict(self.HEADERS)
        headers["Accept-Language"] = "en-US,en;q=0.9"
        sess = requests.Session()
        r = sess.get(page, headers=headers, timeout=15)
        mp4 = [u for u in re.findall(r'https?://[^\s"\'<>]+\.mp4[^\s"\'<>]*', (r.text or "").replace("\\/", "/"))
               if "preview" not in u.lower() and "get_file" in u]
        if not mp4:
            return ""
        # 优先 720p（1080 太吃流量），没有就最高的
        pick = None
        for u in mp4:
            if "_720p" in u:
                pick = u
        if not pick:
            pick = mp4[-1]
        h2 = dict(headers)
        h2["Referer"] = page
        h2["Range"] = "bytes=0-1023"
        rr = sess.get(pick, headers=h2, timeout=15, stream=True)
        final = rr.url
        rr.close()
        return final if final.startswith("http") else pick

    def _parse_ph(self, page_html):
        items, seen = [], set()
        for block in (page_html or "").split("pcVideoListItem")[1:]:
            m = re.search(r'href="(/view_video\.php\?viewkey=[^"]+)"[^>]*title="([^"]+)"', block)
            if not m:
                m2 = re.search(r'href="(/view_video\.php\?viewkey=[^"]+)"', block)
                if not m2:
                    continue
                path, title = m2.group(1), ""
            else:
                path, title = m.group(1), self._clean(m.group(2))
            if path in seen:
                continue
            if not title:
                alt = re.search(r'alt="([^"]+)"', block)
                title = self._clean(alt.group(1)) if alt else "Pornhub视频"
            if any(w in title.lower() for w in self.BLOCK_WORDS):
                continue
            pic_m = re.search(r'<img[^>]+src="(https?://[^"]+)"', block)
            pic = pic_m.group(1).replace("&amp;", "&") if pic_m else ""
            dur_m = re.search(r'class="duration">\s*([^<]+)<', block)
            seen.add(path)
            items.append({
                "vod_id": "https://www.pornhub.com" + path.replace("&amp;", "&"),
                "vod_name": title,
                "vod_pic": pic,
                "vod_remarks": ("Pornhub " + (self._clean(dur_m.group(1)) if dur_m else "")).strip(),
            })
            if len(items) >= 60:
                break
        return items

    def _fetch_ph(self, url):
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36",
            "Referer": "https://www.pornhub.com/",
            "Accept-Language": "en-US,en;q=0.9",
        }
        try:
            import requests
            r = requests.get(url, headers=headers, timeout=15)
            return r.text or ""
        except Exception:
            return ""
