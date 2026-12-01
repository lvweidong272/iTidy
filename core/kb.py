"""App knowledge base: category + region classification.

Order of resolution:
1. Explicit bundle-id mapping below (curated)
2. Bundle-id prefix / keyword heuristics
3. App Store lookup genre (cached, optional, see classify.py)
4. Fallback "其他"
"""
import re

# Folder display order on the home screen
CATEGORY_ORDER = [
    "社交聊天", "AI 助手", "影音娱乐", "购物", "生活服务", "出行旅行",
    "金融支付", "游戏", "智能家居", "效率办公", "摄影剪辑", "健康运动",
    "网络工具", "系统工具", "其他",
]

CATEGORY_APPS = {
    "社交聊天": """com.tencent.xin com.tencent.mqq jp.naver.line com.hammerandchisel.discord app.swiftgram.ios
        com.atebits.Tweetie2 com.toyopagroup.picaboo com.sina.weibo com.bluecity.blued com.danlan.xiaolan
        com.wealoha.aloha com.tanta.livedjsydt com.gagediell.GageDiell com.initechapps.growlr com.facebook.Facebook
        com.facebook.Messenger com.burbn.instagram com.xiaoyaoyixia.kaihei com.wepie.wespy com.apple.MobileSMS
        com.apple.facetime ph.telegra.Telegraph net.whatsapp.WhatsApp com.xingin.discover com.guiban.guibanApp""",
    "AI 助手": """com.bot.doubao com.bot.doubaom com.openai.chat com.google.gemini ai.x.GrokApp com.moonshot.kimichat
        com.deepseek.chat com.anthropic.claude com.aliyun.tongyi com.baidu.yiyan com.tencent.hunyuan.app.chat""",
    "影音娱乐": """com.ss.iphone.ugc.Aweme com.jiangjia.gif com.zhiliaoapp.musically com.google.ios.youtube com.phoenix.video
        com.youku.YouKu com.tencent.live4iphone tv.danmaku.bilianime com.netease.cloudmusic com.soda.music
        com.tencent.QQMusic com.kugou.kugou1002 com.tencent.QQKSong com.apple.tv com.apple.Music com.apple.podcasts
        com.apple.iBooks com.hupu.games.pro com.iqiyi.iphone com.netflix.Netflix com.spotify.client""",
    "购物": """com.taobao.taobao4iphone com.360buy.jdmobile com.xunmeng.pinduoduo com.taobao.fleamarket com.siwuai.duapp
        com.wuba.zhuanzhuan com.apple.store.Jolly com.amazon.Amazon com.tmall.wireless""",
    "生活服务": """com.meituan.imeituan com.dianping.dpscope me.ele.ios.eleme com.cainiao.cnwireless com.wuba.wbdaojia
        com.iphone.daoway.c com.moji.MojiWeather com.apple.weather cn.gov.tax.its cn.hsa.app com.csg.palmhall
        com.epoint.workplatform.hljzwfw cn.10086.app com.chinaunicom.mobilebusiness com.tmri.12123""",
    "出行旅行": """com.autonavi.amap com.xiaojukeji.didi ctrip.com com.ctrip.EBooking cn.12306.rails12306 com.airchina.CAMobile
        com.htinns.iphone com.atour.atourlife com.airbnb.app cn.booking.GuestApp com.grabtaxi.iphone com.google.Maps
        com.apple.Maps com.jorlek.QUEQ com.baidu.map""",
    "金融支付": """com.alipay.iphoneclient com.unionpay.chsp com.bankcomm.Bankcomm com.bankcomm.maidanba com.boc.BOCMBCI
        com.New3HeiLongJiang.HeiLongJiangBank com.yourcompany.PPClient com.chii.imoney com.yanglei.tally
        com.apple.stocks com.apple.Passbook cmbchina.CMBMobileBank""",
    "游戏": """com.tencent.smoba com.tencent.jkchess com.seayoo.ggd com.tencent.apps.valorant com.happyelements.1OSAnimal
        com.valvesoftware.Steam com.ccw.ChallengingClaw com.starfun.app""",
    "智能家居": """com.xiaomi.mihome com.lumiunited.pre.homekit com.yeelight.yeelightIot com.roborock.smart com.haier.uhome.Uplus
        com.hisense.HsShare3P5 com.midea.msmart.appstore io.robbie.HomeAssistant com.apple.Home com.mxchip.project352
        com.netgear.orbiprod cn.com.ruijie.shinya2 com.jmgo.controlfast com.apple.Bridge""",
    "效率办公": """com.kingsoft.www.office.wpsoffice com.bytedance.ee.lark com.google.Gmail com.apple.mobilemail
        com.baidu.netdisk com.alicloud.smartdrive com.google.Drive com.quark.browser com.google.chrome.ios
        com.apple.mobilesafari com.google.Translate com.apple.Translate com.apple.mobilenotes com.apple.reminders
        com.apple.mobilecal com.apple.freeform com.apple.DocumentsApp com.apple.journal com.tencent.qqmail
        com.fluxdrop.ios.TV44ASH5L8 com.tencent.QQPim com.google.GoogleMobile""",
    "摄影剪辑": """com.lemon.lv com.xt.retouch com.xiangtian.pixcakeiphone com.meitu.mtxx com.insta360.oner
        com.apple.mobileslideshow com.apple.camera com.mirror.MorrorArt""",
    "健康运动": """com.gotokeep.keep com.kproduce.weightdiary com.apple.Health com.apple.Fitness""",
    "网络工具": """com.crossutility.quantumult-x com.liguangming.Shadowrocket com.aijiasuinc.AiJiaSuClient com.linkwifi.wifikey
        com.jkcoxson.LocalDevVPN com.netease.uuremote com.ookla.speedtest com.yedone.InternetAssistantV1
        com.cxkun.app com.sogou.sogouinput com.bytedance.ios.doubaoime com.apple.TestFlight
        com.tencent.QQ-Mobile-Token-2-0""",
}

BUNDLE_TO_CATEGORY = {
    b: cat for cat, blob in CATEGORY_APPS.items() for b in blob.split()
}

# Prefix keywords -> category (heuristic fallback)
PREFIX_CATEGORY = [
    (("bank", "pay", "wallet", "finance", "stock", "securities", "fund"), "金融支付"),
    (("game", "games", "tencent.sm", "netease.g", "mihoyo", "hoyoverse", "supercell"), "游戏"),
    (("music", "video", "tv.", "movie", "live", "player"), "影音娱乐"),
    (("map", "travel", "taxi", "air", "hotel", "rail", "trip"), "出行旅行"),
    (("vpn", "proxy", "wifi", "speed", "net", "input", "ime"), "网络工具"),
    (("home", "smart", "iot", "light"), "智能家居"),
    (("photo", "camera", "cam", "retouch", "edit"), "摄影剪辑"),
    (("health", "fit", "sport", "run", "keep"), "健康运动"),
    (("office", "doc", "note", "mail", "drive", "disk", "browser"), "效率办公"),
    (("ai", "gpt", "chat", "bot"), "AI 助手"),
]

# App Store primaryGenreName (zh / en) -> category
GENRE_CATEGORY = {
    "社交": "社交聊天", "Social Networking": "社交聊天",
    "游戏": "游戏", "Games": "游戏",
    "娱乐": "影音娱乐", "Entertainment": "影音娱乐", "音乐": "影音娱乐", "Music": "影音娱乐",
    "图书": "影音娱乐", "Books": "影音娱乐",
    "购物": "购物", "Shopping": "购物",
    "生活": "生活服务", "Lifestyle": "生活服务", "美食佳饮": "生活服务", "Food & Drink": "生活服务",
    "天气": "生活服务", "Weather": "生活服务", "新闻": "生活服务", "News": "生活服务",
    "旅游": "出行旅行", "Travel": "出行旅行", "导航": "出行旅行", "Navigation": "出行旅行",
    "财务": "金融支付", "Finance": "金融支付",
    "效率": "效率办公", "Productivity": "效率办公", "商务": "效率办公", "Business": "效率办公",
    "参考资料": "效率办公", "Reference": "效率办公", "教育": "效率办公", "Education": "效率办公",
    "摄影与录像": "摄影剪辑", "Photo & Video": "摄影剪辑", "图形和设计": "摄影剪辑", "Graphics & Design": "摄影剪辑",
    "健康健美": "健康运动", "Health & Fitness": "健康运动", "医疗": "健康运动", "Medical": "健康运动",
    "体育": "健康运动", "Sports": "健康运动",
    "工具": "网络工具", "Utilities": "网络工具", "开发工具": "网络工具", "Developer Tools": "网络工具",
}

# Region
CN_PREFIXES = (
    "com.tencent.", "com.ss.", "com.bytedance.", "com.alipay.", "com.taobao.", "com.alibaba.", "com.alicloud.",
    "com.360buy.", "com.jd.", "com.xunmeng.", "com.baidu.", "com.netease.", "com.sina.", "com.meituan.",
    "com.dianping.", "com.xiaomi.", "com.xingin.", "com.kugou.", "com.youku.", "com.autonavi.", "com.xiaojukeji.",
    "cn.", "ctrip.", "com.ctrip.", "me.ele.", "com.cainiao.", "com.wuba.", "com.bankcomm.", "com.boc.",
    "com.unionpay.", "com.chinaunicom.", "com.airchina.", "com.htinns.", "com.atour.", "com.haier.", "com.hisense.",
    "com.midea.", "com.lumiunited.", "com.yeelight.", "com.roborock.", "com.mxchip.", "com.insta360.", "com.lemon.",
    "com.xt.", "com.meitu.", "com.xiangtian.", "com.siwuai.", "com.gotokeep.", "com.moji.", "com.sogou.",
    "com.quark.", "com.kingsoft.", "com.bot.", "com.soda.", "com.phoenix.", "com.jiangjia.", "com.wealoha.",
    "com.tanta.", "com.danlan.", "com.bluecity.", "com.seayoo.", "com.wepie.", "com.hupu.", "com.happyelements.",
    "com.cxkun.", "com.aijiasuinc.", "com.linkwifi.", "com.guiban.", "com.yanglei.", "com.epoint.", "com.csg.",
    "com.tmri.", "com.jmgo.", "com.xiaoyaoyixia.", "com.iphone.daoway", "com.yedone.", "com.New3HeiLongJiang.",
    "com.kproduce.", "com.mirror.", "com.fluxdrop.", "com.moonshot.", "com.deepseek.", "com.aliyun.", "com.iqiyi.",
    "com.tmall.", "cmbchina.",
)
OVERSEAS_OVERRIDE = {"com.liguangming.Shadowrocket", "com.crossutility.quantumult-x", "com.chii.imoney"}
CJK = re.compile(r"[\u4e00-\u9fff]")


def region_of(bundle_id: str, name: str = "") -> str:
    """Returns '系统' | '国内' | '海外'."""
    b = bundle_id or ""
    if b.startswith("com.apple."):
        return "系统"
    if b in OVERSEAS_OVERRIDE:
        return "海外"
    if b.startswith(CN_PREFIXES) or b.startswith("tv.danmaku"):
        return "国内"
    if name and CJK.search(name):
        return "国内"
    return "海外"


def category_of(bundle_id: str, genre: str | None = None) -> str:
    b = bundle_id or ""
    if b in BUNDLE_TO_CATEGORY:
        return BUNDLE_TO_CATEGORY[b]
    if genre and genre in GENRE_CATEGORY:
        return GENRE_CATEGORY[genre]
    if b.startswith("com.apple."):
        return "系统工具"
    low = b.lower()
    for keys, cat in PREFIX_CATEGORY:
        if any(k in low for k in keys):
            return cat
    return "其他"
