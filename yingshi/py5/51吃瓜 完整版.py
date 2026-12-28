
import re
import json
import time
import html as _html
import html.parser as _html_parser
import threading
from urllib.parse import quote, unquote, urlparse, parse_qs, urlsplit

import requests

UA = 'Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Mobile Safari/537.36'

DOMAINS = [
    'https://at.kcqjomih.cc',
    'https://at.aygsjxzi.cc',
    'https://amazing.kcqjomih.cc',
    'https://amazing.mmxpvspw.cc',
    'https://51cg1.com',
]

try:
    from base.spider import Spider as BaseSpider
except ImportError:
    class BaseSpider(object):
        pass

CLASSES = [
    {'type_name': '今日吃瓜', 'type_id': 'wpcz'},
    {'type_name': 'AI成人短剧', 'type_id': 'cbdj'},
    {'type_name': '每日大赛', 'type_id': 'mrds'},
    {'type_name': '网黄合集', 'type_id': 'whhj'},
    {'type_name': '吃瓜榜单', 'type_id': 'mrdg'},
    {'type_name': '瓜友点播', 'type_id': 'qghj'},
    {'type_name': '热门大瓜', 'type_id': 'rdsj'},
    {'type_name': '必看大瓜', 'type_id': 'bkdg'},
    {'type_name': '成人视频', 'type_id': 'ysyl'},
    {'type_name': '伦理道德', 'type_id': 'lldd'},
    {'type_name': '国产视频', 'type_id': 'gcjq'},
    {'type_name': '探花精选', 'type_id': 'thjx'},
    {'type_name': '学生校园', 'type_id': 'xsxy'},
    {'type_name': '网红黑料', 'type_id': 'whhl'},
    {'type_name': '骚男骚女', 'type_id': 'snsn'},
    {'type_name': '明星爆料', 'type_id': 'whmx'},
    {'type_name': '海外吃瓜', 'type_id': 'hwcg'},
    {'type_name': '人人吃瓜', 'type_id': 'rrcg'},
    {'type_name': '领导干部', 'type_id': 'ldcg'},
    {'type_name': '软萌甜妹', 'type_id': 'jpll'},
    {'type_name': '竞技吃瓜', 'type_id': 'sjb'},
    {'type_name': '吃瓜看戏', 'type_id': 'qubk'},
    {'type_name': '擦边撩骚', 'type_id': 'dcbq'},
    {'type_name': '性爱技巧', 'type_id': 'zzs'},
    {'type_name': '吃瓜新闻', 'type_id': 'cgxw'},
    {'type_name': '51原创', 'type_id': 'yczq'},
    {'type_name': '51剧场', 'type_id': '51djc'},
    {'type_name': '往期活动', 'type_id': '51hd'},
]

CAT_PATH = {c['type_id']: '/category/%s/' % c['type_id'] for c in CLASSES}

PROXY_BASE = 'http://127.0.0.1:9978/proxy'
IMG_HOSTS = ('pic.gyezbp.cn',)
IMG_KEY = b'f5d965df75336270'
IMG_IV = b'97b60394abc2fbe1'

def _is_enc_img(url):
    u = str(url or '')
    if not u:
        return False
    host = urlparse(u).netloc.lower()
    if any(h in host for h in IMG_HOSTS):
        return True
    return ('/xiao/' in u or '/upload/upload/' in u
            or '/upload_01/' in u or '/uploads/' in u)

def _img_kind(data):
    if not data:
        return None
    if data[:3] == b'\xff\xd8\xff':
        return 'image/jpeg'
    if data[:8] == b'\x89PNG\r\n\x1a\n':
        return 'image/png'
    if data[:6] in (b'GIF87a', b'GIF89a'):
        return 'image/gif'
    if len(data) >= 12 and data[:4] == b'RIFF' and data[8:12] == b'WEBP':
        return 'image/webp'
    return None

_AES_SBOX = [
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
]
_AES_INV_SBOX = [0] * 256
for _i, _v in enumerate(_AES_SBOX):
    _AES_INV_SBOX[_v] = _i

def _aes_gmul(a, b):
    p = 0
    for _ in range(8):
        if b & 1:
            p ^= a
        hi = a & 0x80
        a = (a << 1) & 0xFF
        if hi:
            a ^= 0x1b
        b >>= 1
    return p

def _aes_cbc_decrypt_pure(data, key, iv):
    rcon = [0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0x1b, 0x36]
    w = list(key)
    for i in range(16, 176, 4):
        t = [w[i - 4], w[i - 3], w[i - 2], w[i - 1]]
        if i % 16 == 0:
            t = [_AES_SBOX[x] for x in (t[1], t[2], t[3], t[0])]
            t[0] ^= rcon[(i // 16) - 1]
        w.extend([w[i - 16] ^ t[0], w[i - 15] ^ t[1], w[i - 14] ^ t[2], w[i - 13] ^ t[3]])
    rk = [w[r * 16:(r + 1) * 16] for r in range(11)]

    def _dec_block(block):
        s = [block[i] ^ rk[10][i] for i in range(16)]
        for r in range(9, 0, -1):
            t = s[:]
            s = [0] * 16
            s[1], s[5], s[9], s[13] = t[13], t[1], t[5], t[9]
            s[2], s[6], s[10], s[14] = t[10], t[14], t[2], t[6]
            s[3], s[7], s[11], s[15] = t[7], t[11], t[15], t[3]
            s[0], s[4], s[8], s[12] = t[0], t[4], t[8], t[12]
            s = [_AES_INV_SBOX[x] for x in s]
            s = [s[i] ^ rk[r][i] for i in range(16)]
            out = [0] * 16
            for c in range(4):
                j = c * 4
                out[j] = _aes_gmul(s[j], 0x0e) ^ _aes_gmul(s[j + 1], 0x0b) ^ _aes_gmul(s[j + 2], 0x0d) ^ _aes_gmul(s[j + 3], 0x09)
                out[j + 1] = _aes_gmul(s[j], 0x09) ^ _aes_gmul(s[j + 1], 0x0e) ^ _aes_gmul(s[j + 2], 0x0b) ^ _aes_gmul(s[j + 3], 0x0d)
                out[j + 2] = _aes_gmul(s[j], 0x0d) ^ _aes_gmul(s[j + 1], 0x09) ^ _aes_gmul(s[j + 2], 0x0e) ^ _aes_gmul(s[j + 3], 0x0b)
                out[j + 3] = _aes_gmul(s[j], 0x0b) ^ _aes_gmul(s[j + 1], 0x0d) ^ _aes_gmul(s[j + 2], 0x09) ^ _aes_gmul(s[j + 3], 0x0e)
            s = out
        t = s[:]
        s = [0] * 16
        s[1], s[5], s[9], s[13] = t[13], t[1], t[5], t[9]
        s[2], s[6], s[10], s[14] = t[10], t[14], t[2], t[6]
        s[3], s[7], s[11], s[15] = t[7], t[11], t[15], t[3]
        s[0], s[4], s[8], s[12] = t[0], t[4], t[8], t[12]
        s = [_AES_INV_SBOX[x] for x in s]
        return [s[i] ^ rk[0][i] for i in range(16)]

    out = []
    prev = list(iv)
    for off in range(0, len(data), 16):
        block = list(data[off:off + 16])
        if len(block) < 16:
            break
        dec = _dec_block(block)
        out.extend([dec[i] ^ prev[i] for i in range(16)])
        prev = block
    if out:
        pad = out[-1]
        if 1 <= pad <= 16 and all(x == pad for x in out[-pad:]):
            out = out[:-pad]
    return bytes(out)

def _strip_pad(plain):
    if not plain:
        return plain
    pad = plain[-1]
    if 1 <= pad <= 16 and len(plain) >= pad and all(x == pad for x in plain[-pad:]):
        return plain[:-pad]
    return plain

def _decrypt_img_bytes(data):
    if not data:
        return data, None
    kind = _img_kind(data)
    if kind:
        return data, kind
    if len(data) % 16 != 0:
        return data, None
    try:
        from Crypto.Cipher import AES
        plain = _strip_pad(AES.new(IMG_KEY, AES.MODE_CBC, IMG_IV).decrypt(data))
        k = _img_kind(plain)
        if k:
            return plain, k
    except Exception:
        pass
    try:
        from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
        d = Cipher(algorithms.AES(IMG_KEY), modes.CBC(IMG_IV)).decryptor()
        plain = _strip_pad(d.update(data) + d.finalize())
        k = _img_kind(plain)
        if k:
            return plain, k
    except Exception:
        pass
    try:
        plain = _strip_pad(_aes_cbc_decrypt_pure(data, IMG_KEY, IMG_IV))
        k = _img_kind(plain)
        if k:
            return plain, k
    except Exception:
        pass
    return data, None

_POPUP_JS = (
    "(function(){"
    "if(document.readyState==='loading'){return;}"
    "var IMGPFX='__CG_IMGPFX__';"
    "var KILL=['.txt-apps','.btn-app','[data-event=ad_click]','.dplayer','.post-actions','.copy-box',"
    "'.post-near','.tags','.hot-news-section','section.hot-news-section','.content-tabs',"
    "'.app-download','.navigation-link','.download-section','.links-box','.tips-box',"
    "'.banner','.sponsor','.horizontal-block','.nav-breadcrumb-wrap',"
    "'[class*=banner]','[class*=sponsor]','[id*=banner]','[class*=recommend]','[class*=related]'];"
    "if(window.__cgReady||document.querySelector('meta[name=__cg_clean]')){"
    "window.__cgReady=1;"
    "for(var q=0;q<KILL.length;q++){var ks=document.querySelectorAll(KILL[q]);"
    "for(var r=0;r<ks.length;r++){try{ks[r].parentNode.removeChild(ks[r]);}catch(e){}}}"
    "return;}"
    "window.__cgReady=1;"
    "var src='';"
    "var cfg=document.querySelector('[data-config]');"
    "if(cfg){try{var o=JSON.parse(cfg.getAttribute('data-config'));if(o&&o.video&&o.video.url){src=o.video.url;}}catch(e){}}"
    "if(!src){var t=document.documentElement.innerHTML||'';"
    "var mm=t.match(/https?:[^\"'\\s]+?\\.m3u8[^\"'\\s]*/);"
    "if(mm){src=mm[0].replace(/\\\\\\//g,'/');}}"
    "window.__cgSrc=src;"
    "var box=document.querySelector('.post-content[itemprop=articleBody]')"
    "||document.querySelector('.post-content')"
    "||document.querySelector('.entry-content')"
    "||document.querySelector('article');"
    "var h1=document.querySelector('h1,.post-title,.article-title');"
    "var title=h1?(h1.innerText||'').trim():'';"
    "var inner=box?box.innerHTML:(document.body?document.body.innerHTML:'');"
    "var tmp=document.createElement('div');tmp.innerHTML=inner;"
    "var HARD=KILL.concat(['script','iframe','ins','noscript','style','link']);"
    "for(var i=0;i<HARD.length;i++){var es=tmp.querySelectorAll(HARD[i]);"
    "for(var j=0;j<es.length;j++){try{es[j].parentNode.removeChild(es[j]);}catch(e){}}}"
    "var imgs=tmp.querySelectorAll('img');"
    "for(var k=0;k<imgs.length;k++){var im=imgs[k];"
    "var real=im.getAttribute('z-image-loader-url')||im.getAttribute('x-image-loader-url')"
    "||im.getAttribute('data-src')||im.getAttribute('data-original')||im.getAttribute('src')||'';"
    "if(real.indexOf('http')!==0){try{im.parentNode.removeChild(im);}catch(e){}continue;}"
    "if(/pic\\.gyezbp\\.cn|\\/upload_01\\/|\\/upload\\/\\/|\\/uploads\\//.test(real)){"
    "im.setAttribute('src',IMGPFX+encodeURIComponent(real));"
    "}else{im.setAttribute('src',real);}"
    "im.removeAttribute('z-image-loader-url');im.removeAttribute('x-image-loader-url');"
    "im.style.maxWidth='100%';im.style.height='auto';im.style.display='block';"
    "im.style.margin='8px auto';im.style.borderRadius='6px';}"
    "document.head.innerHTML='<meta name=\"viewport\" content=\"width=device-width,initial-scale=1.0,"
    "maximum-scale=3.0,user-scalable=yes\"><style>"
    "body{margin:0;padding:12px 12px 96px;background:#0f0f0f;color:#eaeaea;"
    "font-family:-apple-system,BlinkMacSystemFont,system-ui,sans-serif;font-size:16px;line-height:1.65;"
    "-webkit-text-size-adjust:100%;}"
    "img{max-width:100%!important;height:auto!important;border-radius:6px;display:block;margin:8px auto;}"
    "p{margin:10px 0;}a{color:#8ab4f8;text-decoration:none;}"
    "h1{font-size:17px;line-height:1.45;margin:0 0 12px;color:#fff;font-weight:600;}"
    "h2,h3{font-size:16px;color:#fff;}"
    "</style>';"
    "var tx=title.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');"
    "document.body.innerHTML=(title?'<h1>'+tx+'</h1>':'')+tmp.innerHTML;"
    "if(!src||document.getElementById('__cgPlay')){return;}"
    "var p=document.createElement('div');p.id='__cgPlay';"
    "p.innerHTML='\\u25B6 \\u64AD\\u653E\\u89C6\\u9891';"
    "p.style.cssText='position:fixed;right:14px;bottom:22px;z-index:99999;background:#e5342a;color:#fff;"
    "padding:13px 22px;border-radius:26px;font-size:16px;font-weight:bold;"
    "box-shadow:0 4px 16px rgba(0,0,0,0.45)';"
    "p.onclick=function(){"
    "var v=document.createElement('video');v.controls=true;v.autoplay=true;v.setAttribute('playsinline','');"
    "v.style.cssText='position:fixed;left:0;top:0;width:100%;height:100%;background:#000;"
    "z-index:99997;object-fit:contain';"
    "document.body.appendChild(v);"
    "var b=document.createElement('div');b.innerHTML='\\u2715';"
    "b.style.cssText='position:fixed;right:16px;top:16px;z-index:99999;background:rgba(0,0,0,0.72);"
    "color:#fff;width:46px;height:46px;border-radius:23px;font-size:24px;text-align:center;"
    "line-height:46px';"
    "b.onclick=function(){try{v.pause();}catch(e){}try{v.remove();}catch(e){}try{b.remove();}catch(e){}};"
    "document.body.appendChild(b);"
    "var go=function(){try{v.src=window.__cgSrc;v.play();}catch(e){}};"
    "var s=document.createElement('script');"
    "s.src='https://cdn.jsdelivr.net/npm/hls.js@1.4.12/dist/hls.min.js';"
    "s.onload=function(){try{if(window.Hls&&Hls.isSupported()){"
    "var h=new Hls();h.loadSource(window.__cgSrc);" "h.attachMedia(v);"
    "h.on(Hls.Events.MANIFEST_PARSED,function(){v.play();});"
    "}else{go();}}catch(e){go();}};"
    "s.onerror=go;document.head.appendChild(s);"
    "};"
    "document.body.appendChild(p);"
    "})()"
)

class _PostCleaner(_html_parser.HTMLParser):
    KILL_TAGS = ('script', 'iframe', 'ins', 'noscript', 'style', 'link', 'meta', 'base',
                 'embed', 'object', 'form', 'input', 'select', 'button', 'textarea',
                 'canvas', 'svg', 'nav', 'header', 'footer', 'aside')
    KILL_WORDS = ('txt-apps', 'btn-app', 'tjtagmanager', 'dplayer', 'post-actions',
                  'copy-box', 'post-near', 'hot-news', 'content-tab', 'app-download',
                  'navigation-link', 'download-section', 'links-box', 'tips-box',
                  'banner', 'sponsor', 'breadcrumb', 'related', 'recommend',
                  'notice', 'announce', 'address', 'gonggao', 'tip-box', 'share-box')
    TEXT_KILL = ('最新地址', '永久地址', '永久域名', '发布页', '防失联', '回家地址',
                 '备用地址', '请收藏', '记住本站', '收藏本站', '网址大全', '地址发布',
                 '交流群', '官方微信', 'QQ群', 'qq群', '加群', '电报', 'Telegram', 'telegram',
                 '播放异常', '刷新或使用', '吃瓜APP', '51吃瓜APP', '客户端下载', '下载APP',
                 '51cg', 'chigua.com', 'cge28', '邮箱', '国内','海外','永久','请勿轻信', '广告位')
    VOID = ('br', 'hr', 'img', 'input', 'meta', 'link', 'source', 'area', 'col')

    def __init__(self, img_map=None, require_xuid=False):
        super(_PostCleaner, self).__init__(convert_charrefs=True)
        self.parts = []
        self.skip = 0
        self.img_map = img_map
        self.require_xuid = require_xuid

    def _killed(self, tag, attrs):
        if tag in self.KILL_TAGS:
            return True
        a = dict(attrs)
        blob = ((a.get('class') or '') + ' ' + (a.get('id') or '')).lower()
        for k in self.KILL_WORDS:
            if k in blob:
                return True
        return False

    def _emit_img(self, attrs):
        a = dict(attrs)
        if self.require_xuid and not a.get('data-xuid'):
            return
        real = (a.get('z-image-loader-url') or a.get('x-image-loader-url')
                or a.get('data-src') or a.get('data-original') or a.get('src') or '').strip()
        if not real.lower().startswith('http'):
            return
        src = self.img_map(real) if self.img_map else real
        if not src:
            return
        self.parts.append('<img src="%s" loading="lazy">' % _html.escape(src, quote=True))

    def handle_starttag(self, tag, attrs):
        if tag == 'img':
            self._emit_img(attrs)
            return
        if self.skip:
            if tag not in self.VOID:
                self.skip += 1
            return
        if self._killed(tag, attrs):
            if tag not in self.VOID:
                self.skip = 1
            return
        if tag in self.VOID:
            self.parts.append('<%s>' % tag)
            return
        keep = ''
        for k, v in attrs:
            if not v:
                continue
            if k == 'href' and self._ad_text(str(v)):
                continue
            if k in ('href', 'alt', 'title', 'colspan', 'rowspan'):
                keep += ' %s="%s"' % (k, _html.escape(str(v), quote=True))
        self.parts.append('<%s%s>' % (tag, keep))

    def handle_startendtag(self, tag, attrs):
        if tag == 'img':
            self._emit_img(attrs)
            return
        if self.skip:
            return
        if tag in self.VOID:
            self.parts.append('<%s>' % tag)

    def handle_endtag(self, tag):
        if self.skip:
            if tag not in self.VOID:
                self.skip -= 1
            return
        if tag in self.VOID:
            return
        self.parts.append('</%s>' % tag)

    @classmethod
    def _ad_text(cls, d):
        for k in cls.TEXT_KILL:
            if k in d:
                return True
        if re.search(r'https?://|www\.', d) and 'pic.gyezbp' not in d:
            return True
        return False

    def handle_data(self, data):
        if self.skip:
            return
        d = data.strip()
        if not d:
            return
        if not re.sub(r'[^\w\u4e00-\u9fff]+', '', d):
            return
        if self._ad_text(d):
            return
        self.parts.append(_html.escape(d))

    def text(self):
        return ''.join(self.parts)

class Spider(BaseSpider):
    def __init__(self, *args, **kwargs):
        try:
            super(Spider, self).__init__(*args, **kwargs)
        except Exception:
            pass
        self._conf = {}
        self._ui_handler = None
        self._dialog = None
        self._webview = None
        self._vmap = {}
        self._pages = {}
        self._act_err = ''
        try:
            self.init('')
        except Exception:
            pass

    def init(self, extend=""):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': UA,
            'Referer': DOMAINS[0] + '/',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        })
        try:
            self.session.verify = False
        except Exception:
            pass
        self._conf = self._parse_ext(extend)
        self._ui_handler = None
        self._dialog = None
        self._webview = None
        self._vmap = {}
        self._pages = {}
        self._act_err = ''
        return True

    def setExtendInfo(self, extend):
        self._conf = self._parse_ext(extend)
        return None

    @staticmethod
    def _parse_ext(extend):
        raw = extend
        if isinstance(raw, dict):
            return dict(raw)
        text = str(raw or '').strip()
        if not text:
            return {}
        try:
            data = json.loads(text)
            if isinstance(data, dict):
                return data
        except Exception:
            pass
        out = {}
        for part in text.split('&'):
            if '=' in part:
                k, v = part.split('=', 1)
                out[k.strip()] = v.strip()
        return out

    def getName(self):
        return '51吃瓜'

    def getDependence(self):
        return []

    def action(self, action_name=None, action_param=None):
        return '当前模式: 原生WebView弹窗详情（ext 填 popup=0 可关闭）'

    def liveContent(self, url):
        return {'class': [], 'list': []}

    def isVideoFormat(self, url):
        return bool(re.search(r'\.(?:m3u8|mp4|flv)(?:$|[?#])', str(url or ''), re.I))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        def close():
            try:
                if self._dialog is not None:
                    self._dialog.dismiss()
            except Exception:
                pass
            try:
                if self._webview is not None:
                    self._webview.stopLoading()
                    self._webview.destroy()
            except Exception:
                pass
            self._dialog = None
            self._webview = None
        try:
            self._ui(close)
        except Exception:
            pass
        try:
            self.session.close()
        except Exception:
            pass

    def _hdr(self, referer=None):
        return {'User-Agent': UA, 'Referer': referer or (DOMAINS[0] + '/')}

    def _get(self, url, referer=None):
        for attempt in range(2):
            try:
                r = self.session.get(url, headers=self._hdr(referer), timeout=12, verify=False)
                r.encoding = 'utf-8'
                text = r.text or ''
                if text:
                    return text
            except Exception:
                pass
            if attempt == 0:
                time.sleep(0.6)
        return ''

    def _get_bytes(self, url, referer=None):
        try:
            r = self.session.get(url, headers=self._hdr(referer), timeout=15, verify=False)
            return r.content or b''
        except Exception:
            return b''

    def _proxy_base(self):
        forced = str(self._conf.get('proxy') or '').strip()
        if forced:
            return forced
        try:
            base = str(self.getProxyUrl() or '').strip()
        except Exception:
            base = ''
        return base or PROXY_BASE

    def _pic_url(self, url):
        if not url:
            return ''
        if _is_enc_img(url):
            base = self._proxy_base()
            sep = '&' if '?' in base else '?'
            return '%s%sdo=img&url=%s' % (base, sep, quote(url, safe=''))
        return url

    @staticmethod
    def _param_url(param):
        url = ''
        if isinstance(param, dict):
            for k in ('url', 'img', 'pic', 'src', 'image'):
                if param.get(k):
                    url = str(param[k])
                    break
            if not url:
                url = str(param)
        elif isinstance(param, str):
            url = param
        else:
            url = str(param or '')
        url = url.strip()
        if not url.startswith('http') and 'url=' in url:
            qs = parse_qs(urlparse(url).query) if '?' in url else parse_qs(url)
            if qs.get('url'):
                url = qs['url'][0]
        url = unquote(url).strip()
        if not url.startswith('http') and 'url=' in url:
            qs = parse_qs(urlparse(url).query)
            if qs.get('url'):
                url = qs['url'][0]
        return url

    def localProxy(self, param):
        try:
            url = self._param_url(param)
            if not url.startswith('http'):
                return [400, 'text/plain; charset=utf-8', b'no pic url']
            host = urlparse(url).netloc.lower()
            if any(h in host for h in IMG_HOSTS):
                pass
            elif _is_enc_img(url):
                pass
            else:
                return [403, 'text/plain; charset=utf-8', b'host not allowed']
            data = self._get_bytes(url, referer=url)
            if not data:
                return [404, 'text/plain; charset=utf-8', b'pic fetch failed']
            plain, kind = _decrypt_img_bytes(data)
            return [200, kind or 'image/jpeg', plain]
        except Exception as e:
            return [500, 'text/plain; charset=utf-8', ('proxy error: %s' % e).encode('utf-8')]

    def proxy(self, param):
        return self.localProxy(param)

    def _abs(self, u, base):
        u = str(u or '').strip().replace('\\/', '/')
        if not u:
            return ''
        if u.startswith('//'):
            return 'https:' + u
        if u.startswith('http'):
            return u
        base = base or DOMAINS[0]
        return base + (u if u.startswith('/') else '/' + u)

    @staticmethod
    def _clean(s):
        s = re.sub(r'<[^>]+>', '', str(s or ''))
        s = _html.unescape(s)
        return re.sub(r'\s+', ' ', s).strip()

    @staticmethod
    def _page(pg):
        try:
            n = int(pg)
        except Exception:
            n = 1
        return n if n >= 1 else 1

    @staticmethod
    def _re(s, p):
        m = re.search(p, str(s or ''))
        return m.group(1) if m else ''

    def _count_posts(self, html):
        parts = re.split(r'<article[^>]*itemtype="http://schema\.org/BlogPosting"[^>]*>', html or '')
        return len(parts) - 1

    def _fetch_first_ok(self, build_url, want_m3u8=False, want_detail=False):
        first = ('', DOMAINS[0])
        for idx, base in enumerate(DOMAINS):
            if idx:
                time.sleep(0.25)
            html = self._get(build_url(base))
            if not html:
                continue
            if not first[0]:
                first = (html, base)
            if want_m3u8 and 'm3u8' in html:
                self._base = base
                return html, base
            if want_detail and 'og:title' in html:
                self._base = base
                return html, base
            if not want_m3u8 and not want_detail and self._count_posts(html) > 0:
                self._base = base
                return html, base
        if first[0]:
            self._base = first[1]
        return first

    def _guess_base(self):
        return getattr(self, '_base', '') or DOMAINS[0]

    def _list_url(self, base, path, page):
        if page <= 1:
            return base + path
        return base + path + str(page) + '/'

    def _pager(self, html, page, count):
        m = re.search(r'<ul class="page-navigator">([\s\S]*?)</ul>', html or '')
        if m:
            nums = [int(x) for x in re.findall(r'/(\d+)/">', m.group(1))]
            if nums:
                return max(1, max(nums))
        m2 = re.search(r'id="pageNum"[^>]*>\s*</[^>]+>\s*<[^>]*>\s*(\d+)', html or '')
        if m2:
            return max(1, int(m2.group(1)))
        return (page + 1 if count >= 25 else page)

    def _parse_list(self, html, base):
        out, seen = [], set()
        if not html:
            return out
        parts = re.split(r'<article[^>]*itemtype="http://schema\.org/BlogPosting"[^>]*>', html)[1:]
        for b in parts:
            vid = self._re(b, r'/archives/(\d+)/')
            if not vid or vid in seen:
                continue
            seen.add(vid)
            title = self._clean(self._re(b, r'class="post-card-title"[^>]*>([\s\S]*?)(?:<div class="wrap"|</h2>)'))
            title = title.replace('热搜 HOT', '').strip()
            if not title:
                title = '吃瓜 ' + vid
            dt = self._re(b, r'itemprop="datePublished" content="(\d{4}-\d{2}-\d{2})')
            author = self._re(b, r'itemprop="author"[\s\S]*?<meta itemprop="name" content="([^"]+)"')
            thumb = self._re(b, r"loadBannerDirect\('([^']+)'")
            if not thumb:
                thumb = self._re(b, r'[zx]-bg-loader-url="([^"]+)"')
            if not thumb:
                thumb = self._re(b, r'data-src="([^"]+)"')
            if thumb and ('51cg.png' in thumb or 'logo' in thumb):
                thumb = ''
            out.append({
                'vod_id': base + '/archives/' + vid + '/',
                'vod_name': title,
                'vod_pic': self._pic_url(self._abs(thumb, base)),
                "style": {"type": "rect", "ratio": 1.78},
                'vod_remarks': (dt[5:].replace('-', '/') if dt else '') + (' · ' + author if author else ''),
            })
        return out

    def _list_result(self, items, page, pagecount):
        return {
            'page': page,
            'pagecount': pagecount,
            'limit': len(items) or 25,
            'total': pagecount * (len(items) or 25),
            'list': items,
            'hasMore': page < pagecount,
        }

    def homeContent(self, filter=None):
        return {'class': CLASSES}

    def homeVideoContent(self):
        try:
            html, base = self._fetch_first_ok(
                lambda b: self._list_url(b, CAT_PATH['wpcz'], 1))
            return {'list': self._parse_list(html, base)}
        except Exception:
            return {'list': []}

    def categoryContent(self, tid, pg, filter=None, extend=None):
        page = self._page(pg)
        path = CAT_PATH.get(str(tid or '').strip())
        if not path:
            t = str(tid or '').strip()
            if t.startswith('/category/'):
                path = t if t.endswith('/') else t + '/'
            elif t.isdigit() and int(t) < len(CLASSES):
                path = CAT_PATH[CLASSES[int(t)]['type_id']]
            else:
                path = CAT_PATH['wpcz']
        ext = {}
        if isinstance(extend, dict):
            ext = extend
        elif isinstance(filter, dict):
            ext = filter
        cate = str(ext.get('cate') or '').strip()
        if cate:
            if cate in CAT_PATH:
                path = CAT_PATH[cate]
            elif cate.startswith('/category/'):
                path = cate if cate.endswith('/') else cate + '/'
        try:
            html, base = self._fetch_first_ok(lambda b: self._list_url(b, path, page))
            items = self._parse_list(html, base)
            return self._list_result(items, page, self._pager(html, page, len(items)))
        except Exception:
            return {'page': page, 'pagecount': page, 'limit': 25, 'total': 0,
                    'list': [], 'hasMore': False}

    def detailContent(self, ids):
        raw = str(ids[0] if isinstance(ids, (list, tuple)) else ids)
        vid = self._re(raw, r'/archives/(\d+)/')
        if not vid:
            vid = self._re(raw, r'(\d{3,})')
        if not vid:
            return {'list': []}

        def build(base):
            return base + '/archives/' + vid + '/'

        if raw.startswith('http'):
            html = self._get(raw, referer=raw)
            mb = re.match(r'(https?://[^/]+)', raw)
            base = mb.group(1) if mb else DOMAINS[0]
            if not html:
                html, base = self._fetch_first_ok(build, want_detail=True)
        else:
            html, base = self._fetch_first_ok(build, want_detail=True)
        if not html:
            for candidate in DOMAINS:
                html = self._get(build(candidate))
                if html:
                    base = candidate
                    break
        detail_url = build(base) if html else (self._guess_base() + '/archives/' + vid + '/')

        title = self._clean(self._re(html, r'<h1[^>]*class="post-title[^"]*"[^>]*>([\s\S]*?)</h1>'))
        if not title:
            title = self._clean(self._re(html, r'property="og:title" content="([^"]*)"'))
        if not title:
            title = '吃瓜 ' + vid
        desc = _html.unescape(self._re(html, r'property="og:description" content="([^"]*)"'))
        cover = _html.unescape(self._re(html, r'itemprop="image" content="([^"]*)"'))
        if not cover:
            pics0 = self._extract_pics(html, base)
            cover = pics0[0] if pics0 else ''
        dt = self._re(html, r'itemprop="datePublished" content="(\d{4}-\d{2}-\d{2})')

        stream = self._extract_video(html)
        self._vmap[vid] = {
            'title': title,
            'url': detail_url,
            'stream': stream,
            'pic': self._pic_url(self._abs(cover, base)),
            'html': html,
        }
        if len(self._vmap) > 80:
            for k in list(self._vmap.keys())[:30]:
                self._vmap.pop(k, None)

        try:
            self._warm_post(vid, html, detail_url, title, stream)
        except Exception as e:
            print('[51吃瓜] 预热异常: %s' % e)

        vod = {
            'vod_id': raw,
            'vod_name': title,
            'vod_pic': self._pic_url(self._abs(cover, base)),
            'vod_remarks': dt,
            'vod_content': desc or '51吃瓜',
            'vod_play_from': '51吃瓜$$$吃瓜详情',
            'vod_play_url': '正片$%s$$$查看原贴$%s' % (stream or detail_url, detail_url),
        }
        return {'list': [vod]}

    def searchContent(self, key, quick, pg="1"):
        page = self._page(pg)
        kw = quote(str(key or '').strip(), safe='')

        def build(base):
            url = '%s/search/%s/' % (base, kw)
            if page > 1:
                url += 'page/%d/' % page
            return url

        try:
            html, base = self._fetch_first_ok(build)
            items = self._parse_list(html, base)
            return self._list_result(items, page, self._pager(html, page, len(items)))
        except Exception:
            return {'page': page, 'pagecount': page, 'limit': 25, 'total': 0,
                    'list': [], 'hasMore': False}

    def _extract_pics(self, html, base):
        pics = []
        for pu in re.findall(r'data-xkrkllgl="([^"]+)"', html or ''):
            u = self._abs(pu, base)
            if u and u not in pics and len(pics) < 60:
                pics.append(u)
        if not pics:
            for iu in re.findall(r'(?:data-src|src)="([^"]+\.(?:jpg|jpeg|png|webp)(?:\?[^"]*)?)"', html or ''):
                if '51cg.png' in iu or 'logo' in iu:
                    continue
                u = self._abs(iu, base)
                if u and u not in pics and len(pics) < 60:
                    pics.append(u)
        return pics

    def _extract_video(self, html, h265=False):
        if not html:
            return ''
        vid = ''
        try:
            cm = re.search(r"data-config='(\{[\s\S]*?\})'", html)
            if cm:
                cfg = json.loads(cm.group(1))
                key = 'video_h265' if h265 else 'video'
                v = cfg.get(key)
                if isinstance(v, dict) and v.get('url'):
                    return str(v['url']).strip().replace('\\/', '/')
                if not h265:
                    v0 = cfg.get('video')
                    if isinstance(v0, dict) and v0.get('url'):
                        u0 = str(v0['url'])
                        im = re.search(r'videos\d*/([a-f0-9]+)/', u0)
                        if im:
                            vid = im.group(1)
        except Exception:
            pass
        field = 'video_h265' if h265 else 'video'
        best = ''
        for mm in re.finditer(r'"%s":\{"url":"(https:[^"]+?\.m3u8\?auth_key=[^"]+)"' % field, html):
            uu = mm.group(1).replace('\\/', '')
            if vid and vid in uu:
                return uu
            if not best:
                best = uu
        if best:
            return best
        if h265:
            return self._extract_video(html, h265=False)
        m = re.search(r'(https:[^"\'\s\\]+?\.m3u8(?:\?[^"\'\s\\]*)?)', html)
        if m:
            return m.group(1).replace('\\/', '/')
        m = re.search(r'(https:[^"\'\s\\]+?\.mp4(?:\?[^"\'\s\\]*)?)', html)
        if m:
            return m.group(1).replace('\\/', '/')
        return ''

    def playerContent(self, flag, id, vipFlags):
        raw = str(id or '').strip()
        if (raw.startswith('http') and '/archives/' not in raw
                and ('.m3u8' in raw or '.mp4' in raw)):
            return {'parse': 0, 'url': raw, 'header': self._hdr()}
        vid = self._re(raw, r'/archives/(\d+)/')
        if not vid:
            vid = self._re(raw, r'(\d{3,})')
        if not vid:
            return {'parse': 1, 'url': self._abs(raw, DOMAINS[0]), 'header': self._hdr()}

        cache = self._vmap.get(vid) or {}
        detail_url = raw if raw.startswith('http') else (
            cache.get('url') or (self._guess_base() + '/archives/' + vid + '/'))

        if '详情' in str(flag or '') and self._popup_enabled():
            title = cache.get('title') or ('吃瓜 ' + vid)
            stream = cache.get('stream') or ''
            clean = self._pages.get(vid) or ''
            if not clean and cache.get('html'):
                clean = self._warm_post(
                    vid, cache.get('html') or '', detail_url, title, stream) or ''
            try:
                self._show_post_dialog(detail_url, title, clean or None)
            except Exception as e:
                print('[51吃瓜] 弹窗异常，直接播放: %s' % e)
            if not stream:
                if detail_url.startswith('http'):
                    html = self._get(detail_url, referer=detail_url)
                else:
                    html = ''
                if not html:
                    html, _b = self._fetch_first_ok(
                        lambda b: b + '/archives/' + vid + '/', want_m3u8=True)
                stream = self._extract_video(html) or ''
                if stream:
                    self._vmap.setdefault(vid, {})['stream'] = stream
            if stream:
                return {'parse': 0, 'url': stream, 'header': self._hdr(detail_url)}
            return {'parse': 0, 'url': detail_url, 'header': self._hdr(detail_url)}

        def build(base):
            return base + '/archives/' + vid + '/'

        h265 = '265' in str(flag or '')
        stream = cache.get('stream') or ''
        if stream and not h265:
            return {'parse': 0, 'url': stream, 'header': self._hdr(detail_url)}

        html, base = '', DOMAINS[0]
        if raw.startswith('http'):
            html = self._get(raw, referer=raw)
            mb = re.match(r'(https?://[^/]+)', raw)
            base = mb.group(1) if mb else DOMAINS[0]
            if 'm3u8' not in html:
                html2, base2 = self._fetch_first_ok(build, want_m3u8=True)
                if html2:
                    html, base = html2, base2
        else:
            html, base = self._fetch_first_ok(build, want_m3u8=True)
        detail_url = build(base)

        stream = self._extract_video(html, h265=h265) or stream
        if stream:
            self._vmap.setdefault(vid, {})['stream'] = stream
            return {'parse': 0, 'url': stream, 'header': self._hdr(detail_url)}
        return {'parse': 1, 'url': detail_url, 'header': self._hdr(detail_url)}

    def _popup_enabled(self):
        return str(self._conf.get('popup') or '1').strip().lower() not in ('0', 'off', 'no', 'false')

    def _activity(self):
        self._act_err = ''
        try:
            from java.lang import Class
            cls = Class.forName('android.app.ActivityThread')
            thread = cls.getMethod('currentActivityThread', None).invoke(None, None)
            field = cls.getDeclaredField('mActivities')
            field.setAccessible(True)
            for record in field.get(thread).values().toArray():
                try:
                    rc = record.getClass()
                    paused = rc.getDeclaredField('paused')
                    paused.setAccessible(True)
                    if paused.getBoolean(record):
                        continue
                    activity = rc.getDeclaredField('activity')
                    activity.setAccessible(True)
                    act = activity.get(record)
                    if act is None:
                        continue
                    try:
                        if act.isFinishing():
                            continue
                    except Exception:
                        pass
                    return act
                except Exception as e:
                    self._act_err = 'rec: %s' % e
                    continue
        except Exception as e:
            self._act_err = '%s: %s' % (type(e).__name__, e)
        return None

    def _ui(self, func, wait_seconds=30):
        try:
            from android.os import Handler, Looper
            from java import dynamic_proxy
            from java.lang import Runnable
            if self._ui_handler is None:
                self._ui_handler = Handler(Looper.getMainLooper())
            done = threading.Event()

            class Task(dynamic_proxy(Runnable)):
                def run(self):
                    try:
                        func()
                    except Exception as e:
                        print('[51吃瓜] UI 任务异常: %s' % e)
                    finally:
                        done.set()

            self._ui_handler.post(Task())
            return done.wait(wait_seconds)
        except Exception:
            return False

    def _popup_js(self):
        prefix = self._proxy_base()
        sep = '&' if '?' in prefix else '?'
        imgfx = prefix + sep + 'do=img&url='
        return _POPUP_JS.replace('__CG_IMGPFX__', imgfx)

    @staticmethod
    def _slice_div(html, start_marker):
        i = (html or '').find(start_marker)
        if i < 0:
            return ''
        tag = re.compile(r'<div[\s>]|</div>', re.I)
        depth = 0
        pos = i
        while True:
            m = tag.search(html, pos)
            if not m:
                break
            if html.startswith('</', m.start()):
                depth -= 1
            else:
                depth += 1
            pos = m.end()
            if depth == 0:
                end = html.find('>', m.start())
                return html[i:(end + 1) if end > 0 else len(html)]
        return html[i:]

    def _build_clean_page(self, html, base, title, stream):
        seg = ''
        i = (html or '').find('<div class="post-content"')
        if i < 0:
            i = (html or '').find("<div class='post-content'")
        if i >= 0:
            end = -1
            for mk in ('<div class="dplayer"', 'class="dplayer"',
                       'class="post-actions"', 'class="copy-box"'):
                j = (html or '').find(mk, i + 10)
                if j > 0 and (end < 0 or j < end):
                    end = j
            if end > 0 and end - i > 300:
                seg = html[i:end]
        if len(seg) < 300:
            m0 = re.search(r'<article[\s\S]*?</article>', html or '', re.S)
            seg = m0.group(0) if m0 else (html or '')
        require_xuid = False

        def map_img(u):
            if re.search(r'pic\.gyezbp\.cn|/upload_01/|/upload//|/uploads/', u):
                return self._pic_url(u)
            return None

        body = ''
        try:
            cleaner = _PostCleaner(map_img, require_xuid=require_xuid)
            cleaner.feed(seg)
            cleaner.close()
            body = cleaner.text()
        except Exception as e:
            print('[51吃瓜] 正文清洗失败: %s' % e)
            body = ''

        ttl = _html.escape(title or '', quote=False)
        src_js = json.dumps(stream or '')
        page = (
            '<!DOCTYPE html><html><head><meta charset="utf-8">'
            '<meta name="__cg_clean" content="1">'
            '<meta name="viewport" content="width=device-width,initial-scale=1.0,'
            'maximum-scale=3.0,user-scalable=yes">'
            '<style>'
            'body{margin:0;padding:0 0 96px;background:#0f0f0f;color:#eaeaea;'
            'font-family:-apple-system,BlinkMacSystemFont,system-ui,sans-serif;'
            'font-size:16px;line-height:1.65;-webkit-text-size-adjust:100%;}'
            'img{max-width:100%!important;height:auto!important;display:block;'
            'margin:10px auto;}'
            'p{margin:10px 12px;}a{color:#8ab4f8;text-decoration:none;}'
            'h1{font-size:17px;line-height:1.45;margin:0;padding:14px 12px 10px;'
            'color:#fff;font-weight:600;border-bottom:1px solid #1e1e1e;}'
            'h2,h3{font-size:16px;color:#fff;padding:0 12px;}'
            '</style></head><body>'
            '<h1>{TITLE}</h1><div class="cg-body">{BODY}</div>'
            '<div id="__cgPlay" style="position:fixed;right:14px;bottom:22px;z-index:99999;'
            'background:#e5342a;color:#fff;padding:13px 22px;border-radius:26px;font-size:16px;'
            'font-weight:bold;box-shadow:0 4px 16px rgba(0,0,0,0.45)">\u25b6 \u64ad\u653e\u89c6\u9891'
            '</div>'
            '<script>window.__cgSrc={SRC};'
            '(function(){var p=document.getElementById("__cgPlay");if(!p)return;'
            'p.onclick=function(){if(document.getElementById("__cgVid"))return;'
            'var v=document.createElement("video");v.id="__cgVid";v.controls=true;v.autoplay=true;'
            'v.setAttribute("playsinline","");'
            'v.style.cssText="position:fixed;left:0;top:0;width:100%;height:100%;'
            'background:#000;z-index:99997;object-fit:contain";'
            'document.body.appendChild(v);'
            'var b=document.createElement("div");b.innerHTML="\\u2715";'
            'b.style.cssText="position:fixed;right:16px;top:16px;z-index:99999;'
            'background:rgba(0,0,0,0.72);color:#fff;width:46px;height:46px;'
            'border-radius:23px;font-size:24px;text-align:center;line-height:46px";'
            'b.onclick=function(){try{v.pause();}catch(e){}try{v.remove();}catch(e){}'
            'try{b.remove();}catch(e){}};'
            'document.body.appendChild(b);'
            'var go=function(){try{v.src=window.__cgSrc;v.play();}catch(e){}};'
            'if(!window.__cgSrc){return;}'
            'var s=document.createElement("script");'
            's.src="https://cdn.jsdelivr.net/npm/hls.js@1.4.12/dist/hls.min.js";'
            's.onload=function(){try{if(window.Hls&&Hls.isSupported()){var h=new Hls();'
            'h.loadSource(window.__cgSrc);h.attachMedia(v);'
            'h.on(Hls.Events.MANIFEST_PARSED,function(){v.play();});}else{go();}}'
            'catch(e){go();}};'
            's.onerror=go;document.head.appendChild(s);};})();</script>'
            '</body></html>'
        )
        return page.replace('{TITLE}', ttl).replace('{BODY}', body).replace('{SRC}', src_js)

    def _warm_post(self, vid, html, base, title, stream):
        if not vid or not html:
            return ''
        try:
            if vid not in self._pages:
                self._pages[vid] = self._build_clean_page(html, base, title, stream)
            if len(self._pages) > 40:
                for k in list(self._pages.keys())[:15]:
                    self._pages.pop(k, None)
            return self._pages.get(vid) or ''
        except Exception as e:
            print('[51吃瓜] 预热失败: %s' % e)
            return ''

    def _show_post_dialog(self, url, title, clean_html=None):
        if not self._popup_enabled():
            return False, 'popup=0 已关闭弹窗'
        if not url:
            return False, '没有详情地址'

        closed = threading.Event()
        state = {'shown': False, 'err': ''}
        base_url = url or ''

        def build():
            try:
                from java import jclass, dynamic_proxy
                from java.lang import Runnable

                activity = self._activity()
                if activity is None:
                    state['err'] = 'activity=None(%s)' % (getattr(self, '_act_err', '') or '未知')
                    closed.set()
                    return

                WebView = jclass('android.webkit.WebView')
                WebViewClient = jclass('android.webkit.WebViewClient')
                ValueCallback = jclass('android.webkit.ValueCallback')
                Dialog = jclass('android.app.Dialog')
                OnCancel = jclass('android.content.DialogInterface$OnCancelListener')
                OnDismiss = jclass('android.content.DialogInterface$OnDismissListener')
                LayoutParams = jclass('android.view.WindowManager$LayoutParams')
                Gravity = jclass('android.view.Gravity')
                ColorDrawable = jclass('android.graphics.drawable.ColorDrawable')

                web = WebView(activity)
                settings = web.getSettings()
                settings.setJavaScriptEnabled(True)
                settings.setDomStorageEnabled(True)
                settings.setDatabaseEnabled(True)
                settings.setLoadWithOverviewMode(True)
                settings.setUseWideViewPort(True)
                settings.setBuiltInZoomControls(True)
                settings.setDisplayZoomControls(False)
                web.setPadding(0, 0, 0, 0)
                web.setBackgroundColor(-16777216)

                client = WebViewClient()
                web.setWebViewClient(client)
                self._webview = web

                class Cancel(dynamic_proxy(OnCancel)):
                    def onCancel(self, dialog):
                        closed.set()

                class Dismiss(dynamic_proxy(OnDismiss)):
                    def onDismiss(self, dialog):
                        closed.set()

                dialog = Dialog(activity)
                dialog.requestWindowFeature(1)
                dialog.setContentView(web)
                dialog.setCanceledOnTouchOutside(False)
                dialog.setOnCancelListener(Cancel())
                dialog.setOnDismissListener(Dismiss())
                self._dialog = dialog

                dialog.show()
                try:
                    window = dialog.getWindow()
                    window.setBackgroundDrawable(ColorDrawable(0))
                    lp = LayoutParams.MATCH_PARENT
                    window.setLayout(lp, lp)
                    window.setGravity(Gravity.FILL)
                    window.setFlags(LayoutParams.FLAG_FULLSCREEN, LayoutParams.FLAG_FULLSCREEN)
                except Exception as e:
                    print('[51吃瓜] 弹窗尺寸设置失败: %s' % e)
                    try:
                        metrics = activity.getResources().getDisplayMetrics()
                        dialog.getWindow().setLayout(metrics.widthPixels, metrics.heightPixels)
                    except Exception:
                        pass
                state['shown'] = True

                if clean_html:
                    try:
                        web.loadDataWithBaseURL(base_url, clean_html, 'text/html', 'utf-8', None)
                    except Exception:
                        web.loadDataWithBaseURL(base_url, clean_html, 'text/html', 'UTF-8', None)
                else:
                    try:
                        from java.util import HashMap
                        h = HashMap()
                        h.put('Referer', url)
                        web.loadUrl(url, h)
                    except Exception:
                        web.loadUrl(url)

                js_text = self._popup_js()
                poll = {'ticks': 0}

                class _Noop(dynamic_proxy(ValueCallback)):
                    def onReceiveValue(self, value):
                        return None

                injected = {'cb': None}
                try:
                    injected['cb'] = _Noop()
                except Exception:
                    injected['cb'] = None

                class Injector(dynamic_proxy(Runnable)):
                    def run(self):
                        poll['ticks'] += 1
                        if poll['ticks'] > 40 or closed.is_set():
                            return
                        ok_run = False
                        try:
                            web.evaluateJavascript(js_text, injected['cb'])
                            ok_run = True
                        except Exception:
                            ok_run = False
                        if not ok_run:
                            try:
                                web.loadUrl('javascript:' + js_text)
                            except Exception:
                                pass
                        try:
                            if self._ui_handler is not None:
                                self._ui_handler.postDelayed(self, 900)
                        except Exception:
                            pass

                if self._ui_handler is not None:
                    self._ui_handler.postDelayed(Injector(), 900)
            except Exception as e:
                state['err'] = '%s: %s' % (type(e).__name__, e)
                print('[51吃瓜] 弹窗创建失败: %s' % e)
                try:
                    if self._dialog is not None:
                        self._dialog.dismiss()
                except Exception:
                    pass
                closed.set()

        if not self._ui(build, 30):
            state['err'] = state['err'] or '_ui 投递失败'
            closed.set()

        timed_out = not closed.wait(180)
        if timed_out:
            return bool(state['shown']), ''

        def cleanup():
            try:
                if self._webview is not None:
                    self._webview.stopLoading()
                    self._webview.destroy()
            except Exception:
                pass
            try:
                if self._dialog is not None:
                    self._dialog.dismiss()
            except Exception:
                pass
            self._webview = None
            self._dialog = None

        self._ui(cleanup, 10)
        if state['shown']:
            return True, ''
        return False, (state['err'] or '弹窗未能显示')
