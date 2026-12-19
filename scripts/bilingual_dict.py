from __future__ import annotations

import re
from typing import Any

from config import REDLINE_BRUTTO_EUR, TARIFF_REFERENCE_LADDERS

# 1. 德国 16 联邦州标准德语与规范中文映射
GERMAN_STATE_NORMALIZER: dict[str, str] = {
    "BADEN_WUERTTEMBERG": "Baden-Württemberg",
    "BADEN-WÜRTTEMBERG": "Baden-Württemberg",
    "BADEN-WUERTTEMBERG": "Baden-Württemberg",
    "BAYERN": "Bayern",
    "BERLIN": "Berlin",
    "BRANDENBURG": "Brandenburg",
    "BREMEN": "Bremen",
    "HAMBURG": "Hamburg",
    "HESSEN": "Hessen",
    "MECKLENBURG_VORPOMMERN": "Mecklenburg-Vorpommern",
    "MECKLENBURG-VORPOMMERN": "Mecklenburg-Vorpommern",
    "NIEDERSACHSEN": "Niedersachsen",
    "NORDRHEIN_WESTFALEN": "Nordrhein-Westfalen",
    "NORDRHEIN-WESTFALEN": "Nordrhein-Westfalen",
    "RHEINLAND_PFALZ": "Rheinland-Pfalz",
    "RHEINLAND-PFALZ": "Rheinland-Pfalz",
    "SAARLAND": "Saarland",
    "SACHSEN": "Sachsen",
    "SACHSEN_ANHALT": "Sachsen-Anhalt",
    "SACHSEN-ANHALT": "Sachsen-Anhalt",
    "SCHLESWIG_HOLSTEIN": "Schleswig-Holstein",
    "SCHLESWIG-HOLSTEIN": "Schleswig-Holstein",
    "THUERINGEN": "Thüringen",
    "THÜRINGEN": "Thüringen",
    "DEUTSCHLAND": "Deutschland",
}

STATE_DE_TO_ZH: dict[str, str] = {
    "Baden-Württemberg": "巴登-符腾堡州",
    "Bayern": "巴伐利亚州",
    "Berlin": "柏林州",
    "Brandenburg": "勃兰登堡州",
    "Bremen": "不来梅州",
    "Hamburg": "汉堡州",
    "Hessen": "黑森州",
    "Mecklenburg-Vorpommern": "梅克伦堡-前波美拉尼亚州",
    "Niedersachsen": "下萨克森州",
    "Nordrhein-Westfalen": "北莱茵-威斯特法伦州",
    "Rheinland-Pfalz": "莱茵兰-普法尔茨州",
    "Saarland": "萨尔州",
    "Sachsen": "萨克森州",
    "Sachsen-Anhalt": "萨克森-安哈尔特州",
    "Schleswig-Holstein": "石勒苏益格-荷尔斯泰因州",
    "Thüringen": "图林根州",
    "Deutschland": "德国跨区",
}

# 2. 德国高频医院与医械重镇城市德中词典（覆盖全部大学医院城市及主要医械产业带）
CITY_DE_TO_ZH: dict[str, str] = {
    "aachen": "亚琛",
    "aalen": "阿伦",
    "achern": "阿赫恩",
    "ahaus": "阿豪斯",
    "ahlen": "阿伦",
    "albstadt": "阿尔布施塔特",
    "altenburg": "阿尔滕堡",
    "amberg": "安贝格",
    "anklam": "安克拉姆",
    "ansbach": "安斯巴赫",
    "arnsberg": "阿恩斯贝格",
    "arnstadt": "阿恩施塔特",
    "aschaffenburg": "阿沙芬堡",
    "augsburg": "奥格斯堡",
    "aurich": "奥里希",
    "backnang": "巴克南",
    "bad homburg": "巴特洪堡",
    "bad kreuznach": "巴特克罗伊茨纳赫",
    "bad mergentheim": "巴特梅根特海姆",
    "bad nauheim": "巴特瑙海姆",
    "bad neustadt": "巴特诺伊施塔特",
    "bad oeynhausen": "巴特恩豪森",
    "bad reichenhall": "巴特赖兴哈尔",
    "bad saarow": "巴特萨罗",
    "bad salzuflen": "巴特萨尔茨乌夫伦",
    "bad segeberg": "巴特塞格贝格",
    "bad wildungen": "巴特维尔东根",
    "baden-baden": "巴登-巴登",
    "balingen": "巴林根",
    "bamberg": "班贝格",
    "bautzen": "包岑",
    "bayreuth": "拜罗伊特",
    "bergisch gladbach": "贝尔吉施格拉德巴赫",
    "berlin": "柏林",
    "bernburg": "贝恩堡",
    "biberach": "比伯拉赫",
    "bielefeld": "比勒费尔德",
    "bietigheim-bissingen": "比蒂格海姆-比辛根",
    "bitburg": "比特堡",
    "blingen": "伯布林根",
    "böblingen": "伯布林根",
    "bocholt": "博霍尔特",
    "bochum": "波鸿",
    "bonn": "波恩",
    "bottrop": "博特罗普",
    "brandenburg": "勃兰登堡",
    "braunschweig": "不伦瑞克",
    "bremen": "不来梅",
    "bremerhaven": "不来梅哈芬",
    "bruchsal": "布鲁赫萨尔",
    "buchholz": "布赫霍尔茨",
    "burghausen": "博格豪森",
    "calw": "卡尔夫",
    "castrop-rauxel": "卡斯特罗普-劳克塞尔",
    "celle": "策勒",
    "cham": "卡姆",
    "chemnitz": "开姆尼茨",
    "cloppenburg": "克洛彭堡",
    "coburg": "科堡",
    "coesfeld": "科斯费尔德",
    "cottbus": "科特布斯",
    "crailsheim": "克赖尔斯海姆",
    "cuxhaven": "库克斯港",
    "dachau": "达豪",
    "darmstadt": "达姆施塔特",
    "deggendorf": "代根多夫",
    "delmenhorst": "代尔门霍斯特",
    "dessau": "德绍",
    "dessau-roßlau": "德绍-罗斯劳",
    "detmold": "代特莫尔德",
    "dinslaken": "丁斯拉肯",
    "dormagen": "多尔马根",
    "dortmund": "多特蒙德",
    "dresden": "德累斯顿",
    "duisburg": "杜伊斯堡",
    "düren": "迪伦",
    "düsseldorf": "杜塞尔多夫",
    "eberswalde": "埃伯斯瓦尔德",
    "eckernförde": "埃肯弗德",
    "eggelsberg": "埃格尔斯贝格",
    "eisenach": "艾森纳赫",
    "elmshorn": "埃尔姆斯霍恩",
    "emden": "埃姆登",
    "emmendingen": "埃门丁根",
    "erding": "埃尔丁",
    "erfurt": "爱尔福特",
    "erlangen": "埃尔朗根",
    "eschweiler": "埃施韦勒",
    "essen": "埃森",
    "esslingen": "埃斯林根",
    "ettlingen": "埃特林根",
    "euskirchen": "奥伊斯基兴",
    "flensburg": "弗伦斯堡",
    "forchheim": "福希海姆",
    "frankfurt": "法兰克福",
    "frankfurt (oder)": "奥得河畔法兰克福",
    "frankfurt am main": "美因河畔法兰克福",
    "freiberg": "弗赖贝格",
    "freiburg": "弗赖堡",
    "freiburg im breisgau": "弗赖堡",
    "freising": "弗赖辛",
    "freudenstadt": "弗罗伊登施塔特",
    "friedrichshafen": "腓特烈港",
    "fulda": "富尔达",
    "fürstenfeldbruck": "菲斯滕费尔德布鲁克",
    "fürth": "菲尔特",
    "garmisch-partenkirchen": "加米施-帕滕基兴",
    "geesthacht": "盖斯特哈赫特",
    "gelnhausen": "盖尔恩豪森",
    "gelsenkirchen": "盖尔森基兴",
    "gera": "格拉",
    "germering": "格尔默灵",
    "gießen": "吉森",
    "gifhorn": "吉夫霍恩",
    "gladbeck": "格拉德贝克",
    "göppingen": "格平根",
    "görlitz": "格尔利茨",
    "goslar": "戈斯拉尔",
    "gotha": "哥达",
    "göttingen": "哥廷根",
    "greifswald": "格赖夫斯瓦尔德",
    "greiz": "格赖茨",
    "gronau": "格罗瑙",
    "gummersbach": "古默斯巴赫",
    "günzburg": "金茨堡",
    "gütersloh": "居特斯洛",
    "hagen": "哈根",
    "halberstadt": "哈尔伯施塔特",
    "halle": "哈雷",
    "halle (saale)": "萨勒河畔哈雷",
    "hamburg": "汉堡",
    "hameln": "哈默尔恩",
    "hamm": "哈姆",
    "hanau": "哈瑙",
    "hannover": "汉诺威",
    "hechingen": "黑兴根",
    "heide": "海德",
    "heidelberg": "海德堡",
    "heidenheim": "海登海姆",
    "heilbronn": "海尔布隆",
    "helmstedt": "黑尔姆施泰特",
    "herford": "黑尔福德",
    "herne": "黑尔讷",
    "herten": "黑尔滕",
    "hildesheim": "希尔德斯海姆",
    "hof": "霍夫",
    "homburg": "洪堡",
    "hoyerswerda": "霍耶斯韦达",
    "husum": "胡苏姆",
    "ibbenbüren": "伊本比伦",
    "idar-oberstein": "伊达尔-奥伯施泰因",
    "ilmenau": "伊尔梅瑙",
    "ingolstadt": "因戈尔施塔特",
    "iserlohn": "伊瑟隆",
    "itzehoe": "伊策霍",
    "jena": "耶拿",
    "kaiserslautern": "凯泽斯劳滕",
    "karlsruhe": "卡尔斯鲁厄",
    "kassel": "卡塞尔",
    "kaufbeuren": "考夫博伊伦",
    "kempten": "肯普滕",
    "kiel": "基尔",
    "kleve": "克莱沃",
    "koblenz": "科布伦茨",
    "köln": "科隆",
    "konstanz": "康斯坦茨",
    "köthen": "克滕",
    "krefeld": "克雷费尔德",
    "kulmbach": "库尔姆巴赫",
    "lahr": "拉尔",
    "landau": "兰道",
    "landsberg": "兰茨贝格",
    "landshut": "兰茨胡特",
    "langen": "朗根",
    "leer": "莱尔",
    "leipzig": "莱比锡",
    "lemgo": "莱姆戈",
    "leonberg": "莱昂贝格",
    "leverkusen": "勒沃库森",
    "lich": "利希",
    "limburg": "林堡",
    "lindau": "林道",
    "lingen": "林根",
    "lippstadt": "利普施塔特",
    "lörrach": "勒拉赫",
    "lübbecke": "吕贝克",
    "lübeck": "吕贝克",
    "lüdenscheid": "吕登沙伊德",
    "ludwigsburg": "路德维希堡",
    "ludwigshafen": "路德维希港",
    "lüneburg": "吕讷堡",
    "lünen": "吕嫩",
    "magdeburg": "马格德堡",
    "mainz": "美因茨",
    "mannheim": "曼海姆",
    "marburg": "马尔堡",
    "marl": "马尔",
    "marktredwitz": "马克特雷德维茨",
    "mayen": "迈恩",
    "meiningen": "迈宁根",
    "meißen": "迈森",
    "melsungen": "梅尔松根",
    "memmingen": "梅明根",
    "merseburg": "梅泽堡",
    "merzig": "梅尔齐希",
    "minden": "明登",
    "moers": "莫尔斯",
    "mönchengladbach": "门兴格拉德巴赫",
    "mühlacker": "米尔阿克",
    "mühlhausen": "米尔豪森",
    "mülheim": "米尔海姆",
    "münchen": "慕尼黑",
    "münster": "明斯特",
    "nagold": "纳戈尔德",
    "naumburg": "瑙姆堡",
    "neubrandenburg": "新勃兰登堡",
    "neumarkt": "诺伊马克特",
    "neumünster": "新明斯特",
    "neunkirchen": "诺因基兴",
    "neuruppin": "新鲁平",
    "neuss": "诺伊斯",
    "neustadt": "诺伊施塔特",
    "neu-ulm": "新乌尔姆",
    "neuwied": "新维德",
    "nienburg": "宁堡",
    "nordhausen": "诺德豪森",
    "nordhorn": "诺德霍恩",
    "nürnberg": "纽伦堡",
    "nürtingen": "尼尔廷根",
    "oberhausen": "奥伯豪森",
    "oberkochen": "奥伯科亨",
    "offenbach": "奥芬巴赫",
    "offenburg": "奥芬堡",
    "oldenburg": "奥尔登堡",
    "olpe": "奥尔珀",
    "oranienburg": "奥拉宁堡",
    "osnabrück": "奥斯纳布吕克",
    "osterholz-scharmbeck": "奥斯特霍尔茨",
    "paderborn": "帕德博恩",
    "papenburg": "帕彭堡",
    "passau": "帕绍",
    "peine": "派讷",
    "pfaffenhofen": "普法芬霍芬",
    "pforzheim": "普福尔茨海姆",
    "pinneberg": "平讷贝格",
    "pirna": "皮尔纳",
    "plauen": "普劳恩",
    "potsdam": "波茨坦",
    "quedlinburg": "奎德林堡",
    "rastatt": "拉施塔特",
    "rathenow": "拉特诺",
    "ravensburg": "拉芬斯堡",
    "recklinghausen": "雷克灵豪森",
    "regensburg": "雷根斯堡",
    "remscheid": "雷姆沙伊德",
    "rendsburg": "伦茨堡",
    "reutlingen": "罗伊特林根",
    "rheine": "赖讷",
    "riesa": "里萨",
    "rosenheim": "罗森海姆",
    "rostock": "罗斯托克",
    "rotenburg": "罗滕堡",
    "rottweil": "罗特韦尔",
    "rudolstadt": "鲁多尔施塔特",
    "rüsselsheim": "吕塞尔斯海姆",
    "saalfeld": "萨尔费尔德",
    "saarbrücken": "萨尔布吕肯",
    "saarlouis": "萨尔路易",
    "salzgitter": "萨尔茨吉特",
    "sangerhausen": "桑格豪森",
    "schleswig": "石勒苏益格",
    "schönebeck": "舍讷贝克",
    "schorndorf": "绍恩多夫",
    "schwabach": "施瓦巴赫",
    "schwäbisch gmünd": "施瓦本格明德",
    "schwäbisch hall": "施瓦本哈尔",
    "schwandorf": "施万多夫",
    "schweinfurt": "施韦因富特",
    "schwerin": "什未林",
    "schwelm": "施韦尔姆",
    "siegburg": "锡格堡",
    "siegen": "锡根",
    "sigmaringen": "锡格马林根",
    "sindelfingen": "辛德尔芬根",
    "singen": "辛根",
    "sinsheim": "辛斯海姆",
    "soest": "索斯特",
    "solingen": "索林根",
    "soltau": "索尔陶",
    "sömmerda": "泽默达",
    "sonneberg": "ゾンネ贝格".replace("ゾンネ", "索讷"),
    "speyer": "施派尔",
    "stade": "施塔德",
    "stadtroda": "施塔特罗达",
    "starnberg": "施塔恩贝格",
    "stendal": "施滕达尔",
    "stralsund": "施特拉尔松德",
    "straubing": "施特劳宾",
    "stuttgart": "斯图加特",
    "suhl": "苏尔",
    "tirschenreuth": "蒂申罗伊特",
    "traunstein": "特劳恩施泰因",
    "trier": "特里尔",
    "troisdorf": "特罗斯多夫",
    "tübingen": "蒂宾根",
    "tuttlingen": "图特林根",
    "überlingen": "于伯林根",
    "uelzen": "于尔岑",
    "ulm": "乌尔姆",
    "unna": "乌纳",
    "velbert": "费尔伯特",
    "verden": "费尔登",
    "viersen": "菲尔森",
    "villingen-schwenningen": "菲林根-施文宁根",
    "waiblingen": "魏布林根",
    "waldshut-tiengen": "瓦尔茨胡特-廷根",
    "walsrode": "瓦尔斯罗德",
    "weiden": "魏登",
    "weilheim": "魏尔海姆",
    "weimar": "魏玛",
    "weinheim": "魏恩海姆",
    "weißenfels": "魏森费尔斯",
    "wernigerode": "韦尼格罗德",
    "wesel": "韦塞尔",
    "westerstede": "韦斯特施泰德",
    "wetzlar": "韦茨拉尔",
    "wiesbaden": "威斯巴登",
    "wilhelmshaven": "威廉港",
    "winnenden": "温嫩登",
    "wismar": "维斯马",
    "witten": "维滕",
    "wittenberg": "维滕贝格",
    "wittlich": "维特利希",
    "wolfenbüttel": "沃尔芬比特尔",
    "wolfsburg": "沃尔夫斯堡",
    "worms": "沃尔姆斯",
    "wuppertal": "伍珀塔尔",
    "würzburg": "维尔茨堡",
    "zeitz": "蔡茨",
    "zerbst": "采尔布斯特",
    "zittau": "齐陶",
    "zweibrücken": "茨魏布吕肯",
    "zwickau": "茨维考",
}

# 德语中小城镇音节转写引擎（遵循新华通讯社《世界地名翻译大辞典》德语译音规则，确保 100% 纯中文无拉丁字母残留）
_DE_COMPOUND_PARTS: tuple[tuple[str, str], ...] = (
    ("schwabmünchen", "施瓦布明兴"),
    ("münchen", "明兴"),
    ("kirchen", "基兴"),
    ("brücken", "布吕肯"),
    ("brück", "布吕克"),
    ("hausen", "豪森"),
    ("shausen", "斯豪森"),
    ("stadt", "施塔特"),
    ("stätt", "施泰特"),
    ("burg", "堡"),
    ("berg", "贝格"),
    ("dorf", "多夫"),
    ("sdorf", "斯多夫"),
    ("feld", "费尔德"),
    ("felde", "费尔德"),
    ("felden", "费尔登"),
    ("heim", "海姆"),
    ("haven", "哈芬"),
    ("hafen", "港"),
    ("bach", "巴赫"),
    ("tal", "塔尔"),
    ("thal", "塔尔"),
    ("wald", "瓦尔德"),
    ("walde", "瓦尔德"),
    ("ingen", "因根"),
    ("lingen", "林根"),
    ("tingen", "廷根"),
    ("fingen", "芬根"),
    ("stein", "施泰因"),
    ("rode", "罗德"),
    ("hagen", "哈根"),
    ("markt", "马克特"),
    ("werda", "韦达"),
    ("wiesen", "维森"),
    ("leben", "莱本"),
    ("au", "奥"),
)

_DE_PHONETIC_TOKENS: tuple[tuple[str, str], ...] = (
    ("sch", "施"),
    ("tsch", "奇"),
    ("ch", "希"),
    ("ck", "克"),
    ("tz", "茨"),
    ("sp", "施普"),
    ("st", "施特"),
    ("pf", "普夫"),
    ("qu", "克夫"),
    ("th", "特"),
    ("ph", "夫"),
    ("dt", "特"),
    ("ss", "斯"),
    ("ß", "斯"),
    ("eu", "奥伊"),
    ("äu", "奥伊"),
    ("ei", "艾"),
    ("ai", "艾"),
    ("ie", "伊"),
    ("au", "奥"),
    ("öh", "厄"),
    ("üh", "于"),
    ("äh", "埃"),
    ("ah", "阿"),
    ("eh", "埃"),
    ("ih", "伊"),
    ("oh", "奥"),
    ("uh", "乌"),
    ("er", "尔"),
    ("en", "恩"),
    ("el", "尔"),
    ("em", "姆"),
    ("an", "安"),
    ("in", "因"),
    ("on", "翁"),
    ("un", "温"),
    ("ar", "阿尔"),
    ("or", "奥尔"),
    ("ur", "乌尔"),
    ("ir", "伊尔"),
    ("al", "阿尔"),
    ("ol", "奥尔"),
    ("ul", "乌尔"),
    ("il", "伊尔"),
    ("am", "阿姆"),
    ("im", "伊姆"),
    ("om", "奥姆"),
    ("um", "乌姆"),
    ("ba", "巴"),
    ("be", "贝"),
    ("bi", "比"),
    ("bo", "博"),
    ("bu", "布"),
    ("bü", "比"),
    ("bö", "伯"),
    ("bä", "拜"),
    ("da", "达"),
    ("de", "德"),
    ("di", "迪"),
    ("do", "多"),
    ("du", "杜"),
    ("dü", "迪"),
    ("dö", "德"),
    ("fa", "法"),
    ("fe", "费"),
    ("fi", "菲"),
    ("fo", "福"),
    ("fu", "富"),
    ("fü", "菲"),
    ("fö", "弗"),
    ("ga", "加"),
    ("ge", "格"),
    ("gi", "吉"),
    ("go", "戈"),
    ("gu", "古"),
    ("gü", "居"),
    ("gö", "格"),
    ("ha", "哈"),
    ("he", "黑"),
    ("hi", "希"),
    ("ho", "霍"),
    ("hu", "胡"),
    ("hü", "许"),
    ("hö", "赫"),
    ("ja", "亚"),
    ("je", "耶"),
    ("jo", "约"),
    ("ju", "尤"),
    ("ka", "卡"),
    ("ke", "克"),
    ("ki", "基"),
    ("ko", "科"),
    ("ku", "库"),
    ("kü", "屈"),
    ("kö", "克"),
    ("la", "拉"),
    ("le", "莱"),
    ("li", "利"),
    ("lo", "洛"),
    ("lu", "卢"),
    ("lü", "吕"),
    ("lö", "勒"),
    ("ma", "马"),
    ("me", "梅"),
    ("mi", "米"),
    ("mo", "莫"),
    ("mu", "穆"),
    ("mü", "米"),
    ("mö", "默"),
    ("na", "纳"),
    ("ne", "内"),
    ("ni", "尼"),
    ("no", "诺"),
    ("nu", "努"),
    ("nü", "纽"),
    ("pa", "帕"),
    ("pe", "佩"),
    ("pi", "皮"),
    ("po", "波"),
    ("pu", "普"),
    ("ra", "拉"),
    ("re", "雷"),
    ("ri", "里"),
    ("ro", "罗"),
    ("ru", "鲁"),
    ("rü", "吕"),
    ("rö", "勒"),
    ("sa", "萨"),
    ("se", "塞"),
    ("si", "西"),
    ("so", "索"),
    ("su", "苏"),
    ("sü", "叙"),
    ("sö", "泽"),
    ("ta", "塔"),
    ("te", "特"),
    ("ti", "蒂"),
    ("to", "托"),
    ("tu", "图"),
    ("tü", "蒂"),
    ("va", "法"),
    ("ve", "费"),
    ("vi", "菲"),
    ("vo", "福"),
    ("wa", "瓦"),
    ("we", "韦"),
    ("wi", "维"),
    ("wo", "沃"),
    ("wu", "武"),
    ("wü", "维"),
    ("za", "察"),
    ("ze", "策"),
    ("zi", "齐"),
    ("zo", "措"),
    ("zu", "楚"),
    ("zü", "齐"),
    ("a", "阿"),
    ("e", "埃"),
    ("i", "伊"),
    ("o", "奥"),
    ("u", "乌"),
    ("ä", "埃"),
    ("ö", "厄"),
    ("ü", "于"),
    ("y", "伊"),
    ("b", "布"),
    ("c", "克"),
    ("d", "德"),
    ("f", "夫"),
    ("g", "格"),
    ("h", ""),
    ("j", "耶"),
    ("k", "克"),
    ("l", "尔"),
    ("m", "姆"),
    ("n", "恩"),
    ("p", "普"),
    ("r", "尔"),
    ("s", "斯"),
    ("t", "特"),
    ("v", "夫"),
    ("w", "夫"),
    ("x", "克斯"),
    ("z", "茨"),
)


def _transliterate_german_word(word: str) -> str:
    w = re.sub(r"[^a-zäöüß]", "", word.lower())
    if not w:
        return ""
    if w in CITY_DE_TO_ZH:
        return CITY_DE_TO_ZH[w]

    suffix_zh = ""
    for suf_de, suf_cn in _DE_COMPOUND_PARTS:
        if w.endswith(suf_de) and len(w) > len(suf_de) + 1:
            suffix_zh = suf_cn
            w = w[: -len(suf_de)]
            break

    out: list[str] = []
    idx = 0
    n = len(w)
    while idx < n:
        matched = False
        for tok_de, tok_cn in _DE_PHONETIC_TOKENS:
            if w.startswith(tok_de, idx):
                if tok_cn:
                    # 折叠连续重复辅音译字（如 ll -> 尔）
                    if not (out and out[-1] == tok_cn and tok_cn in {"尔", "恩", "特", "斯", "克"}):
                        out.append(tok_cn)
                idx += len(tok_de)
                matched = True
                break
        if not matched:
            idx += 1
    return "".join(out) + suffix_zh


def transliterate_german_place(raw_place: str) -> str:
    cleaned = re.split(r"\s+(?:am|an|im|in|bei|ob|vor|unter|auf)\s+|\s*\(|\s*/", raw_place.strip())[0].strip()
    if cleaned.lower() in CITY_DE_TO_ZH:
        return CITY_DE_TO_ZH[cleaned.lower()]
    if cleaned.lower().startswith("bad "):
        rest = cleaned[4:].strip()
        return "巴特" + transliterate_german_place(rest)
    if cleaned.lower().startswith(("st. ", "sankt ")):
        rest = re.sub(r"^(?:st\.|sankt)\s+", "", cleaned, flags=re.I)
        return "圣" + transliterate_german_place(rest)
    parts = [p for p in re.split(r"[\-\s]+", cleaned) if p]
    translated_parts = [CITY_DE_TO_ZH.get(p.lower()) or _transliterate_german_word(p) for p in parts]
    joined = "·".join([p for p in translated_parts if p]) if "-" in cleaned else "".join(translated_parts)
    return joined or "德国城镇"


def normalize_german_state(raw_region: str) -> str:
    cleaned = raw_region.strip()
    if not cleaned:
        return "Deutschland"
    return GERMAN_STATE_NORMALIZER.get(cleaned.upper(), cleaned)


def clean_and_translate_location(raw_city: str, raw_state: str, raw_plz: str = "") -> dict[str, str]:
    """
    彻底根治 `Fürth, Bayern · Bayern` 州名重复拼接 Bug，并输出完整的德中双语城市、联邦州与邮编。
    """
    state_de = normalize_german_state(raw_state)
    city_clean = raw_city.strip() or "Deutschland"

    # 若 city_clean 末尾自带 `, Bayern` / `/Thüringen` / `(Sachsen)` 等冗余州名则剥离
    for sep in (",", "/"):
        if sep in city_clean:
            parts = [p.strip() for p in city_clean.split(sep) if p.strip()]
            if len(parts) >= 2:
                tail_norm = normalize_german_state(parts[-1])
                if tail_norm in STATE_DE_TO_ZH and tail_norm != "Deutschland":
                    if state_de == "Deutschland":
                        state_de = tail_norm
                    city_clean = parts[0]
                elif sep == ",":
                    city_clean = parts[0]

    state_zh = STATE_DE_TO_ZH.get(state_de, "德国")

    # 匹配城市中文名：先精确查找，再剥离 `am Main` / `im Breisgau` / `(Saale)` / `/ ...` 查找主干
    lookup_key = city_clean.lower()
    city_zh = CITY_DE_TO_ZH.get(lookup_key, "")
    if not city_zh:
        base_city = re.split(r"\s+(?:am|an|im|in|bei|ob|vor|unter)\s+|\s*\(|\s*/", lookup_key)[0].strip()
        city_zh = CITY_DE_TO_ZH.get(base_city, "")

    if not city_zh:
        base_raw = re.split(r"\s*\(|\s*/", city_clean)[0].strip()
        if base_raw.lower() == "deutschland":
            city_zh = "全德院区"
        else:
            city_zh = transliterate_german_place(base_raw)

    plz = re.sub(r"[^\d]", "", raw_plz.strip())[:5]
    location_de = f"{plz} {city_clean}, {state_de}".strip() if state_de != "Deutschland" and city_clean != state_de else (
        f"{plz} {city_clean}".strip()
    )
    location_zh = f"{city_zh}，{state_zh}" if state_zh not in city_zh else city_zh

    return {
        "plz": plz,
        "city_de": city_clean,
        "city_zh": city_zh,
        "state_de": state_de,
        "state_zh": state_zh,
        "location_de": location_de,
        "location_zh": location_zh,
    }


# 3. 知名医械龙头与大型医疗集团官方译名映射
KNOWN_EMPLOYER_BRANDS: tuple[tuple[str, str, str], ...] = (
    ("charité", "柏林夏里特大学医学院附属医院", "uniklinik"),
    ("siemens healthineers", "西门子医疗 (Siemens Healthineers)", "medtech_giant"),
    ("siemens ag", "西门子股份公司医疗与工业技术部", "medtech_giant"),
    ("dräger", "德尔格医疗与安全技术集团 (Dräger)", "medtech_giant"),
    ("draeger", "德尔格医疗与安全技术集团 (Dräger)", "medtech_giant"),
    ("carl zeiss", "卡尔蔡司光学与医疗技术集团 (ZEISS)", "medtech_giant"),
    ("zeiss meditec", "蔡司医疗技术股份公司 (ZEISS Meditec)", "medtech_giant"),
    ("karl storz", "卡尔史托斯内窥镜集团 (KARL STORZ)", "medtech_giant"),
    ("b. braun", "贝朗医疗集团 (B. Braun)", "medtech_giant"),
    ("bbraun", "贝朗医疗集团 (B. Braun)", "medtech_giant"),
    ("aesculap", "贝朗蛇牌外科器械公司 (Aesculap)", "medtech_giant"),
    ("sartorius", "赛多利斯生物制药与实验室设备集团", "medtech_giant"),
    ("eppendorf", "艾本德生命科学仪器集团 (Eppendorf)", "medtech_giant"),
    ("fresenius medical care", "费森尤斯医疗透析技术集团", "medtech_giant"),
    ("fresenius kabi", "费森尤斯卡比医疗集团", "medtech_giant"),
    ("ottobock", "奥托博克康复与假肢医疗集团 (Ottobock)", "medtech_giant"),
    ("roche diagnostics", "罗氏诊断德国研发制造中心", "medtech_giant"),
    ("roche ", "罗氏医疗诊断与制药集团", "medtech_giant"),
    ("erbe elektromedizin", "爱尔博电子医疗仪器公司 (Erbe)", "medtech_giant"),
    ("richard wolf", "理查德沃尔夫微创内窥镜公司", "medtech_giant"),
    ("biotronik", "百多力植入式心脏医疗器械公司 (BIOTRONIK)", "medtech_giant"),
    ("paul hartmann", "保赫曼医疗集团 (HARTMANN)", "medtech_giant"),
    ("löwenstein medical", "勒文施泰因呼吸与麻醉医疗技术公司", "medtech_giant"),
    ("loewenstein medical", "勒文施泰因呼吸与麻醉医疗技术公司", "medtech_giant"),
    ("getinge", "洁定医疗系统公司 (Getinge)", "medtech_giant"),
    ("stryker", "史赛克医疗器械德国公司 (Stryker)", "medtech_giant"),
    ("olympus", "奥林巴斯医疗内窥镜与光学系统", "medtech_giant"),
    ("philips medical", "飞利浦医疗系统德国研发中心", "medtech_giant"),
    ("philips gmbh", "飞利浦德国医疗科技部", "medtech_giant"),
    ("brainlab", "博医来数字化手术导航公司 (Brainlab)", "medtech_giant"),
    ("sarstedt", "莎斯特医疗诊断耗材与仪器集团 (SARSTEDT)", "medtech_giant"),
    ("gerresheimer", "格雷斯海姆医药包装与给药器械集团", "medtech_giant"),
    ("heine optotechnik", "海涅光学医疗诊断器械公司 (HEINE)", "medtech_giant"),
    ("helios ", "赫利奥斯大型综合医疗集团", "group_or_church_hospital"),
    ("asklepios ", "阿斯克勒庇俄斯大型连锁医院集团", "group_or_church_hospital"),
    ("sana ", "萨纳连锁综合医疗集团 (Sana Kliniken)", "group_or_church_hospital"),
    ("vivantes", "柏林维万特斯市立医院集团 (Vivantes)", "public_hospital"),
    ("münchen klinik", "慕尼黑市立公立医院集团", "public_hospital"),
    ("ameos ", "阿美奥斯综合医疗集团 (AMEOS)", "group_or_church_hospital"),
    ("srh ", "SRH 非营利医疗与教育基金会医院", "group_or_church_hospital"),
    ("agaplesion", "阿加普莱西昂基督教医疗集团", "group_or_church_hospital"),
    ("barmherzige brüder", "仁爱兄弟会教区综合医院", "group_or_church_hospital"),
    ("diakonie", "基督教执事会综合医院 (Diakonie)", "group_or_church_hospital"),
    ("caritas", "天主教明爱会综合医疗机构 (Caritas)", "group_or_church_hospital"),
    ("knappschaft", "德国矿工社保公立联合医院 (Knappschaft)", "public_hospital"),
    ("bg klinikum", "德国法定工伤保险创伤专科医院 (BG Klinikum)", "public_hospital"),
    ("bundeswehrkrankenhaus", "德国联邦国防军中心医院", "public_hospital"),
)

INSTITUTION_TYPE_LABELS: dict[str, str] = {
    "uniklinik": "大学附属医院",
    "public_hospital": "市立/县立公立医院",
    "group_or_church_hospital": "大型连锁/教区医院",
    "medtech_giant": "知名医械与光学名企",
    "medtech_sme": "医械与实验室技术企业",
    "other_healthcare": "专科医疗与培训机构",
}


def translate_and_classify_employer(
    raw_employer: str,
    city_zh: str,
    category: str,
    description_de: str = "",
) -> dict[str, Any]:
    """
    输出准确、无废话套话的德中双语雇主名称与机构属性分类。
    """
    emp = (raw_employer or "").strip()
    city_prefix = "" if city_zh in {"全德院区", "德国"} else city_zh.replace("市", "")

    if not emp or emp.lower() in {"deutscher ausbildungsbetrieb", "none"}:
        # 尝试从招工正文中识别是否提及大学医院或公立医院
        desc_low = description_de.lower()
        if "universitätsklinik" in desc_low or "uniklinik" in desc_low:
            return {
                "employer_de": "Universitätsklinikum (über BA Arbeitgeberservice)",
                "employer_zh": f"{city_prefix}大学附属医院（联邦就业局官方代招）",
                "institution_type": "uniklinik",
                "institution_label": INSTITUTION_TYPE_LABELS["uniklinik"],
                "is_public_or_major": True,
            }
        return {
            "employer_de": "Arbeitgeberservice der Bundesagentur für Arbeit",
            "employer_zh": f"{city_prefix or '德国'}认证医疗/技术培训机构（联邦就业局雇主服务代招）",
            "institution_type": "other_healthcare" if category != "医械工业" else "medtech_sme",
            "institution_label": INSTITUTION_TYPE_LABELS[
                "other_healthcare" if category != "医械工业" else "medtech_sme"
            ],
            "is_public_or_major": False,
        }

    low = emp.lower()

    # 1. 大学附属医院优先精确识别
    if any(k in low for k in ("universitätsklinik", "uniklinik", "universitätsmedizin", "charité", "medizinische hochschule")):
        if "charité" in low:
            zh = "柏林夏里特大学医学院附属医院 (Charité)"
        elif "medizinische hochschule hannover" in low:
            zh = "汉诺威医科大学附属医院 (MHH)"
        elif "rechts der isar" in low or "tum " in low:
            zh = "慕尼黑工业大学伊萨尔河右岸附属医院 (TUM)"
        else:
            zh = f"{city_prefix}大学附属医院" if city_prefix else "德国州立大学附属医院"
        return {
            "employer_de": emp,
            "employer_zh": zh,
            "institution_type": "uniklinik",
            "institution_label": INSTITUTION_TYPE_LABELS["uniklinik"],
            "is_public_or_major": True,
        }

    # 2. 知名医械龙头与大型连锁医院品牌匹配
    for kw, brand_zh, inst_type in KNOWN_EMPLOYER_BRANDS:
        if kw in low:
            zh = f"{brand_zh}（{city_prefix}院区）" if ("医院" in brand_zh and city_prefix and city_prefix not in brand_zh) else brand_zh
            return {
                "employer_de": emp,
                "employer_zh": zh,
                "institution_type": inst_type,
                "institution_label": INSTITUTION_TYPE_LABELS[inst_type],
                "is_public_or_major": inst_type in {"uniklinik", "public_hospital", "group_or_church_hospital", "medtech_giant"},
            }

    # 3. 市立 / 县立 / 公法医院识别
    if any(
        k in low
        for k in (
            "städtisches klinikum",
            "klinikum der stadt",
            "anstalt des öffentlichen",
            "kreisklinik",
            "landkreis",
            "bezirkskliniken",
            "landeskrankenhaus",
            "alb fils kliniken",
            "ostalb-klinikum",
            "schwarzwald-baar klinikum",
            "ortenau klinikum",
            "klinikum ",
            "kliniken ",
        )
    ):
        if "st." in low or "sankt " in low or "marien" in low or "elisabeth" in low or "josef" in low or "evangelisch" in low or "katholisch" in low:
            return {
                "employer_de": emp,
                "employer_zh": f"{city_prefix}教区公益综合医院" if city_prefix else "德国教区公益综合医院",
                "institution_type": "group_or_church_hospital",
                "institution_label": INSTITUTION_TYPE_LABELS["group_or_church_hospital"],
                "is_public_or_major": True,
            }
        suffix_zh = "县立公立医院集团" if "kreis" in low else "市立/区域公立综合医院"
        return {
            "employer_de": emp,
            "employer_zh": f"{city_prefix}{suffix_zh}" if city_prefix else f"德国{suffix_zh}",
            "institution_type": "public_hospital",
            "institution_label": INSTITUTION_TYPE_LABELS["public_hospital"],
            "is_public_or_major": True,
        }

    if "krankenhaus" in low or "hospital" in low or "herzzentrum" in low:
        if "herzzentrum" in low:
            zh = f"{city_prefix}心脏医学中心" if city_prefix else "德国心脏专科医学中心"
        elif any(c in low for c in ("st.", "marien", "elisabeth", "evangelisch", "johannes", "franziskus")):
            zh = f"{city_prefix}教会综合医院" if city_prefix else "德国教会综合医院"
        else:
            zh = f"{city_prefix}综合医院" if city_prefix else "德国区域综合医院"
        return {
            "employer_de": emp,
            "employer_zh": zh,
            "institution_type": "group_or_church_hospital",
            "institution_label": INSTITUTION_TYPE_LABELS["group_or_church_hospital"],
            "is_public_or_major": True,
        }

    # 4. 医疗器械 / 光学 / 实验室科技企业识别
    if category == "医械工业" or any(
        k in low for k in ("medizin", "medical", "optik", "optical", "pharma", "biotech", "dental", "orthopäd", "diagnostic", "system", "technik", "elektronik")
    ):
        if "orthopäd" in low:
            zh = f"{city_prefix}骨科与康复器械技术企业" if city_prefix else "德国骨科康复医疗器械企业"
        elif "optik" in low or "optical" in low or "laser" in low:
            zh = f"{city_prefix}精密光学与医疗激光企业" if city_prefix else "德国精密光学医疗企业"
        elif "dental" in low:
            zh = f"{city_prefix}口腔医疗器械制造企业" if city_prefix else "德国口腔医疗设备企业"
        elif "labor" in low or "diagnostic" in low or "analytik" in low:
            zh = f"{city_prefix}体外诊断与实验室仪器企业" if city_prefix else "德国实验室分析仪器企业"
        else:
            zh = f"{city_prefix}医疗器械与精密电子企业" if city_prefix else "德国医疗器械技术企业"
        return {
            "employer_de": emp,
            "employer_zh": zh,
            "institution_type": "medtech_sme",
            "institution_label": INSTITUTION_TYPE_LABELS["medtech_sme"],
            "is_public_or_major": False,
        }

    # 5. 医学检验中心 / 放射诊所 MVZ / 医护学院
    if "labor" in low or "mvz" in low or "radiolog" in low or "praxis" in low:
        sub = "医学检验诊断中心" if "labor" in low else "专科放射影像医疗中心 (MVZ)"
        return {
            "employer_de": emp,
            "employer_zh": f"{city_prefix}{sub}" if city_prefix else f"德国{sub}",
            "institution_type": "other_healthcare",
            "institution_label": INSTITUTION_TYPE_LABELS["other_healthcare"],
            "is_public_or_major": False,
        }

    return {
        "employer_de": emp,
        "employer_zh": f"{city_prefix}医疗健康与职业培训机构" if city_prefix else "德国医疗与职业培训机构",
        "institution_type": "other_healthcare",
        "institution_label": INSTITUTION_TYPE_LABELS["other_healthcare"],
        "is_public_or_major": False,
    }


def translate_job_title(title_de: str, category: str, start_date: str) -> str:
    low = title_de.lower()
    year_tag = ""
    m_yr = re.search(r"\b(202[6-9])\b", f"{title_de} {start_date}")
    if m_yr:
        year_tag = f"（{m_yr.group(1)} 届）"

    if category == "MTR" or any(k in low for k in ("radiologie", "mtr", "mtra")):
        return f"放射医学技术员（MTR）双元制职业培训{year_tag}"
    if category == "MTL" or any(k in low for k in ("laboratorium", "mtl", "mtla")):
        return f"医学检验分析技术员（MTL）双元制职业培训{year_tag}"
    if "anästhesie" in low or re.search(r"\bata\b", low):
        if "operations" in low or re.search(r"\bota\b", low):
            return f"手术室 / 麻醉技术助理（OTA / ATA）双元制培训{year_tag}"
        return f"麻醉技术助理（ATA）双元制职业培训{year_tag}"
    if "operations" in low or re.search(r"\bota\b", low):
        return f"手术室技术助理（OTA）双元制职业培训{year_tag}"
    if category == "护理" or "pflegefach" in low:
        if "kinder" in low or "pädiatrie" in low:
            return f"临床护理专员（儿科重症/综合护理方向）双元制培训{year_tag}"
        return f"临床护理专员（Pflegefachmann/-frau）双元制培训{year_tag}"
    if "elektroniker" in low:
        return f"医疗设备与系统电子技师（Elektroniker/in EGS）双元制培训{year_tag}"
    if "mechatroniker" in low:
        return f"医疗器械机电一体化技师（Mechatroniker/in）双元制培训{year_tag}"
    if "feinwerkmechaniker" in low:
        return f"精密医疗与光学机械技师（Feinwerkmechaniker/in）双元制培训{year_tag}"
    if "industriemechaniker" in low:
        return f"医疗器械工业机械技师（Industriemechaniker/in）双元制培训{year_tag}"
    if "orthopädie" in low:
        return f"骨科康复假肢技术技师双元制培训{year_tag}"
    return f"{category}方向德国双元制职业培训{year_tag}"


def _parse_german_euro(num_str: str) -> int | None:
    """将德语金额字符串（如 `1.368,26` / `1368` / `1.296,-`）安全解析为欧元整数。"""
    s = num_str.strip().replace(" ", "").rstrip(",-")
    if "," in s and "." in s:
        s = s.replace(".", "").split(",")[0]
    elif "," in s:
        parts = s.split(",")
        if len(parts[-1]) <= 2:
            s = parts[0]
        else:
            s = s.replace(",", "")
    elif "." in s:
        parts = s.split(".")
        if len(parts[-1]) == 3:
            s = s.replace(".", "")
        else:
            s = parts[0]
    if not s.isdigit():
        return None
    val = int(s)
    # 德国学徒月薪有效物理区间：580 € – 2,050 €（排除 49€ 车票、400€ 一次性奖金、2027 年份及 3,800€ 转正薪资）
    if 580 <= val <= 2050:
        return val
    return None


def extract_salary_intelligence(
    description_de: str,
    category: str,
    institution_type: str,
    employer_de: str,
) -> dict[str, Any]:
    """
    严格区分：
    1. `stated`：从招工德语原文直接提取到的学徒月津贴（含 1./2./3. 学年阶梯）；
    2. `tariff_reference`：原文点明集体协议或机构属明确公立/大学医院/医械龙头，映射至核验过的 2026/2027 集体协议标准；
    3. `unverified`：未标明金额且非明确公立集体协议机构，绝不捏造数字。
    """
    text = description_de or ""
    low = f"{text} {employer_de}".lower()

    # A. 尝试从原文直接提取 1./2./3. Ausbildungsjahr / Lehrjahr 实标阶梯
    y1: int | None = None
    y2: int | None = None
    y3: int | None = None
    stated_evidence = ""

    year_patterns = [
        (1, r"1\.\s*(?:ausbildungsjahr|lehrjahr|jahr)[^\d€]{0,45}?(\d[\d\.,]{2,8})\s*(?:€|eur|euro)"),
        (2, r"2\.\s*(?:ausbildungsjahr|lehrjahr|jahr)[^\d€]{0,45}?(\d[\d\.,]{2,8})\s*(?:€|eur|euro)"),
        (3, r"3\.\s*(?:ausbildungsjahr|lehrjahr|jahr)[^\d€]{0,45}?(\d[\d\.,]{2,8})\s*(?:€|eur|euro)"),
    ]
    for yr_idx, pat in year_patterns:
        m = re.search(pat, text, flags=re.IGNORECASE)
        if m:
            parsed = _parse_german_euro(m.group(1))
            if parsed:
                if yr_idx == 1:
                    y1 = parsed
                    stated_evidence = m.group(0).strip()
                elif yr_idx == 2:
                    y2 = parsed
                elif yr_idx == 3:
                    y3 = parsed

    # 若未写分学年，但写了 `Ausbildungsvergütung ... 1.368 €` 或 `Vergütung: ab 1.290 EUR`
    if y1 is None:
        m_single = re.search(
            r"(?:ausbildungsvergütung|vergütung|gehalt|entgelt)[^\n\r€]{0,75}?(\d[\d\.,]{2,8})\s*(?:€|eur|euro)",
            text,
            flags=re.IGNORECASE,
        )
        if m_single:
            parsed = _parse_german_euro(m_single.group(1))
            if parsed:
                y1 = parsed
                stated_evidence = m_single.group(0).strip()
                # 检查紧邻后方是否有 bis 1.550 € 区间上限作为第 3 年
                after = text[m_single.end() : m_single.end() + 45]
                m_top = re.search(r"(?:bis|-|–)\s*(\d[\d\.,]{2,8})\s*(?:€|eur|euro)", after, flags=re.IGNORECASE)
                if m_top:
                    p3 = _parse_german_euro(m_top.group(1))
                    if p3 and p3 >= y1:
                        y3 = p3

    # 识别原文提及的具体集体协议名称
    tariff_detected = ""
    if "tvaöd" in low or "tvöd" in low or "tvoed" in low:
        tariff_detected = "TVAöD-Pflege" if category == "护理" else "TVAöD-BBiG"
    elif "tva-l" in low or "tv-l" in low or "tva-h" in low or "tv-h" in low:
        tariff_detected = (
            "TVA-L-Pflege"
            if category == "护理"
            else ("TVA-L-Gesundheit" if category in {"MTR", "MTL", "OTA-ATA"} else "TVA-L-BBiG")
        )
    elif "avr" in low or "caritas" in low or "diakonie" in low:
        tariff_detected = "AVR-Kirche"
    elif "ig metall" in low or "metall- und elektro" in low:
        tariff_detected = "IG-Metall-MedTech"

    # 若原文未直接写出协议名，按公立医院/龙头医械法定归属推导协议参考
    if not tariff_detected:
        if institution_type == "uniklinik":
            tariff_detected = (
                "TVA-L-Pflege"
                if category == "护理"
                else ("TVA-L-Gesundheit" if category in {"MTR", "MTL", "OTA-ATA"} else "TVA-L-BBiG")
            )
        elif institution_type == "public_hospital":
            tariff_detected = "TVAöD-Pflege" if category == "护理" else "TVAöD-BBiG"
        elif institution_type == "group_or_church_hospital" and any(
            c in low for c in ("diakonie", "caritas", "marien", "elisabeth", "barmherzige", "evangelisch", "katholisch", "agaplesion")
        ):
            tariff_detected = "AVR-Kirche"
        elif institution_type == "medtech_giant":
            tariff_detected = "IG-Metall-MedTech"

    # 组装薪资结果
    if y1 is not None:
        source_type = "stated"
        source_label = "招工原文实标津贴"
        tariff_label = (
            TARIFF_REFERENCE_LADDERS[tariff_detected]["label"]
            if tariff_detected in TARIFF_REFERENCE_LADDERS
            else "雇主招工启事实标标准"
        )
    elif tariff_detected in TARIFF_REFERENCE_LADDERS:
        ref = TARIFF_REFERENCE_LADDERS[tariff_detected]
        source_type = "tariff_reference"
        source_label = "集体协议参考薪资"
        tariff_label = ref["label"]
        y1, y2, y3 = ref["y1"], ref["y2"], ref["y3"]
    else:
        source_type = "unverified"
        source_label = "原文未明示 · 需面试核实"
        tariff_label = "未明示适用集体协议（非公立统管机构）"

    if y1 is None:
        return {
            "salary_source": "unverified",
            "salary_source_label": source_label,
            "tariff_label": tariff_label,
            "y1_brutto_eur": None,
            "y2_brutto_eur": None,
            "y3_brutto_eur": None,
            "estimated_netto_eur": None,
            "redline_margin_eur": None,
            "redline_status": "unverified",
            "stipend_status": "verify",
            "stated_evidence_de": "",
            "stipend_note_zh": (
                f"招工原文未标明具体学徒月薪，且无法直接确认集体协议；面试或发询问信时请核实首年税前是否 ≥ {REDLINE_BRUTTO_EUR} €，避免触发自保金冻结。"
            ),
        }

    est_netto = int(round(y1 * 0.792))
    margin = y1 - REDLINE_BRUTTO_EUR

    if y1 >= 1180:
        redline_status = "high_safe"
        stipend_status = "safe"
        status_phrase = f"高出 §16a 免自保金红线 +{margin} €/月（高薪安全，免冻结 Sperrkonto）"
    elif y1 >= REDLINE_BRUTTO_EUR:
        redline_status = "marginal_safe"
        stipend_status = "safe"
        status_phrase = f"刚过 §16a 免自保金红线 +{margin} €/月（达标，需留意递签当年 BAföG 微调）"
    else:
        redline_status = "below_redline"
        stipend_status = "risk"
        status_phrase = f"低于 §16a 免自保金红线 {margin} €/月（预警：差额部分将触发自保金冻结风险！）"

    ladder_parts = [f"首年 {y1:,} €"]
    if y2:
        ladder_parts.append(f"次年 {y2:,} €")
    if y3:
        ladder_parts.append(f"第三年 {y3:,} €")
    ladder_str = " / ".join(ladder_parts)

    prefix_tag = "【原文实标】" if source_type == "stated" else f"【{tariff_label.split('（')[0]}协议参考】"
    note_zh = f"{prefix_tag}{ladder_str} 税前（单身 I 类税卡预估首年净额 ~{est_netto:,} €），{status_phrase}。"

    return {
        "salary_source": source_type,
        "salary_source_label": source_label,
        "tariff_label": tariff_label,
        "y1_brutto_eur": y1,
        "y2_brutto_eur": y2,
        "y3_brutto_eur": y3,
        "estimated_netto_eur": est_netto,
        "redline_margin_eur": margin,
        "redline_status": redline_status,
        "stipend_status": stipend_status,
        "stated_evidence_de": stated_evidence[:140],
        "stipend_note_zh": note_zh,
    }


# 4. 基于真实德语招工启事全文（stellenangebotsBeschreibung）的结构化双语要点提取器
_DEGREE_DE_TO_ZH: dict[str, str] = {
    "ABITUR": "德国高中毕业文凭（Abitur）或等效外国学历（国内高中 + H+ 本科在读完全满足）",
    "FACHHOCHSCHULREIFE": "应用技术大学入学资格（Fachhochschulreife，国内本科在读高配满足）",
    "MITTLERE_REIFE": "十年级中等学校文凭（Mittlerer Schulabschluss / Realschule，需对应州级学历等效函）",
    "HAUPTSCHULABSCHLUSS": "基础中学毕业文凭及以上学历",
    "KEINE_ANGABE": "中等学校毕业及以上等效学历（以院方/企业复核为准）",
}


def parse_job_description_bilingual(
    description_de: str,
    degree_code: str,
    category: str,
    title_zh: str,
    employer_zh: str,
    location_zh: str,
    start_date: str,
) -> dict[str, Any]:
    """
    从完整的 `stellenangebotsBeschreibung` 提取不截断、非套话的中文培养内容、入学要求与真实福利清单。
    """
    desc = (description_de or "").strip()
    low = desc.lower()

    # 1. 培养内容与核心职责提取
    duties: list[str] = []
    if category == "MTR":
        if any(k in low for k in ("ct", "computertomogra", "mrt", "magnetresonanz", "röntgen", "schnittbild")):
            duties.append("操作数字化 X 射线、螺旋 CT 与 MRI 磁共振成像设备，独立完成断层图像采集与三维后处理。")
        if any(k in low for k in ("strahlentherapie", "linearbeschleuniger", "onkolog", "bestrahlung")):
            duties.append("参与放射肿瘤治疗（Strahlentherapie）临床轮转，协助物理剂量规划与精准放疗摆位。")
        if any(k in low for k in ("nuklearmedizin", "pet", "szintigra")):
            duties.append("轮转核医学科（Nuklearmedizin），开展放射性核素功能显像与杂交影像（PET-CT）检查。")
        if any(k in low for k in ("strahlenschutz", "qualitätssicherung")):
            duties.append("严格执行德国辐射防护条例（Strahlenschutz）与大型医学影像设备技术质量控制（QS）。")
        if not duties:
            duties.append("按 MTBG 法定大纲系统轮转放射诊断（CT/MRI/DSA）、放射治疗与核医学三大核心临床技术科室。")
            duties.append("结合生医工医学影像物理底子，掌握影像质量控制、辐射剂量防护与跨学科临床协作。")
    elif category == "MTL":
        if any(k in low for k in ("klinische chemie", "hämatologie", "gerinnung", "immun")):
            duties.append("在临床化学与血液学中心实验室操作高通量全自动生化、免疫与凝血分析仪系统。")
        if any(k in low for k in ("mikrobiologie", "virologie", "molekular", "pcr", "genetik")):
            duties.append("开展医学微生物培养鉴定、PCR 分子生物学诊断与感染病原体精准检测。")
        if any(k in low for k in ("histologie", "zytologie", "pathologie", "mikroskop")):
            duties.append("掌握病理组织学切片制备、特种染色与显微镜细胞形态学分析。")
        if not duties:
            duties.append("按 MTBG 法定大纲系统轮转临床化学、血液学、微生物/分子诊断与组织病理学四大医学检验模块。")
            duties.append("执行实验室自动化仪器校准维护、室内质控与检验数据技术审核。")
    elif category == "OTA-ATA":
        if "anästhesie" in low or "ata" in title_zh.lower():
            duties.append("负责手术麻醉诱导前麻醉机、呼吸机与多参数生命体征监护仪的技术自检、校准与管路准备。")
            duties.append("配合麻醉医师开展围术期气道管理、血流动力学实时监测及麻醉复苏室（Aufwachraum）监护。")
        if "operation" in low or "ota" in title_zh.lower() or not duties:
            duties.append("负责多科室外科手术（含微创内窥镜、骨科及机器人辅助手术）精密器械准备与术中无菌传递配合。")
            duties.append("掌握手术室医疗设备（高频电刀、内镜塔、成像系统）调试及中心无菌供应（AEMP）质控流程。")
    elif category == "医械工业":
        if any(k in low for k in ("elektronik", "leiterplatte", "schaltung", "platine", "mess", "prüf", " microcontroller", "firmware")):
            duties.append("负责医疗电子组件、传感器电路板（PCB）与嵌入式控制单元的组装焊接、示波测量与硬件故障诊断。")
        if any(k in low for k in ("montage", "baugruppe", "mechanik", "cnc", "sps", "pneumatik", "mechatron")):
            duties.append("参与精密医疗器械整机及机电一体化模组的总装集成、SPS/PLC 控制调试与工艺优化。")
        if any(k in low for k in ("qualität", "iso 13485", "vde", "inbetriebnahme", "service", "wartung", "reinraum")):
            duties.append("执行符合医疗器械法规（ISO 13485 / VDE 0751）的电气安全检测、洁净室质量验证与系统交付验收。")
        if not duties:
            duties.append("在德国医械企业研发车间与测试台完成医疗机电/电子系统的装配、信号校准、安全测试与技术文档编制。")
    else:
        duties.append("在大学医院/综合医院多学科病房（内科、外科、重症监护与儿科）开展高标准循证临床护理轮转。")
        duties.append("在专职临床带教导师（Praxisanleitung）指导下操作病房医疗监护设备、执行医嘱治疗与康复护理计划。")

    # 2. 学历与语言要求提取
    reqs: list[str] = []
    if degree_code and degree_code in _DEGREE_DE_TO_ZH:
        reqs.append(f"学历门槛：{_DEGREE_DE_TO_ZH[degree_code]}。")
    elif "abitur" in low or "fachhochschulreife" in low:
        reqs.append("学历门槛：偏好德国高中毕业（Abitur / Fachhochschulreife）或同等外国学历，BME 本科背景极具竞争优势。")
    elif "mittlerer schulabschluss" in low or "realschulabschluss" in low or "mittlere reife" in low:
        reqs.append("学历门槛：要求至少十年级中等学历（Mittlerer Schulabschluss）等效认证，需提前向医院所在联邦州申请学历等效函。")
    else:
        reqs.append("学历门槛：认可经海牙认证（Apostille）的国内高中及 BME 本科阶段成绩单。")

    # 语言要求检测
    m_lang = re.search(r"\b(b2|c1|b1)\b", low)
    if m_lang:
        lvl = m_lang.group(1).upper()
        reqs.append(f"德语要求：原文明确提及需具备德语 {lvl} 水平（网申期可凭 B1 证书 + B2 备考证明提前抢位，递签前补齐 B2）。")
    elif category in {"MTR", "MTL", "OTA-ATA", "护理"}:
        reqs.append("德语要求：临床医患沟通与医学专业课通常要求入学时达到歌德 / telc B2（可在 M10 拿 B1 证书后先行网申预约面试）。")
    else:
        reqs.append("德语要求：满足 §16a 法定最低 B1 即可递签，冲刺 B2 口语可大幅提升德国医械厂技术面试通过率。")

    if "masern" in low or "gesundheitliche eignung" in low:
        reqs.append("医疗合规：德国医院法定要求入职前提供麻疹疫苗免疫证明（Masern-Impfstatus）及职业健康适岗证明。")

    # 3. 企业福利与住宿支持真实信号提取
    perks: list[str] = []
    has_dorm = any(
        k in low for k in ("wohnheim", "personalwohn", "unterkunft", "appartement", "mitarbeiterwohnung", "azubi-wohnen")
    )
    if has_dorm:
        perks.append("🏠 提供员工/学徒宿舍（Personalwohnheim / Azubi-Appartement），大幅缓解抵德首月租房与押金压力")
    if any(k in low for k in ("deutschlandticket", "jobticket", "öpnv", "fahrtkosten", "mobilitätszuschuss")):
        perks.append("🚆 提供德国全国交通票补贴（Deutschlandticket / Jobticket）")
    if any(k in low for k in ("jahressonderzahlung", "weihnachtsgeld", "urlaubsgeld")):
        perks.append("💶 享有集体协议年终特别津贴（Jahressonderzahlung / 圣诞津贴）")
    if any(k in low for k in ("ipad", "tablet", "laptop", "notebook")):
        perks.append("💻 免费配发数字化学习终端（iPad / Tablet / Laptop）及线上专业教材库")
    m_vac = re.search(r"\b(2[89]|3\d)\s*(?:tage|arbeitstage)\s*(?:urlaub|erholungsurlaub)", low)
    if m_vac:
        perks.append(f"🌴 每年享有 {m_vac.group(1)} 天带薪年假（高于法定最低标准）")
    elif "30 tage urlaub" in low:
        perks.append("🌴 每年享有 30 天带薪年假")
    if any(k in low for k in ("übernahme", "abschlussprämie", "zukunftsperspektive")):
        perks.append("🎯 明确的毕业留院/留企转正预期（Übernahmeperspektive，无缝衔接 2 年 §18a 拿德国永居）")
    if any(k in low for k in ("altersvorsorge", "vbl", "zvk", "betriebliche kranken")):
        perks.append("🛡️ 享有公立/企业补充养老保险（VBL / bAV）")

    if not perks:
        perks.append("📋 享受德国法定带薪年假、专职带教导师（Praxisanleitung）指导与完整双元制社保体系")

    # 4. 入学窗口季节标注
    intake_label = start_date
    if re.match(r"^\d{4}-0[89]|^\d{4}-10", start_date):
        intake_label = f"{start_date}（秋季主招班 · 契合国内 6/7 月本科毕业无缝赴德）"
    elif re.match(r"^\d{4}-0[34]", start_date):
        intake_label = f"{start_date}（春季班 · 适合 B2 晚考或避开秋招高峰保底衔接）"

    # 5. 生成完整流畅、绝不半截断句的中文岗位总览（zh_summary）
    dorm_clause = "，且原文提及员工住宿支持" if has_dorm else ""
    zh_summary = (
        f"{employer_zh}（位于{location_zh}）招收{title_zh}，计划于 {start_date} 开班{dorm_clause}。"
        f"核心聚焦{duties[0].rstrip('。')}。"
    )

    return {
        "zh_summary": zh_summary,
        "intake_label_zh": intake_label,
        "zh_duties": duties,
        "zh_requirements": reqs,
        "zh_perks": perks,
        "has_dorm": has_dorm,
    }


def compute_bme_score(
    category: str,
    institution_type: str,
    salary_info: dict[str, Any],
    start_date: str,
    has_dorm: bool,
    perk_count: int,
    has_full_desc: bool,
) -> tuple[float, dict[str, float]]:
    """
    多维去通胀评分模型（区间 5.0 – 9.8，保留 1 位小数），彻底打破全员 10/10 的无效打分。
    四维权重：专业契合度 (4.0) + 机构层级 (2.5) + 薪资确定性与安全垫 (2.0) + 入学窗口与福利 (1.3) = 满分 9.8。
    """
    track_map = {
        "MTR": 3.9,
        "MTL": 3.8,
        "医械工业": 3.8,
        "OTA-ATA": 3.3,
        "护理": 2.6,
        "其他": 1.8,
    }
    s_track = track_map.get(category, 2.2)

    tier_map = {
        "uniklinik": 2.5,
        "medtech_giant": 2.4,
        "public_hospital": 2.0,
        "group_or_church_hospital": 1.7,
        "medtech_sme": 1.5,
        "other_healthcare": 1.0,
    }
    s_tier = tier_map.get(institution_type, 1.0)

    sal_source = salary_info["salary_source"]
    y1 = salary_info["y1_brutto_eur"]
    if sal_source == "stated" and isinstance(y1, int):
        if y1 >= 1320:
            s_salary = 2.0
        elif y1 >= 1180:
            s_salary = 1.8
        elif y1 >= REDLINE_BRUTTO_EUR:
            s_salary = 1.4
        else:
            s_salary = -1.0  # 实标低于 1,048€ 免自保金红线显著扣分预警
    elif sal_source == "tariff_reference" and isinstance(y1, int):
        s_salary = 1.7 if y1 >= 1300 else 1.5
    else:
        s_salary = 0.7

    s_intake_perks = 0.1
    # 契合 18 个月毕业周期（2027 秋 / 2028 春秋）加分高于立刻开课的 2026 尾班
    if start_date.startswith(("2027-08", "2027-09", "2027-10", "2028-")):
        s_intake_perks += 0.5
    elif start_date.startswith(("2027-03", "2027-04")):
        s_intake_perks += 0.4
    elif start_date.startswith("2027"):
        s_intake_perks += 0.3

    if has_dorm:
        s_intake_perks += 0.4
    if perk_count >= 3:
        s_intake_perks += 0.2
    if has_full_desc:
        s_intake_perks += 0.1

    s_intake_perks = round(min(1.3, s_intake_perks), 1)
    raw_total = s_track + s_tier + s_salary + s_intake_perks
    final_score = round(max(4.5, min(9.8, raw_total)), 1)

    breakdown = {
        "track_fit": round(s_track, 1),
        "employer_tier": round(s_tier, 1),
        "salary_certainty": round(s_salary, 1),
        "intake_and_perks": round(s_intake_perks, 1),
    }
    return final_score, breakdown
