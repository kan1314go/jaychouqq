import base64
import html as html_lib
import json
import re
import sys
from urllib.parse import quote, unquote, urljoin, urlparse
try:
    sys.path.append('..')
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass
try:
    import requests
except Exception:
    requests = None
HOST = 'https://xn--r20a.xyzxsp.asia'
UA = 'Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36'
CATEGORIES = [('921', '国产情色'), ('922', '主播直播'), ('923', '日本无码'), ('924', '日本有码'), ('925', '中文字幕'), ('926', '强奸乱伦'), ('927', '巨乳美乳'), ('928', '制服诱惑'), ('929', '熟女人妻'), ('931', '精品传媒'), ('932', '动漫精品'), ('933', '欧美情色'), ('2212', '网曝事件'), ('1119', '三级伦理')]
BLOCK_MARKERS = ('robot_verify', 'slg-box', 'slg-title', 'waf-ce.chaitin', 'Just a moment', 'cf-challenge', 'Attention Required!')
def _diag(msg):
    return [{'vod_id': 'diag', 'vod_name': '站点暂时无法访问: ' + str(msg)[:60], 'vod_pic': '', 'vod_remarks': '稍后重试'}]
def _diag_detail():
    return {'list': [{'vod_id': 'diag', 'vod_name': '站点暂时无法访问', 'vod_pic': '', 'vod_remarks': '稍后重试', 'vod_content': '该站启用雷池 WAF 安全检测，源内会自动完成 robot_verify 验证；若仍失败，可在浏览器打开站点完成验证后将 Cookie 通过 extend 的 cookie 字段传入，也可通过 extend 的 host 更换镜像域名、channel 设置渠道参数。', 'vod_play_from': '提示', 'vod_play_url': '稍后重试$diag'}]}
def _clean(text):
    return re.sub(r'\s+', ' ', html_lib.unescape(re.sub(r'<[^>]+>', ' ', str(text or '')))).strip()
def _safe_name(value):
    return str(value or '').replace('#', '＃').replace('$', '＄').strip()
def _unescape_url(value):
    return html_lib.unescape(str(value or '')).replace('\\/', '/').replace('\\u0026', '&').strip()
class Spider(BaseSpider):
    def __init__(self):
        self.ext = {}
        self.host = HOST
        self.cookie = ''
        self.channel = '8ctzjm53i'
        self._verified = False
        self._session = None
    def getName(self):
        return '泄欲中心'
    def init(self, extend=''):
        self.ext = {}
        if isinstance(extend, dict):
            self.ext = extend
        elif isinstance(extend, str) and extend.strip().startswith('{'):
            try:
                self.ext = json.loads(extend)
            except Exception:
                self.ext = {}
        self.host = str(self.ext.get('host') or HOST).rstrip('/')
        self.cookie = str(self.ext.get('cookie') or '')
        self.channel = str(self.ext.get('channel') or '8ctzjm53i')
        self._verified = False
        self._session = None
    def _headers(self, referer=''):
        headers = {'User-Agent': UA, 'Accept': 'text/html,application/xhtml+xml,application/json,*/*', 'Accept-Language': 'zh-CN,zh;q=0.9'}
        headers['Referer'] = referer or (getattr(self, 'host', HOST) + '/')
        if getattr(self, 'cookie', ''):
            headers['Cookie'] = self.cookie
        return headers
    def _get_session(self):
        if requests is None:
            return None
        if getattr(self, '_session', None) is None:
            self._session = requests.Session()
            self._session.headers.update(self._headers())
        return self._session
    def _url(self, path):
        if str(path).startswith(('http://', 'https://')):
            url = str(path)
        else:
            url = urljoin(getattr(self, 'host', HOST) + '/', str(path or '/').lstrip('/'))
        channel = getattr(self, 'channel', '')
        if channel and 'channel=' not in url and getattr(self, 'host', HOST) in url and 'vod-' not in url:
            url += ('&' if '?' in url else '?') + 'channel=' + quote(channel)
        return url
    def _decode(self, response):
        raw = response.content or b''
        charset = ''
        match = re.search(rb'charset=["\']?([A-Za-z0-9\-_]+)', raw[:2048], re.I)
        if match:
            charset = match.group(1).decode('ascii', 'ignore')
        try:
            return raw.decode(charset or 'utf-8')
        except Exception:
            return raw.decode('gb18030', 'ignore')
    def _is_waf_page(self, text):
        return any(marker in (text or '') for marker in BLOCK_MARKERS)
    def _verify(self, source=''):
        session = self._get_session()
        if session is None:
            return False
        for attempt in range(3):
            try:
                response = session.post(getattr(self, 'host', HOST) + '/ajax.php?action=robot_verify', data={'source': source}, headers=self._headers(), timeout=20)
                if self._decode(response).strip() == 'ok':
                    self._verified = True
                    return True
            except Exception:
                continue
        self._verified = False
        return False
    def _raw_get(self, url):
        session = self._get_session()
        if session is None:
            return ''
        response = session.get(url, headers=self._headers(), timeout=20)
        if response.status_code >= 400:
            return ''
        return self._decode(response)
    def _get(self, path):
        if requests is None:
            return ''
        url = self._url(path)
        for attempt in range(3):
            try:
                text = self._raw_get(url)
            except Exception:
                text = ''
            if text and self._is_waf_page(text):
                query = urlparse(url).query
                source = ('?' + query) if query else ('?channel=' + quote(getattr(self, 'channel', '')) if getattr(self, 'channel', '') else '')
                if self._verify(source):
                    try:
                        text = self._raw_get(url)
                    except Exception:
                        text = ''
                else:
                    return ''
            if text and len(text) >= 500 and not self._is_waf_page(text):
                if 'vod-detail-id-' in text or 'vod-type-id-' in text or 'vod-index' in text or '<title' in text.lower():
                    return text
            if attempt == 2:
                return ''
        return ''
    def _abs(self, value):
        value = _unescape_url(value)
        if not value or value.startswith('data:'):
            return ''
        if value.startswith('//'):
            return 'https:' + value
        return urljoin(getattr(self, 'host', HOST) + '/', value)
    def _cards(self, page_html):
        cards = []
        seen = set()
        exact = re.compile(r'href=["\'][^"\']*vod-detail-id-(\d+)\.htm[^"\']*["\'][^>]*class=["\'][^"\']*video-link[^"\']*["\'].*?data-src=["\']([^"\']+)["\'].*?<div class=["\'][^"\']*video-content[^"\']*["\']>\s*<h1[^>]*>(.*?)</h1>', re.S | re.I)
        for match in exact.finditer(page_html or ''):
            vid = match.group(1)
            title = _clean(match.group(3))
            if vid in seen or not title:
                continue
            seen.add(vid)
            cards.append({'vod_id': vid, 'vod_name': _safe_name(title), 'vod_pic': self._abs(match.group(2)), 'vod_remarks': ''})
        if cards:
            return cards
        pattern = re.compile(r'<a\b[^>]*href=["\'][^"\']*vod-detail-id-(\d+)\.htm[^"\']*["\'][^>]*>', re.I)
        for match in pattern.finditer(page_html or ''):
            vid = match.group(1)
            if vid in seen:
                continue
            window = page_html[match.start():match.end() + 900]
            tag = match.group(0)
            title = ''
            title_match = re.search(r'title=["\']([^"\']+)["\']', tag, re.I)
            if title_match:
                title = _clean(title_match.group(1))
            if not title:
                alt_match = re.search(r'<img\b[^>]*alt=["\']([^"\']+)["\']', window, re.I)
                if alt_match:
                    title = _clean(alt_match.group(1))
            if not title:
                h1_match = re.search(r'<h1[^>]*>(.*?)</h1>', window, re.S | re.I)
                if h1_match:
                    title = _clean(h1_match.group(1))
            if not title:
                inner = re.match(r'.*?</a>', page_html[match.start():match.start() + 1200], re.S | re.I)
                if inner:
                    title = _clean(inner.group(0))
            pic = ''
            pic_match = re.search(r'data-src=["\']([^"\']+)["\']', window, re.I)
            if pic_match and not pic_match.group(1).startswith('data:'):
                pic = self._abs(pic_match.group(1))
            if not pic:
                for attr in ('data-original', 'data-lazy-src', 'src'):
                    pic_match = re.search(r'<img\b[^>]*' + attr + r'=["\']([^"\']+)["\']', window, re.I)
                    if pic_match and not pic_match.group(1).startswith('data:'):
                        pic = self._abs(pic_match.group(1))
                        break
            if not title or len(title) < 2:
                continue
            if title in [name for _cid, name in CATEGORIES] or title in ('首页', '更多', '详情', '泄欲中心'):
                continue
            remarks = ''
            remark_match = re.search(r'(\d{4}-\d{2}-\d{2}|\d{1,2}:\d{2}(?::\d{2})?|HD|高清)', _clean(window))
            if remark_match:
                remarks = remark_match.group(1)
            seen.add(vid)
            cards.append({'vod_id': vid, 'vod_name': _safe_name(title), 'vod_pic': pic, 'vod_remarks': remarks})
        return cards
    def _pagecount(self, page_html, page):
        counts = [int(value) for value in re.findall(r'-pg-(\d+)\.htm', page_html or '')]
        total_match = re.search(r'共\s*(\d+)\s*页', page_html or '')
        if total_match:
            counts.append(int(total_match.group(1)))
        if counts:
            return max(max(counts), page)
        if '下一页' in (page_html or ''):
            return page + 1
        return page
    def _page_result(self, page_html, page):
        cards = self._cards(page_html)
        if not cards:
            return {'page': page, 'pagecount': page, 'limit': 0, 'total': 1, 'list': _diag('站点无法访问或验证失败')}
        pagecount = self._pagecount(page_html, page)
        limit = len(cards)
        total = (pagecount - 1) * limit + limit
        return {'page': page, 'pagecount': pagecount, 'limit': limit, 'total': total, 'list': cards}
    def _index_path(self, page):
        if page <= 1:
            return '/?channel=' + quote(getattr(self, 'channel', '8ctzjm53i'))
        return '/index.php?m=vod-index-pg-%d.htm' % page
    def _type_path(self, tid, page):
        return '/index.php?m=vod-type-id-%s-pg-%d.htm' % (tid, page)
    def homeContent(self, filter=False):
        classes = [{'type_id': cid, 'type_name': name} for cid, name in CATEGORIES]
        try:
            page_html = self._get(self._index_path(1))
            cards = self._cards(page_html) if page_html else []
            return {'class': classes, 'filters': {}, 'list': cards or _diag('站点无法访问或验证失败')}
        except Exception:
            return {'class': classes, 'filters': {}, 'list': _diag('站点无法访问或验证失败')}
    def homeVideoContent(self):
        try:
            page_html = self._get(self._index_path(1))
            cards = self._cards(page_html) if page_html else []
            return {'list': cards or _diag('站点无法访问或验证失败')}
        except Exception:
            return {'list': _diag('站点无法访问或验证失败')}
    def categoryContent(self, tid, pg=1, filter=False, extend=None):
        try:
            page = max(1, int(pg))
        except Exception:
            page = 1
        try:
            tid = str(tid or '').strip()
            if tid == '1115':
                tid = '2212'
            path = self._index_path(page) if tid in ('', 'all', 'index', 'home') else self._type_path(tid, page)
            page_html = self._get(path)
            if not page_html:
                return {'page': page, 'pagecount': page, 'limit': 0, 'total': 1, 'list': _diag('站点无法访问或验证失败')}
            return self._page_result(page_html, page)
        except Exception:
            return {'page': page, 'pagecount': page, 'limit': 0, 'total': 1, 'list': _diag('站点无法访问或验证失败')}
    def searchContent(self, key, quick=False, pg='1'):
        try:
            page = max(1, int(pg))
        except Exception:
            page = 1
        try:
            keyword = str(key or '').strip()
            if not keyword:
                return {'page': page, 'pagecount': page, 'limit': 0, 'total': 0, 'list': []}
            path = '/index.php?m=vod-search-wd-%s-pg-%d.htm' % (quote(keyword), page)
            page_html = self._get(path)
            if not page_html:
                return {'page': page, 'pagecount': page, 'limit': 0, 'total': 1, 'list': _diag('站点无法访问或验证失败')}
            return self._page_result(page_html, page)
        except Exception:
            return {'page': page, 'pagecount': page, 'limit': 0, 'total': 1, 'list': _diag('站点无法访问或验证失败')}
    def _decode_play_value(self, value):
        text = _unescape_url(value)
        if text.startswith(('http://', 'https://', '//')):
            return self._abs(text)
        decoded = unquote(text)
        if decoded.startswith(('http://', 'https://', '//')):
            return self._abs(decoded)
        try:
            padded = text + '=' * (-len(text) % 4)
            raw = base64.b64decode(padded).decode('utf-8', 'ignore')
            raw = unquote(_unescape_url(raw))
            if raw.startswith(('http://', 'https://', '//')):
                return self._abs(raw)
        except Exception:
            pass
        return ''
    def _play_lines(self, page_html):
        direct = []
        embeds = []
        seen = set()
        def add(bucket, url, name='播放'):
            url = self._decode_play_value(url) or self._abs(url)
            if url and url not in seen:
                seen.add(url)
                bucket.append(_safe_name(name) + '$' + url)
        for match in re.finditer(r'["\']url["\']\s*:\s*["\'](https?://[^"\']+\.(?:m3u8|mp4)[^"\']*)["\']', page_html or '', re.I):
            add(direct, match.group(1), '播放' if not direct else '线路%d' % (len(direct) + 1))
        for match in re.finditer(r'(?:player_aaaa|player_data|player)\s*=\s*(\{.*?\})\s*(?:;|</script>)', page_html or '', re.S | re.I):
            blob = match.group(1)
            url_match = re.search(r'["\']url["\']\s*:\s*["\']([^"\']+)["\']', blob)
            from_match = re.search(r'["\']from["\']\s*:\s*["\']([^"\']*)["\']', blob)
            if url_match:
                url = self._decode_play_value(url_match.group(1))
                if url:
                    if '.m3u8' in url or '.mp4' in url:
                        add(direct, url, from_match.group(1) if from_match and from_match.group(1) else '播放')
                    else:
                        add(embeds, url, from_match.group(1) if from_match and from_match.group(1) else '播放页')
        for url in re.findall(r'https?:\\?/\\?/[^"\'<>\s]+?\.(?:m3u8|mp4)(?:\?[^"\'<>\s]*)?', page_html or '', re.I):
            add(direct, url, '播放' if not direct else '线路%d' % (len(direct) + 1))
        for url in re.findall(r'<iframe\b[^>]*src=["\']([^"\']+)["\']', page_html or '', re.I):
            add(embeds, url, '嵌入播放')
        lines = []
        urls = []
        if direct:
            lines.append('在线播放')
            urls.append('#'.join(direct))
        if embeds:
            lines.append('嵌入')
            urls.append('#'.join(embeds))
        return lines, urls
    def detailContent(self, ids):
        raw_id = ids[0] if isinstance(ids, (list, tuple)) and ids else ids
        if str(raw_id) == 'diag':
            return _diag_detail()
        try:
            vid_match = re.search(r'(\d+)', str(raw_id or ''))
            if not vid_match:
                return _diag_detail()
            vid = vid_match.group(1)
            path = '/index.php?m=vod-detail-id-%s.htm' % vid
            page_html = self._get(path)
            if not page_html:
                return _diag_detail()
            title = ''
            title_match = re.search(r'<title[^>]*>(.*?)</title>', page_html, re.S | re.I)
            if title_match:
                title = re.sub(r'[_-]\s*泄欲中心\s*$', '', _clean(title_match.group(1))).strip()
            if not title:
                h1_match = re.search(r'<h1\b[^>]*>(.*?)</h1>', page_html, re.S | re.I)
                if h1_match:
                    title = _clean(h1_match.group(1))
            pic = ''
            og_match = re.search(r'property=["\']og:image["\'][^>]*content=["\']([^"\']+)["\']', page_html, re.I)
            if og_match:
                pic = self._abs(og_match.group(1))
            if not pic:
                for card in self._cards(page_html):
                    if card['vod_id'] == vid and card['vod_pic']:
                        pic = card['vod_pic']
                        title = title or card['vod_name']
                        break
            content = ''
            desc_match = re.search(r'name=["\']description["\'][^>]*content=["\']([^"\']+)["\']', page_html, re.I)
            if desc_match:
                content = _clean(desc_match.group(1))
            def field(labels):
                for label in labels:
                    match = re.search(label + r'\s*[:：]?\s*(?:</[^>]+>\s*)*([^<\n]{1,80})', page_html)
                    if match:
                        return _clean(match.group(1))
                return ''
            lines, urls = self._play_lines(page_html)
            if not lines:
                lines = ['原页']
                urls = ['打开详情页$' + self._url(path)]
            vod = {'vod_id': vid, 'vod_name': _safe_name(title or vid), 'vod_pic': pic, 'vod_year': field(['年份', '上映']), 'vod_area': field(['地区']), 'vod_remarks': field(['更新', '状态']), 'vod_actor': field(['主演', '演员']), 'vod_director': field(['导演']), 'vod_content': content, 'vod_play_from': '$$$'.join(lines), 'vod_play_url': '$$$'.join(urls)}
            return {'list': [vod]}
        except Exception:
            return _diag_detail()
    def playerContent(self, flag, id, vipFlags=None):
        try:
            url = str(id or '').strip()
            if url == 'diag' or not url:
                return {'parse': 1, 'jx': 0, 'playUrl': '', 'url': self._url(self._index_path(1)), 'header': self._headers()}
            if '.m3u8' not in url and '.mp4' not in url and re.search(r'^\d+$', url):
                detail = self.detailContent([url])
                lst = detail.get('list') or []
                if lst and lst[0].get('vod_play_url'):
                    url = lst[0]['vod_play_url'].split('$$$')[0].split('#')[0].split('$', 1)[-1]
            if '.m3u8' in url or '.mp4' in url:
                return {'parse': 0, 'jx': 0, 'playUrl': '', 'url': url, 'header': {'User-Agent': UA, 'Referer': getattr(self, 'host', HOST) + '/'}}
            return {'parse': 1, 'jx': 0, 'playUrl': '', 'url': url, 'header': {'User-Agent': UA, 'Referer': getattr(self, 'host', HOST) + '/'}}
        except Exception:
            return {'parse': 1, 'jx': 0, 'playUrl': '', 'url': '', 'header': {}}
    def isVideoFormat(self, url):
        return bool(re.search(r'\.(?:m3u8|mp4|flv|ts|mkv)(?:\?|$)', str(url or ''), re.I))
    def manualVideoCheck(self):
        return False
    def localProxy(self, param):
        return [404, 'text/plain; charset=utf-8', b'not found']
    def proxy(self, param):
        return self.localProxy(param)
    def destroy(self):
        self._session = None
        self._verified = False
