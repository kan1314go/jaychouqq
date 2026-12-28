# -*- coding: utf-8 -*-
"""
    1. 站点形态
       Flutter APK 逆向的 API 型成人源，代號命名。
       分類靜態硬編碼，homeContent 零網路。
       列表、詳情、搜索走業務 API POST。
       播放為相對 m3u8 路徑拼 CDN 線路。
       非視頻區同收：商品、演員、文章、漫畫、動漫/短劇章節、小說，
       分別走 pics://、novel://、章節 m3u8 與外鏈，不套視頻邏輯。
    2. 播放鏈路
       啟動配置域名發現取業務基址，失效時多主機重試。
       RSA 登錄取 token，code 6 時清 token 重登一次。
       帳號必須持久：mac 設備碼存 host cache（只存設備碼，
       token 不落盤），跨實例共享 token/金幣/VIP 狀態。
       每實例隨機 mac 等於每天新帳號，簽到永遠只拿首日
       VIP、金幣永遠 0，金幣項永遠預覽（2026-12-25 實機
       回報根因）。官方 App 帳號持久，靠簽到累積金幣解鎖。
       登錄後每日簽到 activity/usersign：首日 giveVip=1 天，
       vipFlag 變真後 payType=4 區（mt2/mt25/mt9 章節）由
       10 秒預覽變正片，時長與標稱對賬一致（實測）。
       簽到排程第 2/3/5/6/8 天給金幣 2/4/5/7/9（合計 27），
       其餘多為 VIP 天數；每日登錄任務另領 3 積分，
       積分滿 30 且 VIP 已過期時兌換 VIP 1 天。
       未簽到時服務端把 videoUrl 換成預覽路徑（檔名帶
       _preview、清單約 10 秒），剝後綴回 401，不要試。
       payType=2（視頻）與 payType=5（文章）為金幣項，
       goldPayUnit 為價格（實測 2~10 幣）：詳情遇預覽且
       金幣足夠時自動 media/purchase 解鎖再重拉詳情取正片，
       金幣不足才保留預覽並在 remarks 標價格；
       payType=1 免費項本來就是正片。
       詳情取相對播放路徑，線路來自 CDN 線路組接口加備用線路。
       清單走 localProxy，解 gzip 並改寫分片與 KEY 為絕對地址。
       清單佔位符 {cdn} 與 {sign} 在代理內按清單 URL 替換。
       判據為 EXTINF 總時長與標稱時長對賬一致、無 discontinuity。
       坑在清單帶 gzip Content-Encoding，宿主不解壓會起播超時。
    3. 列表解析手法
       API 響應為引號包裹的 base64 AES-256-ECB 密文。
       解密優先用 Crypto，缺失時內嵌純 Python AES 兜底。
       列表字段 dataList 與 total，卡片按子物件分流：
       video、article、actor、product、comicVo 五種形態。
       標題、封面同源，preview 標記寫入 remarks（簽到後
       只剩金幣項為真，屬真預覽保留標記）。
       漫畫/動漫/小說走 comic 列表接口，comicType 等於 mediaType，
       secondCategoryId 定分區、thirdCategoryId 定三級篩選，
       排序用 orderType，sortType 實測無效不要用。
       章節列表不帶 sortType 為正序，帶了變倒序。
       漫畫章節內容檔為逗號分隔圖片路徑，小說/文章內容檔為 HTML，
       都在 CDN 上按相對路徑取，圖片實拉為 JPEG 無防盜鏈。
       文章 picUrl、演員圖片/視頻字段為 JSON 陣列字串，先解析再用。
    4. 分類手法
       type_id 為二級分類 id 加 mediaType，舊分類 id 不變。
       靜態硬編碼 44 個分類：視頻 29 含每日更新聚合專頁，
       非視頻 15（商品 6、演員 1、文章 5、漫畫/動漫/短劇/小說各 1 區，
       動漫區含短劇章節）。2026-12-25 新包（v9.9.9）分類樹重拉：
       新增商品區 2 個入列，短劇專區新節點 listAll 池為 0 不入列；
       遊戲專頁分類 listPage total=0、listAll 預覽池出片，走池兜底。
       mediaType 1、2、25 視頻，3、23 文章，4 演員，6 商品，
       8 漫畫，9 動漫/短劇章節視頻，10 小說。
       漫畫四區三級分類作篩選組，空三級已排除。
       分類樹變化時重拉全部分類並按 listPage total 重建。
    5. 典型故障與定位
       分類空列表先查基址域名發現與 macct、ver、os 頭。
       code 6 先查 token 是否過期與登錄 tips 公式。
       整區只播 10 秒預覽先查簽到是否成功（vipFlag），
       簽到失敗回退預覽但列表詳情仍可用，不要整源報錯。
       只有金幣項預覽先查帳號是否持久（mac cache 是否生效）、
       簽到天數與金幣餘額、purchase 是否成功（code 5100 為
       金幣不足）；新帳號首日金幣 0，金幣項預覽屬正常，
       簽到第 2 天起有幣後詳情自動解鎖。
       起播超時先查清單 gzip、佔位符替換與線路分片存活。
       海報 403 多為單條內容源站缺失，換條目對照再判。
       漫畫區空列表先查 comic 接口 merchantAcct 與 comicType，
       缺 merchantAcct 回 code 1，categoryId 字段不篩選。
       章節倒序先查 pageChapter 是否誤帶 sortType。
       圖片打不開先查內容檔路徑與 CDN 線路，逐線換 host 重試。
       官方搜索實測忽略關鍵詞回熱門、comic 搜索回 500，
       搜索走全分類首頁本地池標題匹配排最前，官方結果附後，
       池覆蓋全分類首頁，官方恢復需改回接口搜索。
    6. 約束
       成人源代號命名，分類名、標題、簽名 URL 不入回報。
       搜索關鍵詞原樣傳站點，不做繁簡轉換。
       播放相對路徑含簽名 query 有時效，不長期緩存直鏈。
       非視頻 parse 恒 0，pics 用雙 & 分隔、novel 載荷 JSON 化。
       無廣告證據，AdFilter 使用 none，不套清洗。
    """

import json
import base64
import re
import time
import hashlib
import uuid
import gzip
import random
import threading
from urllib.parse import quote, unquote, urljoin
from base.spider import Spider as BaseSpider

try:
    from Crypto.Cipher import AES as _AES
    from Crypto.Util.Padding import unpad as _unpad
except Exception:
    try:
        from Cryptodome.Cipher import AES as _AES
        from Cryptodome.Util.Padding import unpad as _unpad
    except Exception:
        _AES = None

_CLASSES = [{'type_id': '1906694042320699392|1', 'type_name': '原创'}, {'type_id': '9765512130815107083|1', 'type_name': '精选'}, {'type_id': '2124518602347311104|1', 'type_name': '少女'}, {'type_id': '1849398040399720448|1', 'type_name': '乱伦'}, {'type_id': '1913440285789954048|1', 'type_name': 'AI短剧'}, {'type_id': '9765512130810912774|1', 'type_name': '国产'}, {'type_id': '9765512130810912817|1', 'type_name': '网黄'}, {'type_id': '1903034622701494272|1', 'type_name': '日韩'}, {'type_id': '1902578440494399488|1', 'type_name': '传媒'}, {'type_id': '9765512130806718489|1', 'type_name': '欧美'}, {'type_id': '1906976894405861376|1', 'type_name': '综艺'}, {'type_id': 'newUpdate|1', 'type_name': '最新'}, {'type_id': '1905188251126087680|2', 'type_name': 'VIP专属'}, {'type_id': '1905171908987887616|2', 'type_name': '极品'}, {'type_id': '1905120099692331008|2', 'type_name': '萝莉'}, {'type_id': '9765512130806718527|2', 'type_name': '推荐'}, {'type_id': '1905169161591422976|2', 'type_name': '母狗'}, {'type_id': '1904367170281431040|2', 'type_name': '抖阴'}, {'type_id': '1905185556055654400|2', 'type_name': '花季'}, {'type_id': '1904134918534266880|1', 'type_name': '刺激爆款'}, {'type_id': '9765512130806718475|1', 'type_name': '禁忌档口'}, {'type_id': '9765512130806718493|1', 'type_name': '校园霸凌'}, {'type_id': '1904124698376691712|1', 'type_name': '人兽猎奇'}, {'type_id': '1904125549281214464|1', 'type_name': '极度酷刑'}, {'type_id': '1904117597070131200|1', 'type_name': '男同重口'}, {'type_id': '1904113117096280064|1', 'type_name': 'N号房'}, {'type_id': '2133753181690400768|25', 'type_name': '精选'}, {'type_id': '2133752821475184640|25', 'type_name': '最近更新'}, {'type_id': '1902218369988001792|6', 'type_name': '附近'}, {'type_id': '9765512130810912825|6', 'type_name': '赚币'}, {'type_id': '1907067920662200320|6', 'type_name': '女神'}, {'type_id': '9765512130802524203|3', 'type_name': '圈子'}, {'type_id': '2127606957582483456|3', 'type_name': '海角乱伦'}, {'type_id': '1902216895162548224|9', 'type_name': '蜜桃影院'}, {'type_id': '1902207286594207744|9', 'type_name': '动漫'}, {'type_id': '1902203782547398656|10', 'type_name': '小说'}, {'type_id': '1902200704321945600|8', 'type_name': '漫画'}]
_THIRD_FILTERS = {'1902216895162548224|9': [{'n': '全部', 'v': ''}, {'n': '热门电影', 'v': '1902217317704704000'}, {'n': '动作', 'v': '1907637459453239296'}, {'n': '科幻', 'v': '1907636739511779328'}, {'n': '灾难', 'v': '1907657423193964544'}, {'n': '恐怖', 'v': '1907654427283578880'}, {'n': '惊悚', 'v': '1907651724711395328'}, {'n': '冒险', 'v': '1907643537803722752'}, {'n': '奇幻', 'v': '1907641974311116800'}, {'n': '武侠', 'v': '1907641522471608320'}, {'n': '悬疑', 'v': '1907638035023724544'}, {'n': '国产', 'v': '1907637789991993344'}, {'n': '喜剧', 'v': '1907633614936145920'}, {'n': '短剧', 'v': '1902217491697131520'}, {'n': '网剧', 'v': '1902217181364191232'}], '1902207286594207744|9': [{'n': '全部', 'v': ''}, {'n': '里番', 'v': '1902207718461186048'}, {'n': '泡面番', 'v': '1902207462281904128'}, {'n': '国漫', 'v': '1902209369385795584'}, {'n': '3D', 'v': '1902207809951539200'}, {'n': '原神', 'v': '1902209752870592512'}, {'n': '対魔忍', 'v': '1902261888614572032'}, {'n': '不良人', 'v': '1902261732490108928'}, {'n': '完美世界', 'v': '1902260540896616448'}, {'n': '王者荣耀', 'v': '1902260221127188480'}, {'n': '守望先锋', 'v': '1902259732071227392'}, {'n': '穿越火线', 'v': '1902259475542933504'}, {'n': '斗罗大陆', 'v': '1902258642030338048'}, {'n': '斗破苍穹', 'v': '1902258530822561792'}, {'n': '最终幻想', 'v': '1902258426674216960'}, {'n': '尼尔机械纪元', 'v': '1902258306137423872'}, {'n': '我的英雄学院', 'v': '1902258197719326720'}, {'n': '2D同人', 'v': '1902257898862583808'}, {'n': '同人志', 'v': '1902257743062646784'}, {'n': '巨乳', 'v': '1902257488038895616'}, {'n': '校园', 'v': '1902257345944264704'}, {'n': '熟女', 'v': '1902257103825551360'}, {'n': '萝莉', 'v': '1902257006557962240'}, {'n': '兄妹', 'v': '1902256881232273408'}, {'n': '后宫', 'v': '1902256723379642368'}, {'n': '母狗', 'v': '1902256640915316736'}, {'n': '强奸', 'v': '1902256564575207424'}, {'n': '触手', 'v': '1902256346701668352'}, {'n': '人妻', 'v': '1902256239167635456'}, {'n': '恋母', 'v': '1902256026552123392'}, {'n': '催眠', 'v': '1902255886964006912'}, {'n': '乱伦', 'v': '1902255718147465216'}, {'n': '圣诞夜', 'v': '1902255637030043648'}, {'n': '奴隶/性奴', 'v': '1902255223300964352'}, {'n': '姐弟/御姐', 'v': '1902254813781704704'}, {'n': '捆绑/束缚', 'v': '1902254498808299520'}], '1902203782547398656|10': [{'n': '全部', 'v': ''}, {'n': '人气榜', 'v': '1902206088899002368'}, {'n': '校园生活', 'v': '1902265825167687680'}, {'n': '家庭乱伦', 'v': '1902265970603032576'}, {'n': '职场恋情', 'v': '1902255797302370304'}, {'n': '都市激情', 'v': '1902204376378523648'}, {'n': '多人群交', 'v': '1902266461439410176'}, {'n': '明星淫乱', 'v': '1902265498689773568'}, {'n': '人妻少妇', 'v': '1902265411649691648'}, {'n': '强暴性虐', 'v': '1902265130077675520'}, {'n': '古典玄幻', 'v': '1902207632788447232'}, {'n': '圣诞系列', 'v': '1902206282843619328'}, {'n': '穿越重生', 'v': '1902205955728965632'}, {'n': '动漫同人', 'v': '1902203919068102656'}], '1902200704321945600|8': [{'n': '全部', 'v': ''}, {'n': '热门榜', 'v': '1902271856474497024'}, {'n': '单行本', 'v': '1902271294299766784'}, {'n': '新漫', 'v': '1902271951407906816'}, {'n': '日漫', 'v': '1902271704539561984'}, {'n': '国漫', 'v': '1902271506456051712'}, {'n': '韩漫', 'v': '1902271418557284352'}, {'n': '原神', 'v': '1904444322433400832'}, {'n': '海贼王', 'v': '1904427287380951040'}, {'n': '火影忍者', 'v': '1904437662107213824'}, {'n': '同人志', 'v': '1902271153790279680'}, {'n': '東方Project', 'v': '1904530000110911488'}, {'n': '港台', 'v': '1986269985094803456'}, {'n': '肉番', 'v': '1902270618094075904'}, {'n': '触手', 'v': '1902270509691404288'}, {'n': '短篇', 'v': '1902270367794487296'}, {'n': '剧情', 'v': '1902270257962328064'}, {'n': '肛交', 'v': '1902270101539954688'}, {'n': '兄妹', 'v': '1902269792340475904'}, {'n': '熟女', 'v': '1902269676778594304'}, {'n': '人妻', 'v': '1902269567891947520'}, {'n': '母女', 'v': '1902269328827523072'}, {'n': '调教', 'v': '1902268820469604352'}, {'n': '姐弟恋', 'v': '1902268709794504704'}, {'n': '巨乳', 'v': '1902268625207975936'}, {'n': '反差', 'v': '1902268536070930432'}, {'n': '后宫', 'v': '1902268192024756224'}, {'n': '乱伦', 'v': '1902267870035542016'}, {'n': '出柜', 'v': '1902267773189644288'}, {'n': '恐怖重口', 'v': '1902267664922378240'}, {'n': 'CG', 'v': '1902267332921827328'}, {'n': '3D漫画', 'v': '1902267222235824128'}, {'n': '超级英雄', 'v': '1902201086813577216'}]}
_CDN = ['k6keqfg4.com', 'g2fd8mqj.com', 'sttv2sy6.com', '7vjy56dd.com', '15.165.223.248', '52.68.119.87', '4x4zn6dq.com', 'sv8c3673.com', '3.38.102.153']
_BASE0 = 'https://52.76.229.113/front/'
_RESP_KEY = 'GcgzsKdDZTumABNz7uujrCfPIk9TQ355'
_CHAN = '5KN9E774'
_RSA_N = int('0xa0b07f36b2d6c251a1357d3b28b54d04d87594f6e433e3de8d14a8238c7067073aa4f58b58728c0d17168ecfa1b94376f0e63ffed3e8800f9f3f9fdf443631648a98ae96edf4791894a4751517273e109d7814b2885cd92c4164ee022bc290861c0cd3f8da29f59f28dd5eba69b3b92508c9bd31e033f0c9be93daf5306549b1', 16)
_SORTS = ["SORT_PUBLISH_WEIGHT", "SORT_PUBLISH", "SORT_VIEW", "SORT_FAVOR"]

def _gf_mul(a, b):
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

def _sboxes():
    inv = [0] * 256
    for i in range(1, 256):
        for j in range(1, 256):
            if _gf_mul(i, j) == 1:
                inv[i] = j
                break
    sbox = [0] * 256
    for i in range(256):
        x = inv[i]
        s = x
        for r in (1, 2, 3, 4):
            s ^= ((x << r) | (x >> (8 - r))) & 0xFF
        sbox[i] = (s ^ 0x63) & 0xFF
    isbox = [0] * 256
    for i, v in enumerate(sbox):
        isbox[v] = i
    return sbox, isbox

_SBOX, _ISBOX = _sboxes()
_RCON = [1, 2, 4, 8, 16, 32, 64, 128, 27, 54, 108, 216, 171, 77]

def _key_expand(key):
    nk = len(key) // 4
    nr = nk + 6
    w = [list(key[i:i + 4]) for i in range(0, len(key), 4)]
    for i in range(nk, 4 * (nr + 1)):
        t = list(w[i - 1])
        if i % nk == 0:
            t = [_SBOX[t[1]] ^ _RCON[i // nk - 1], _SBOX[t[2]], _SBOX[t[3]], _SBOX[t[0]]]
        elif nk > 6 and i % nk == 4:
            t = [_SBOX[x] for x in t]
        w.append([w[i - nk][j] ^ t[j] for j in range(4)])
    return w, nr

def _aes_ecb_decrypt(key, data):
    if _AES is not None:
        return _unpad(_AES.new(key, _AES.MODE_ECB).decrypt(data), 16)
    w, nr = _key_expand(key)
    out = bytearray()
    for off in range(0, len(data), 16):
        s = [[data[off + c * 4 + r] for c in range(4)] for r in range(4)]
        def add_rk(rnd):
            for c in range(4):
                for r in range(4):
                    s[r][c] ^= w[rnd * 4 + c][r]
        add_rk(nr)
        for rnd in range(nr - 1, 0, -1):
            for r in range(4):
                row = [_ISBOX[s[r][c]] for c in range(4)]
                row = row[-r:] + row[:-r] if r else row
                for c in range(4):
                    s[r][c] = row[c]
            add_rk(rnd)
            for c in range(4):
                a = [s[r][c] for r in range(4)]
                s[0][c] = _gf_mul(a[0], 14) ^ _gf_mul(a[1], 11) ^ _gf_mul(a[2], 13) ^ _gf_mul(a[3], 9)
                s[1][c] = _gf_mul(a[0], 9) ^ _gf_mul(a[1], 14) ^ _gf_mul(a[2], 11) ^ _gf_mul(a[3], 13)
                s[2][c] = _gf_mul(a[0], 13) ^ _gf_mul(a[1], 9) ^ _gf_mul(a[2], 14) ^ _gf_mul(a[3], 11)
                s[3][c] = _gf_mul(a[0], 11) ^ _gf_mul(a[1], 13) ^ _gf_mul(a[2], 9) ^ _gf_mul(a[3], 14)
        for r in range(4):
            row = [_ISBOX[s[r][c]] for c in range(4)]
            row = row[-r:] + row[:-r] if r else row
            for c in range(4):
                s[r][c] = row[c]
        add_rk(0)
        for c in range(4):
            for r in range(4):
                out.append(s[r][c])
    pad = out[-1]
    return bytes(out[:-pad]) if 0 < pad <= 16 else bytes(out)


class Spider(BaseSpider):
    # 跨實例共享帳號狀態：宿主每介面新建實例時不重登錄、
    # 不丟金幣/VIP 狀態；mac 另存 host cache 跨進程持久，
    # token 只在記憶體，不落盤（法則38）
    _acct = {"mac": "", "token": "", "base": "", "signed_day": "",
             "points_day": "", "coin": None, "vip": False}
    _acct_lock = threading.Lock()

    def __init__(self):
        self.extend = ""
        self.classes = _CLASSES
        self.filters = {}
        for c in self.classes:
            groups = [{"key": "sort", "name": "排序", "value": [{"n": "综合", "v": _SORTS[0]}, {"n": "最新", "v": _SORTS[1]}, {"n": "播放", "v": _SORTS[2]}, {"n": "收藏", "v": _SORTS[3]}]}]
            if c["type_id"] in _THIRD_FILTERS:
                groups.append({"key": "third", "name": "分类", "value": _THIRD_FILTERS[c["type_id"]]})
            self.filters[c["type_id"]] = groups
        self._base = Spider._acct.get("base") or ""
        self._token = Spider._acct.get("token") or ""
        self._mac = self._persistent_mac()
        self._pool = None
        self._lines = None
        self._pool_at = 0
        self._search_pool = None
        self._search_pool_at = 0
        self._signed = False
        self._login_lock = Spider._acct_lock
        self._seg_host = {}

    def _persistent_mac(self):
        # 設備碼持久化是金幣累積的前提：隨機 mac 每天新帳號，
        # 簽到永遠首日、金幣永遠 0，金幣項永遠預覽
        mac = Spider._acct.get("mac") or ""
        if re.fullmatch(r"[0-9a-f]{16}", mac):
            return mac
        try:
            v = self.getCache("sf62_mac")
            if v and re.fullmatch(r"[0-9a-f]{16}", str(v)):
                Spider._acct["mac"] = str(v)
                return str(v)
        except Exception:
            pass
        mac = hashlib.md5(uuid.uuid4().bytes).hexdigest()[:16]
        Spider._acct["mac"] = mac
        try:
            self.setCache("sf62_mac", mac)
        except Exception:
            pass
        return mac

    def getName(self):
        return "sf62"

    def getDependence(self):
        return []

    def init(self, extend=""):
        self.extend = extend or ""

    @staticmethod
    def _parse_extend(extend):
        if not extend:
            return {}
        if isinstance(extend, dict):
            return extend
        s = str(extend).strip().strip("{}")
        out = {}
        for part in re.split(r"[,;]", s):
            if "=" in part:
                k, v = part.split("=", 1)
                out[k.strip().strip("\"'")] = v.strip().strip("\"'")
        return out

    def _headers(self, token=False):
        h = {"Accept": "application/json,*/*", "Content-Type": "application/json; charset=UTF-8",
             "os": "android", "ver": "1.1.4", "macct": "sf62", "sid": "",
             "client_ts": str(int(time.time() * 1000)), "User-Agent": "Dart/3.4 (dart:io)"}
        if token and self._token:
            h["token"] = self._token
        return h

    def _discover_base(self):
        if self._base:
            return self._base
        hosts = ["81.71.101.177:9527", "154.206.237.1:9527", "154.211.35.4:9527",
                 "156.236.39.131:9527", "154.211.32.1:9527"]
        for host in hosts:
            try:
                r = self.fetch("https://" + host + "/sf62/domain/kbbajzbw", headers={"User-Agent": "Dart/3.4 (dart:io)"}, timeout=8)
                # 發現端點回多行密文，每行一個基址，逐行解密取首個可用
                for line in r.text.strip().splitlines():
                    try:
                        pt = _aes_ecb_decrypt(b"gdkuzm3pmhcjhmr3hat6b35jmn7f353s",
                                              base64.b64decode(line.strip())).decode()
                    except Exception:
                        continue
                    if pt.startswith("http"):
                        self._base = pt if pt.endswith("/") else pt + "/"
                        Spider._acct["base"] = self._base
                        return self._base
            except Exception:
                continue
        self._base = _BASE0
        return self._base

    def _post(self, path, body=None, token=False):
        base = self._discover_base()
        r = self.post(base + path, json=body or {}, headers=self._headers(token), timeout=20)
        raw = r.text.strip().strip('"')
        pt = _aes_ecb_decrypt(_RESP_KEY.encode(), base64.b64decode(raw))
        return json.loads(pt.decode("utf-8", "ignore"))

    def _login(self):
        # 併發分類/搜索池會同時觸發登錄，無鎖時多 token 互踢，
        # 簽到可能打在已失效 token 上而整源回退預覽
        with self._login_lock:
            return self._login_locked()

    def _login_locked(self):
        acct = Spider._acct
        if acct.get("token") and acct.get("mac") == self._mac:
            self._token = acct["token"]
        if not self._token:
            os_ = "2"
            plain = {"mac": self._mac, "agentCode": _CHAN,
                     "tips": hashlib.md5(("sf62" + self._mac + os_).encode()).hexdigest(),
                     "os": os_, "trace_id": uuid.uuid4().hex}
            data = json.dumps(plain, separators=(",", ":")).encode()
            out = b""
            for i in range(0, len(data), 117):
                chunk = data[i:i + 117]
                ps_len = 128 - len(chunk) - 3
                ps = bytes(random.randint(1, 255) for _ in range(ps_len))
                em = b"\x00\x02" + ps + b"\x00" + chunk
                out += pow(int.from_bytes(em, "big"), 65537, _RSA_N).to_bytes(128, "big")
            j = self._post("cluser/c/user/mac/login", {"encrypt": base64.b64encode(out).decode()})
            if j.get("code") == 0 and isinstance(j.get("data"), dict):
                self._token = j["data"].get("token") or ""
                acct["token"] = self._token
                acct["mac"] = self._mac
        if self._token:
            self._daily_rewards()
        return self._token

    def _daily_rewards(self):
        # 每日一次：簽到（首日 VIP、後續給金幣/VIP）+ 領已完成
        # 任務積分（每日登錄 3 分）+ 積分兌 VIP 兜底。
        # 任一步失敗不擋列表詳情，明日自動重試
        acct = Spider._acct
        today = time.strftime("%Y%m%d")
        if acct.get("signed_day") == today:
            self._signed = True
            return
        try:
            sj = self._post("activity/usersign", {"merchantAcct": "sf62"}, token=True)
            # code 6003 = 今日已簽到，同樣視為完成
            if sj.get("code") in (0, 6003):
                acct["signed_day"] = today
                self._signed = True
        except Exception:
            pass
        self._refresh_account()
        if acct.get("points_day") != today:
            try:
                tj = self._post("activity/pointmall/getPointTaskProgress",
                                {"merchantAcct": "sf62"}, token=True)
                for t in tj.get("data") or []:
                    if t.get("progressStatus") == 1 and t.get("taskId"):
                        self._post("activity/pointmall/receivePoints",
                                   {"merchantAcct": "sf62", "taskId": t["taskId"],
                                    "taskType": t.get("taskType")}, token=True)
                acct["points_day"] = today
            except Exception:
                pass
        if not acct.get("vip"):
            # VIP 過期且積分足夠時兌換 VIP 1 天（30 積分），
            # 保持 payType=4 區正片不斷檔
            try:
                pj = self._post("activity/pointmall/userGetRemainPoint",
                                {"merchantAcct": "sf62"}, token=True)
                points = int(pj.get("data") or 0)
                if points >= 30:
                    gj = self._post("activity/pointmall/goodsPage",
                                    {"merchantAcct": "sf62", "pageNo": 1, "pageSize": 30},
                                    token=True)
                    for g in (gj.get("data") or {}).get("dataList") or []:
                        if g.get("goodsType") == "vip" and int(g.get("goodsPoints") or 9999) <= points:
                            ej = self._post("activity/pointmall/exchangePoints",
                                            {"merchantAcct": "sf62", "goodsId": g.get("goodsId")},
                                            token=True)
                            if ej.get("code") == 0:
                                self._refresh_account()
                            break
            except Exception:
                pass

    def _refresh_account(self):
        try:
            j = self._post("cluser/c/user/info/get", {}, token=True)
            d = j.get("data") or {}
            if j.get("code") == 0 and d:
                Spider._acct["coin"] = int(d.get("coinBalance") or 0)
                Spider._acct["vip"] = bool(d.get("vipFlag"))
        except Exception:
            pass

    def _try_purchase(self, mid, mt_i, d):
        # 金幣項預覽自動解鎖：金幣足夠才 purchase（code 5100
        # 為金幣不足，不預扣），成功回 True 供呼叫方重拉詳情
        try:
            gold = int((d or {}).get("goldPayUnit") or 0)
        except Exception:
            gold = 0
        if not (d or {}).get("preview") or gold <= 0:
            return False
        acct = Spider._acct
        if acct.get("coin") is None:
            self._login()
            self._refresh_account()
        if (acct.get("coin") or 0) < gold:
            return False
        try:
            j = self._post_auth("media/purchase",
                                {"mediaId": mid, "mediaType": mt_i, "merchantAcct": "sf62"})
        except Exception:
            return False
        if j.get("code") == 0:
            acct["coin"] = max(0, (acct.get("coin") or 0) - gold)
            return True
        if j.get("code") == 5100:
            self._refresh_account()
        return False

    def _post_auth(self, path, body=None):
        self._login()
        j = self._post(path, body, token=True)
        if j.get("code") == 6:
            self._token = ""
            Spider._acct["token"] = ""
            Spider._acct["signed_day"] = ""
            self._login()
            j = self._post(path, body, token=True)
        return j

    def _cdn_lines(self):
        if self._lines:
            return self._lines
        lines = []
        try:
            j = self._post_auth("system/cdnline/getCdnLineGroupByMerAcct", {"merchantAcct": "sf62"})
            for it in j.get("data") or []:
                u = (it.get("cdnLine") or "").strip()
                if u.startswith("http"):
                    lines.append(u.rstrip("/"))
        except Exception:
            pass
        if not lines:
            # API 線路全滅才用 meta 備用 CDN；API 有線時不混入，
            # 備用 host 實測直連不通，混入會在詳情留死線路
            for h in _CDN[:4]:
                lines.append("https://" + h)
        self._lines = lines
        return lines

    def _cover_url(self, cover):
        if not cover:
            return ""
        if cover.startswith("http"):
            return cover
        try:
            base = self._cdn_lines()[0]
        except Exception:
            base = "https://" + _CDN[0]
        return base + (cover if cover.startswith("/") else "/" + cover)

    def homeContent(self, filter):
        return {"class": self.classes, "filters": self.filters if filter else {}}

    def getHomeContent(self, filter):
        return self.homeContent(filter)

    def homeVideoContent(self):
        try:
            items = self._category_items(self.classes[0]["type_id"], 1, _SORTS[0])[0][:12]
        except Exception:
            items = []
        return {"list": items}

    @staticmethod
    def _fmt_dur(sec):
        try:
            sec = int(sec)
        except Exception:
            return ""
        return "%d:%02d" % (sec // 60, sec % 60) if sec < 3600 else "%d:%02d:%02d" % (sec // 3600, sec % 3600 // 60, sec % 60)

    def _card(self, it):
        v = it.get("video") or {}
        a = it.get("article") or {}
        act = it.get("actor") or {}
        p = it.get("product") or {}
        cv = it.get("comicVo") or {}
        title = (v.get("videoTitle") or a.get("articleTitle") or act.get("actorName")
                 or p.get("productName") or cv.get("comicName") or it.get("title") or "")
        cover = self._cover_url(v.get("videoCoverImg") or a.get("articleCoverImg")
                                or act.get("actorCoverImg") or p.get("productIcon")
                                or cv.get("comicCover") or cv.get("chapterCover") or "")
        remarks = self._fmt_dur(v.get("videoDuration"))
        if not remarks and cv:
            remarks = cv.get("chapterCurrentTitle") or ""
        if not remarks and act:
            remarks = act.get("actorStyle") or act.get("actorCity") or ""
        if it.get("preview"):
            gold = it.get("goldPayUnit")
            remarks = (remarks + (" 预览·%s币" % gold if gold else " 预览")).strip()
        return {"vod_id": str(it.get("mediaId")) + "|" + str(it.get("mediaType") or 1),
                "vod_name": title, "vod_pic": cover, "vod_remarks": remarks}

    @staticmethod
    def _has_sub(it):
        return bool(it.get("video") or it.get("article") or it.get("actor")
                    or it.get("product") or it.get("comicVo"))

    def _category_items(self, tid, pg, sort, third=""):
        cid, _, mt = tid.partition("|")
        if cid == "newUpdate":
            pool = self._new_update_pool()
            total = len(pool)
            page_items = pool[(pg - 1) * 30: pg * 30]
            return page_items, total
        mt_i = int(mt or 1)
        if mt_i in (8, 9, 10):
            body = {"secondCategoryId": cid, "comicType": mt_i, "merchantAcct": "sf62",
                    "pageNo": pg, "pageSize": 30, "orderType": sort}
            if third:
                body["thirdCategoryId"] = third
            j = self._post_auth("comic/listMediaByPageAndSortType", body)
        else:
            body = {"categoryId": cid, "mediaType": mt_i, "pageNo": pg, "pageSize": 30, "orderType": sort}
            j = self._post_auth("media/listPageBySecondCategoryId", body)
        d = j.get("data") or {}
        items = [self._card(it) for it in (d.get("dataList") or []) if self._has_sub(it)]
        total = int(d.get("total") or 0)
        if not items and mt_i not in (8, 9, 10):
            # 專頁型分類 listPage total=0 時，listAll 三級組 mediaList
            # 預覽池仍有片（實測遊戲專頁 6 條）；池切片分頁，total 為池大小
            try:
                pj = self._post_auth("media/listAllBySecondCategoryIdNew",
                                     {"categoryId": cid, "mediaType": mt_i})
                pool = []
                for grp in (pj.get("data") or {}).get("dataList") or []:
                    ml = grp.get("mediaList") or []
                    if isinstance(ml, str):
                        try:
                            ml = json.loads(ml)
                        except Exception:
                            ml = []
                    pool.extend(self._card(it) for it in ml if self._has_sub(it))
                if pool:
                    return pool[(pg - 1) * 30: pg * 30], len(pool)
            except Exception:
                pass
        return items, total

    def _new_update_pool(self):
        if self._pool is not None and time.time() - self._pool_at < 600:
            return self._pool
        seen = {}
        tids = [c["type_id"] for c in self.classes
                if not c["type_id"].startswith("newUpdate")
                and c["type_id"].rsplit("|", 1)[-1] in ("1", "2", "25")]
        def _one(tid):
            try:
                return self._category_items(tid, 1, "SORT_PUBLISH")[0]
            except Exception:
                return []
        try:
            from concurrent.futures import ThreadPoolExecutor
            with ThreadPoolExecutor(max_workers=8) as ex:
                results = list(ex.map(_one, tids))
        except Exception:
            results = [_one(t) for t in tids]
        for items in results:
            for it in items:
                seen[it["vod_id"]] = it
        self._pool = list(seen.values())
        self._pool_at = time.time()
        return self._pool

    def categoryContent(self, tid, pg, filter, extend):
        pg = int(pg or 1)
        ext = self._parse_extend(extend)
        sort = ext.get("sort") or _SORTS[0]
        if sort not in _SORTS:
            sort = _SORTS[0]
        items, total = self._category_items(tid, pg, sort, str(ext.get("third") or ""))
        pagecount = (total + 29) // 30 if total else pg
        return {"list": items, "page": pg, "pagecount": pagecount, "limit": 30, "total": total}

    @staticmethod
    def _json_list(val):
        if isinstance(val, list):
            return [str(x) for x in val if x]
        if isinstance(val, str) and val.strip().startswith("["):
            try:
                out = json.loads(val)
                return [str(x) for x in out if x] if isinstance(out, list) else []
            except Exception:
                return []
        return [val] if val else []

    @staticmethod
    def _clean_html_text(html_text):
        t = html_text or ""
        t = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", "", t)
        t = re.sub(r"(?i)<br\s*/?>", "\n", t)
        t = re.sub(r"(?i)</p\s*>", "\n\n", t)
        t = re.sub(r"<[^>]+>", "", t)
        for a, b in (("&nbsp;", " "), ("&amp;", "&"), ("&lt;", "<"), ("&gt;", ">"), ("&quot;", '"')):
            t = t.replace(a, b)
        t = re.sub(r"[ \t\xa0]+", " ", t)
        t = re.sub(r"\n{3,}", "\n\n", t)
        return t.strip()

    def _fetch_cdn_text(self, path):
        if not path:
            return ""
        if path.startswith("http"):
            urls = [path]
        else:
            urls = [base.rstrip("/") + (path if path.startswith("/") else "/" + path)
                    for base in self._cdn_lines()]
        for url in urls[:4]:
            try:
                r = self.fetch(url, headers={"User-Agent": "Dart/3.4 (dart:io)"}, timeout=15)
                if getattr(r, "status_code", 200) == 200 and r.content:
                    return r.content.decode("utf-8", "ignore")
            except Exception:
                continue
        return ""

    def _detail_data(self, mid, mt_i):
        if mt_i in (8, 9, 10):
            j = self._post_auth("comic/comicById", {"comicId": mid, "merchantAcct": "sf62"})
        else:
            j = self._post_auth("media/getMediaById", {"mediaId": mid, "mediaType": mt_i})
        return j.get("data") or {}

    def detailContent(self, ids):
        if isinstance(ids, (list, tuple)):
            ids = ids[0] if ids else ""
        if isinstance(ids, bytes):
            ids = ids.decode("utf-8", "ignore")
        mid, _, mt = str(ids).partition("|")
        try:
            mt_i = int(mt or 1)
        except Exception:
            mt_i = 1
        d = self._detail_data(mid, mt_i)
        if self._try_purchase(mid, mt_i, d):
            # 解鎖後重拉詳情，videoUrl 由預覽路徑換正片路徑
            d = self._detail_data(mid, mt_i)
        vod = {"vod_id": str(ids), "vod_name": "", "vod_pic": "", "vod_remarks": "",
               "vod_content": "", "vod_play_from": "", "vod_play_url": ""}
        if mt_i in (8, 9, 10):
            cv = d.get("comicVo") or {}
            vod["vod_name"] = cv.get("comicName") or ""
            vod["vod_pic"] = self._cover_url(cv.get("comicCover") or cv.get("chapterCover") or "")
            vod["vod_remarks"] = cv.get("chapterCurrentTitle") or ""
            if d.get("preview"):
                vod["vod_remarks"] = (vod["vod_remarks"] + " 预览").strip()
            vod["vod_content"] = cv.get("comicDesc") or ""
            chapters = []
            for pg in range(1, 51):
                j = self._post_auth("comic/pageChapterByComicId",
                                    {"comicId": mid, "pageNo": pg, "pageSize": 9999, "merchantAcct": "sf62"})
                cd = j.get("data") or {}
                batch = cd.get("dataList") or []
                chapters.extend(batch)
                if len(chapters) >= int(cd.get("total") or 0) or not batch:
                    break
            names = {8: "漫画", 9: "播放", 10: "章节"}
            eps = []
            for ch in chapters:
                label = (ch.get("chapterName") or ("第%s章" % ch.get("chapterSeq"))).replace("$", " ").replace("#", " ")
                eps.append("%s$ch@@%s|%d" % (label, ch.get("chapterId"), mt_i))
            if eps:
                vod["vod_play_from"] = names[mt_i]
                vod["vod_play_url"] = "#".join(eps)
            return {"list": [vod]}
        if mt_i in (3, 23):
            a = d.get("article") or {}
            vod["vod_name"] = a.get("articleTitle") or ""
            vod["vod_pic"] = self._cover_url(a.get("articleCoverImg") or "")
            vod["vod_content"] = a.get("articleDescription") or ""
            vod["vod_remarks"] = ("预览·%s币" % d.get("goldPayUnit") if d.get("goldPayUnit") else "预览") if d.get("preview") else ""
            lines, urls = [], []
            if self._json_list(a.get("picUrl")) or a.get("content"):
                lines.append("图文")
                urls.append("浏览图片$art_pic@@%s|%d" % (mid, mt_i))
            if a.get("content"):
                lines.append("正文")
                urls.append("阅读正文$art_txt@@%s|%d" % (mid, mt_i))
            vids = self._json_list(a.get("videoUrl"))
            if vids:
                lines.append("视频")
                urls.append("#".join("播放%d$art_vid@@%s|%d|%d" % (i + 1, mid, mt_i, i)
                                      for i in range(len(vids))))
            vod["vod_play_from"] = "$$$".join(lines)
            vod["vod_play_url"] = "$$$".join(urls)
            return {"list": [vod]}
        if mt_i == 4:
            act = d.get("actor") or {}
            vod["vod_name"] = act.get("actorName") or ""
            vod["vod_pic"] = self._cover_url(act.get("actorCoverImg") or "")
            vod["vod_remarks"] = act.get("actorStyle") or act.get("actorCity") or ""
            vod["vod_content"] = act.get("actorServiceDetail") or ""
            lines, urls = [], []
            vids = self._json_list(act.get("actorVideoUrl"))
            if vids:
                lines.append("视频")
                urls.append("#".join("播放%d$act_vid@@%s|%d" % (i + 1, mid, i)
                                      for i in range(len(vids))))
            if self._json_list(act.get("actorPicUrl")):
                lines.append("图片")
                urls.append("浏览图片$act_pic@@%s" % mid)
            vod["vod_play_from"] = "$$$".join(lines)
            vod["vod_play_url"] = "$$$".join(urls)
            return {"list": [vod]}
        if mt_i == 6:
            p = d.get("product") or {}
            vod["vod_name"] = p.get("productName") or ""
            vod["vod_pic"] = self._cover_url(p.get("productIcon") or "")
            vod["vod_content"] = p.get("productDetail") or ""
            lines, urls = [], []
            if p.get("productIcon"):
                lines.append("图片")
                urls.append("浏览图片$prod_pic@@%s" % mid)
            if p.get("productUrl"):
                lines.append("外链")
                urls.append("打开链接$prod_ext@@%s" % mid)
            vod["vod_play_from"] = "$$$".join(lines)
            vod["vod_play_url"] = "$$$".join(urls)
            return {"list": [vod]}
        v = d.get("video") or {}
        vod["vod_name"] = v.get("videoTitle") or ""
        vod["vod_pic"] = self._cover_url(v.get("videoCoverImg") or "")
        vod["vod_remarks"] = self._fmt_dur(v.get("videoDuration")) + ((" 预览·%s币" % d.get("goldPayUnit") if d.get("goldPayUnit") else " 预览") if d.get("preview") else "")
        vod["vod_content"] = v.get("videoDescription") or ""
        rel = v.get("videoUrl") or v.get("videoPreviewUrl") or ""
        names, urls = [], []
        for i, base in enumerate(self._cdn_lines()):
            names.append("线路%d" % (i + 1))
            urls.append("播放$" + quote(rel, safe="") + "@" + quote(base, safe=""))
        vod["vod_play_from"] = "$$$".join(names)
        vod["vod_play_url"] = "$$$".join(urls)
        return {"list": [vod]}

    def searchContent(self, key, quick, pg="1"):
        pg = int(pg or 1)

        def _official(mt_i):
            try:
                j = self._post_auth("media/listMediaBySearchType",
                                    {"searchKeyword": key, "pageNo": pg, "pageSize": 30,
                                     "merchantAcct": "sf62", "mediaType": mt_i})
                d = j.get("data") or {}
                return [self._card(it) for it in (d.get("dataList") or []) if self._has_sub(it)], int(d.get("total") or 0)
            except Exception:
                return [], 0

        def _pool_matches():
            # 官方搜索實測忽略關鍵詞回熱門、comic 搜索回 500，
            # 本地池標題匹配排最前，池覆蓋全分類首頁並緩存 10 分鐘
            if self._search_pool is None or time.time() - self._search_pool_at >= 600:
                def _one(tid):
                    try:
                        return self._category_items(tid, 1, _SORTS[0])[0]
                    except Exception:
                        return []
                tids = [c["type_id"] for c in self.classes
                        if not c["type_id"].startswith("newUpdate")]
                try:
                    from concurrent.futures import ThreadPoolExecutor
                    with ThreadPoolExecutor(max_workers=8) as ex:
                        batches = list(ex.map(_one, tids))
                except Exception:
                    batches = [_one(t) for t in tids]
                pool, seen_ids = [], set()
                for batch in batches:
                    for it in batch:
                        if it["vod_id"] not in seen_ids:
                            seen_ids.add(it["vod_id"])
                            pool.append(it)
                self._search_pool = pool
                self._search_pool_at = time.time()
            return [it for it in self._search_pool if key and key in (it.get("vod_name") or "")]

        jobs = [("official", mt_i) for mt_i in (1, 3, 4)]
        if pg == 1:
            jobs = [("pool", "all")] + jobs
        results = {}
        try:
            from concurrent.futures import ThreadPoolExecutor
            with ThreadPoolExecutor(max_workers=8) as ex:
                futs = {ex.submit(_official if kind == "official" else (lambda _a: _pool_matches()), arg): (kind, arg)
                        for kind, arg in jobs}
                for fut, ka in futs.items():
                    results[ka] = fut.result()
        except Exception:
            for kind, arg in jobs:
                results[(kind, arg)] = _official(arg) if kind == "official" else _pool_matches()
        items, total, seen = [], 0, set()
        for kind, arg in jobs:
            res = results.get((kind, arg))
            if res is None:
                res = ([], 0) if kind == "official" else []
            batch, batch_total = res if kind == "official" else (res, len(res))
            total += batch_total
            for it in batch:
                if it["vod_id"] not in seen:
                    seen.add(it["vod_id"])
                    items.append(it)
        return {"list": items, "page": pg, "pagecount": (total + 29) // 30 if total else pg,
                "limit": 30, "total": total}

    def _proxy_m3u8(self, rel, base=None):
        base = base or self._cdn_lines()[0]
        if rel.startswith("http"):
            url = rel
        else:
            url = base.rstrip("/") + (rel if rel.startswith("/") else "/" + rel)
        proxy = self.getProxyUrl()
        sep = "&" if "?" in proxy else "?"
        do = "" if "do=py" in proxy else "do=py&"
        return {"parse": 0, "url": proxy + sep + do + "file=index.m3u8&url=" + quote(url, safe=""),
                "header": {"User-Agent": "Dart/3.4 (dart:io)"}}

    def _pics_payload(self, paths):
        imgs, seen = [], set()
        for p in paths:
            u = p if p.startswith("http") else self._cover_url(p)
            if u and u not in seen:
                seen.add(u)
                imgs.append(u)
        if not imgs:
            return {"parse": 0, "url": "", "header": {}, "msg": "未提取到图片"}
        return {"parse": 0, "url": "pics://" + "&&".join(imgs),
                "header": {"User-Agent": "Dart/3.4 (dart:io)", "Referer": self._cdn_lines()[0] + "/"}}

    def _novel_payload(self, title, html_text):
        content = self._clean_html_text(html_text)
        return {"parse": 0,
                "url": "novel://" + json.dumps({"title": title or "", "content": content}, ensure_ascii=False),
                "header": {"User-Agent": "Dart/3.4 (dart:io)"}}

    def playerContent(self, flag, id, vipFlags):
        pid = str(id)
        if pid.startswith("ch@@"):
            chapter_id, _, mt = pid[4:].partition("|")
            mt_i = int(mt or 8)
            j = self._post_auth("comic/chapterById", {"chapterId": chapter_id, "merchantAcct": "sf62"})
            if self._try_purchase(chapter_id, mt_i, j.get("data") or {}):
                j = self._post_auth("comic/chapterById", {"chapterId": chapter_id, "merchantAcct": "sf62"})
            ch = (j.get("data") or {}).get("chapterVo") or {}
            content = ch.get("chapterContent") or ""
            if mt_i == 9:
                return self._proxy_m3u8(content or ch.get("previewUrl") or "")
            text = self._fetch_cdn_text(content)
            if mt_i == 8:
                paths = [p.strip() for p in text.split(",") if p.strip().startswith("/")]
                if not paths:
                    paths = re.findall(r"/[A-Za-z0-9_\-./]+", text)
                return self._pics_payload(paths)
            return self._novel_payload(ch.get("chapterName") or ch.get("comicName") or "", text)
        if pid.startswith(("art_pic@@", "art_txt@@", "art_vid@@")):
            mode = pid[:7]
            rest = pid[9:]
            parts = rest.split("|")
            mid, mt_i = parts[0], int(parts[1] or 3)
            a = (self._detail_data(mid, mt_i).get("article") or {})
            if mode == "art_vid":
                vids = self._json_list(a.get("videoUrl"))
                idx = int(parts[2]) if len(parts) > 2 else 0
                return self._proxy_m3u8(vids[idx] if idx < len(vids) else "")
            text = self._fetch_cdn_text(a.get("content") or "")
            if mode == "art_txt":
                return self._novel_payload(a.get("articleTitle") or "", text or a.get("articleDescription") or "")
            paths = self._json_list(a.get("picUrl"))
            if not paths:
                # 正文圖帶多一層前綴目錄會 404，剝首段後才是 CDN 路徑；
                # picUrl 存在時正文圖為同圖異名，不併入避免重複
                srcs = re.findall(r'<img[^>]+src=["\']([^"\']+)["\']', text, re.I)
                paths = [re.sub(r"^/?[^/]+(?=/)", "", p) for p in srcs]
            return self._pics_payload(paths)
        if pid.startswith(("act_pic@@", "act_vid@@")):
            mode = pid[:7]
            parts = pid[9:].split("|")
            act = (self._detail_data(parts[0], 4).get("actor") or {})
            if mode == "act_vid":
                vids = self._json_list(act.get("actorVideoUrl"))
                idx = int(parts[1]) if len(parts) > 1 else 0
                return self._proxy_m3u8(vids[idx] if idx < len(vids) else "")
            return self._pics_payload(self._json_list(act.get("actorPicUrl")))
        if pid.startswith(("prod_pic@@", "prod_ext@@")):
            mode = pid[:8]
            p = (self._detail_data(pid[10:], 6).get("product") or {})
            if mode == "prod_ext":
                return {"parse": 1, "url": p.get("productUrl") or "",
                        "header": {"User-Agent": "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120.0 Mobile Safari/537.36",
                                   "Referer": self._cdn_lines()[0] + "/"}}
            return self._pics_payload([p.get("productIcon") or ""])
        rel_enc, _, host = pid.partition("@")
        rel = unquote(rel_enc)
        base = unquote(host) if host else "https://" + _CDN[0]
        if not base.startswith("http"):
            base = "https://" + base
        return self._proxy_m3u8(rel, base)

    def localProxy(self, params):
        try:
            if isinstance(params, str):
                from urllib.parse import parse_qs
                params = {k: v[0] for k, v in parse_qs(params).items()}
            elif isinstance(params, (list, tuple)):
                params = params[0] if params and isinstance(params[0], dict) else {}
            url = params.get("url") or ""
            if isinstance(url, list):
                url = url[0] if url else ""
            if not url:
                return [502, "text/plain", b"bad params"]
            from urllib.parse import urlparse as _up, urlunparse as _uu
            candidates = [url]
            parsed = _up(url)
            # 跨線路兜底：API 線路 host 優先，meta 備用 CDN 在後
            swap_hosts = []
            try:
                swap_hosts.extend(_up(u).netloc for u in self._cdn_lines())
            except Exception:
                pass
            swap_hosts.extend(_CDN)
            for host in swap_hosts:
                if host and host != parsed.netloc:
                    cand = _uu(parsed._replace(netloc=host))
                    if cand not in candidates:
                        candidates.append(cand)
            def _rewrite(raw_text, used_url):
                _host = _up(used_url).netloc
                _qs = _up(used_url).query
                raw_text = raw_text.replace("{cdn}", _host).replace("{sign}", "?" + _qs if _qs else "")
                out_lines = []
                for line in raw_text.splitlines():
                    s = line.strip()
                    if s and not s.startswith("#") and not s.startswith("http"):
                        line = urljoin(used_url, s)
                    elif "URI=\"" in line:
                        m = re.search(r'URI="([^"]+)"', line)
                        if m and not m.group(1).startswith("http"):
                            line = line.replace(m.group(1), urljoin(used_url, m.group(1)))
                    out_lines.append(line)
                return out_lines
            # 清單可達不代表分片可達：逐候選 host 探首分片，
            # 選分片活的 host 改寫；同目錄快取避免重探
            cache_key = parsed.path.rsplit("/", 2)[0]
            cached_host = self._seg_host.get(cache_key)
            if cached_host and cached_host != parsed.netloc:
                candidates = [_uu(parsed._replace(netloc=cached_host))] + candidates
            fallback = None
            for cand in candidates[:6]:
                try:
                    r = self.fetch(cand, headers={"User-Agent": "Dart/3.4 (dart:io)"}, timeout=15)
                    content = r.content
                    if content[:2] == b"\x1f\x8b":
                        content = gzip.decompress(content)
                    cand_text = content.decode("utf-8", "ignore")
                    if "#EXTM3U" not in cand_text:
                        continue
                    lines = _rewrite(cand_text, cand)
                    if fallback is None:
                        fallback = lines
                    segs = [l.strip() for l in lines if l.strip() and not l.startswith("#")]
                    if not segs:
                        continue
                    try:
                        sr = self.fetch(segs[0], headers={"User-Agent": "Dart/3.4 (dart:io)",
                                                          "Range": "bytes=0-1023"}, timeout=12)
                        if getattr(sr, "status_code", 200) in (200, 206):
                            self._seg_host[cache_key] = _up(cand).netloc
                            return [200, "application/vnd.apple.mpegurl",
                                    "\n".join(lines).encode("utf-8")]
                    except Exception:
                        continue
                except Exception:
                    continue
            if fallback is not None:
                return [200, "application/vnd.apple.mpegurl", "\n".join(fallback).encode("utf-8")]
            return [502, "text/plain", b"bad playlist"]
        except Exception:
            return [502, "text/plain", b"proxy fail"]
