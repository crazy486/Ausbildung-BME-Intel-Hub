from __future__ import annotations

import os
from pathlib import Path
from typing import Any

# 项目根目录与核心静态数据目录规范（v2.0）
ROOT_DIR = Path(__file__).resolve().parent.parent
PUBLIC_DIR = ROOT_DIR / "public"
DATA_DIR = PUBLIC_DIR / "data"
EXPORTS_DIR = PUBLIC_DIR / "exports"

# 1. 官方一手元文件库（Document Hub）
DOCS_DIR = PUBLIC_DIR / "docs"
DOCS_FILES_DIR = DOCS_DIR / "files"
DOCS_PARSED_DIR = DOCS_DIR / "parsed"
DOCS_INDEX_JSON_PATH = DOCS_DIR / "index.json"

# 2. 多版本政策历史档案馆（Policy Archive）
ARCHIVE_POLICIES_DIR = PUBLIC_DIR / "archive" / "policies"
ARCHIVE_INDEX_JSON_PATH = ARCHIVE_POLICIES_DIR / "index.json"

# 3. 岗位雷达索引与分片详情库（Job Radar）
JOBS_JSON_PATH = DATA_DIR / "jobs.json"
JOBS_DETAILS_DIR = DATA_DIR / "jobs_details"
JOB_CACHE_DIR = ROOT_DIR / "data" / "job_cache"
JOB_DETAILS_CACHE_PATH = JOB_CACHE_DIR / "details_cache.json"

# 4. 其余公开数据与 Agent 导出文件
RESOURCES_JSON_PATH = DATA_DIR / "resources.json"
POLICY_JSON_PATH = DATA_DIR / "policy_updates.json"
BRIEFING_MD_PATH = EXPORTS_DIR / "latest_briefing.md"
LLMS_TXT_PATH = PUBLIC_DIR / "llms.txt"

# 本地原始监控快照工作区
SNAPSHOTS_DIR = ROOT_DIR / "data" / "snapshots"
SNAPSHOT_MANIFEST_PATH = SNAPSHOTS_DIR / "manifest.json"

# 核心业务风控红线（德国驻华使馆 §16a 免自保金标准 & 极限现金流预算）
REDLINE_BRUTTO_EUR = 1048
REDLINE_NETTO_EUR = 822
REDLINE_NETTO_UPPER_EUR = 992
BUDGET_RMB_RANGE = "30,000 – 40,000 RMB"

BUDGET_ALLOCATION_RMB: list[dict[str, str]] = [
    {
        "id": "german_exams",
        "label": "德语学习与考证封顶",
        "range_rmb": "8,000 – 11,000 元",
        "note": "歌德/telc B1、B2 单次考试费约 2,000 元，严控重考次数",
    },
    {
        "id": "visa_admin_flight",
        "label": "公证认证、签证与单程机票",
        "range_rmb": "6,000 – 8,000 元",
        "note": "学历公证与海牙认证 Apostille、75 € D 类签证费、入境医保与机票",
    },
    {
        "id": "landing_reserve",
        "label": "落地首月生存底仓（不可动用）",
        "range_rmb": "16,000 – 21,000 元",
        "note": "折合 2,000 – 2,600 €，覆盖月底发薪前房租押金 Kaution 与首月生活费",
    },
]

# 最新核验德国集体薪资协议参考基准（2026–2027 实盘）
TARIFF_REFERENCE_LADDERS: dict[str, dict[str, Any]] = {
    "TVAöD-BBiG": {
        "label": "TVAöD-BBiG（联邦/市政公立机构 2026.05 标准）",
        "y1": 1368,
        "y2": 1418,
        "y3": 1464,
    },
    "TVAöD-Pflege": {
        "label": "TVAöD-Pflege（市立公立医院护理/医疗 2026.05 标准）",
        "y1": 1491,
        "y2": 1552,
        "y3": 1653,
    },
    "TVA-L-Gesundheit": {
        "label": "TVA-L Gesundheit（州立大学医院医疗技术 2026–2027 标准）",
        "y1": 1341,
        "y2": 1401,
        "y3": 1498,
        "note_2027": "2027年3月起首年自动调升至 1,400.74 €",
    },
    "TVA-L-Pflege": {
        "label": "TVA-L Pflege（州立大学医院临床护理 2026–2027 标准）",
        "y1": 1441,
        "y2": 1507,
        "y3": 1613,
        "note_2027": "2027年3月起首年自动调升至 1,500.70 €",
    },
    "TVA-L-BBiG": {
        "label": "TVA-L BBiG（州立高校与科研机构工程技术岗 2026 标准）",
        "y1": 1297,
        "y2": 1351,
        "y3": 1401,
    },
    "AVR-Kirche": {
        "label": "AVR Caritas / Diakonie（教会综合医院参考集体协议）",
        "y1": 1345,
        "y2": 1405,
        "y3": 1495,
    },
    "IG-Metall-MedTech": {
        "label": "IG Metall 金属电气行业协议（医械制造大厂参考区间）",
        "y1": 1160,
        "y2": 1225,
        "y3": 1310,
    },
}

# AI 模型配置（默认 gemini-2.5-flash）
DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"


def get_gemini_model() -> str:
    model = os.getenv("GEMINI_MODEL", "").strip()
    return model or DEFAULT_GEMINI_MODEL


# 德国联邦就业局（BA）官方公开 Jobsuche API 端点（搜索列表 v6 + 单岗全文详情 v4）
BA_JOBSUCHE_SEARCH_URL = "https://rest.arbeitsagentur.de/jobboerse/jobsuche-service/pc/v6/jobs"
BA_JOBSUCHE_API_ENDPOINTS: tuple[str, ...] = (
    "https://rest.arbeitsagentur.de/jobboerse/jobsuche-service/pc/v6/jobs",
    "https://rest.arbeitsagentur.de/jobboerse/jobsuche-service/pc/v4/app/jobs",
)
BA_JOBSUCHE_DETAIL_URL_TEMPLATE = (
    "https://rest.arbeitsagentur.de/jobboerse/jobsuche-service/pc/v4/jobdetails/{encoded_refnr}"
)
BA_JOBSUCHE_API_KEY = "jobboerse-jobsuche"
BA_JOB_DETAIL_WEB_URL_TEMPLATE = "https://www.arbeitsagentur.de/jobsuche/jobdetail/{refnr}"

# BME 三大锁定赛道全德检索矩阵
# require_medtech_context=True 的工业词组会在采集时结合雇主与详情全文过滤纯非医械作坊
BME_SEARCH_QUERIES: list[dict[str, Any]] = [
    {
        "query": "Medizinische Technologen Radiologie",
        "default_category": "MTR",
        "hint_zh": "放射医学技术员 (MTR)",
        "require_medtech_context": False,
        "max_pages": 4,
    },
    {
        "query": "Medizinische Technologen Laboratoriumsanalytik",
        "default_category": "MTL",
        "hint_zh": "医学检验分析技术员 (MTL)",
        "require_medtech_context": False,
        "max_pages": 3,
    },
    {
        "query": "Operationstechnische Assistent",
        "default_category": "OTA-ATA",
        "hint_zh": "手术室技术助理 (OTA)",
        "require_medtech_context": False,
        "max_pages": 4,
    },
    {
        "query": "Anästhesietechnische Assistent",
        "default_category": "OTA-ATA",
        "hint_zh": "麻醉技术助理 (ATA)",
        "require_medtech_context": False,
        "max_pages": 3,
    },
    {
        "query": "Mechatroniker Medizintechnik",
        "default_category": "医械工业",
        "hint_zh": "医疗器械机电一体化技师",
        "require_medtech_context": True,
        "max_pages": 2,
    },
    {
        "query": "Elektroniker Medizintechnik",
        "default_category": "医械工业",
        "hint_zh": "医疗器械设备与系统电子技师",
        "require_medtech_context": True,
        "max_pages": 3,
    },
    {
        "query": "Feinwerkmechaniker Medizintechnik",
        "default_category": "医械工业",
        "hint_zh": "医疗与光学精密机械技师",
        "require_medtech_context": True,
        "max_pages": 2,
    },
    {
        "query": "Industriemechaniker Medizintechnik",
        "default_category": "医械工业",
        "hint_zh": "医疗器械制造工业机械技师",
        "require_medtech_context": True,
        "max_pages": 2,
    },
    {
        "query": "Pflegefachmann Universitätsklinikum",
        "default_category": "护理",
        "hint_zh": "大学附属医院临床护理专员 (高津贴保底)",
        "require_medtech_context": False,
        "max_pages": 2,
    },
]

# 医疗器械 / 光学 / 实验室 / 医院工程相关性词根（用于提纯工业类岗位，杜绝家电/汽修等泛电子作坊混入）
MEDTECH_RELEVANCE_KEYWORDS: tuple[str, ...] = (
    "medizintechnik",
    "medizinprodukt",
    "medizinisch",
    "medizin ",
    "klinik",
    "krankenhaus",
    "charité",
    "healthcare",
    "healthineers",
    "pharma",
    "biotech",
    "biomed",
    "labor",
    "labortechnik",
    "diagnostik",
    "optik",
    "optisch",
    "laser",
    "endoskop",
    "chirurg",
    "orthopäd",
    "prothe",
    "implantat",
    "dental",
    "röntgen",
    "strahlentherapie",
    "beatmung",
    "anästhesie",
    "dialyse",
    "mikroskop",
    "reinraum",
    "iso 13485",
    "vde 0751",
    "siemens healthineers",
    "dräger",
    "draeger",
    "zeiss",
    "karl storz",
    "b. braun",
    "bbraun",
    "sartorius",
    "eppendorf",
    "fresenius",
    "ottobock",
    "roche",
    "erbe elektromedizin",
    "richard wolf",
    "aesculap",
    "paul hartmann",
    "biotronik",
    "löwenstein",
    "loewenstein",
    "getinge",
    "stryker",
    "olympus",
    "philips",
    "medtronic",
    "trumpf medical",
    "baxter",
    "sysmex",
    "beckman",
    "sarstedt",
    "gerresheimer",
    "schott",
    "hamilton",
    "heine optotechnik",
    "atmos medizin",
    "brainlab",
    "ganshorn",
    "bohlender",
)

# 官方文件库与政策历史监控源统一清单（8 大核心源：方案 A 双轨制）
POLICY_WATCH_SOURCES: list[dict[str, Any]] = [
    {
        "id": "diplo-china-16a",
        "doc_id": "diplo-china-16a",
        "category": "visa_16a",
        "zh_name": "德国驻华使领馆 & 居留法 §16a · 职业培训签证申请须知",
        "de_name": "Deutsche Vertretungen in China & § 16a AufenthG – Berufsausbildung",
        "url": "https://www.gesetze-im-internet.de/aufenthg_2004/__16a.html",
        "portal_url": "https://china.diplo.de/cn-zh/service/visa-einreise",
        "focus_metric": "免自保金最低月薪线：≥ 1,048 € 税前 / ≥ 822–992 € 净额；BA 预批与 B1/B2 语言要求",
        "fetch_mode": "auto_live",
        "min_diff_chars": 50,
    },
    {
        "id": "auslandsportal-guide",
        "doc_id": "auslandsportal-guide",
        "category": "visa_16a",
        "zh_name": "德国外交部 Auslandsportal · 线上电子递签材料清单与规范",
        "de_name": "Auslandsportal des Auswärtigen Amts (digital.diplo.de) – Online-Visumantrag §16a",
        "url": "https://digital.diplo.de",
        "portal_url": "https://digital.diplo.de",
        "focus_metric": "线上材料预审清单、IHK/HWK 备案合同上传要求与签证中心录指纹衔接",
        "fetch_mode": "curated_waf_shielded",
        "min_diff_chars": 60,
    },
    {
        "id": "tvaoed-tval-tarif",
        "doc_id": "tvaoed-tval-tarif",
        "category": "salary_tarif",
        "zh_name": "TVAöD & TVA-L · 公立与大学医院学徒集体薪资表（2026–2028）",
        "de_name": "TVAöD (Bund/VKA) & TVA-L (BBiG / Gesundheit / Pflege) Ausbildungsvergütung",
        "url": "https://oeffentlicher-dienst.info/tvoed/bund/azubi.html",
        "secondary_watch_url": "https://oeffentlicher-dienst.info/tv-l/allg/azubi.html",
        "portal_url": "https://oeffentlicher-dienst.info/tvoed/bund/azubi.html",
        "focus_metric": "TVAöD 首年 1,368.26 € (护理 1,490.69 €)；TVA-L 医疗首年 1,340.74 € (2027.03 起 1,400.74 €)",
        "fetch_mode": "auto_live",
        "min_diff_chars": 40,
    },
    {
        "id": "bibb-ausbildung-ordnungen",
        "doc_id": "bibb-ausbildung-ordnungen",
        "category": "beruf_anerkennung",
        "zh_name": "BIBB & MTBG · 联邦学徒津贴统计与五大核心职业培训条例",
        "de_name": "BIBB Tarifliche Ausbildungsvergütungen & MTBG / ATA-OTA-G / BBiG Ordnungen",
        "url": "https://www.gesetze-im-internet.de/mtbg/__1.html",
        "portal_url": "https://www.bibb.de",
        "focus_metric": "MTR/MTL 医疗技术法许可条款、全国集体协议均薪与机电/电子三年大纲",
        "fetch_mode": "auto_live",
        "min_diff_chars": 50,
    },
    {
        "id": "make-it-in-germany-16a",
        "doc_id": "make-it-in-germany-16a",
        "category": "visa_16a",
        "zh_name": "Make it in Germany · 职业培训签证、兼职权限与雇主招录指南",
        "de_name": "Make it in Germany – Visum zur Berufsausbildung & Infos für Arbeitgeber",
        "url": "https://www.make-it-in-germany.com/de/visum-aufenthalt/arten/berufsausbildung",
        "portal_url": "https://www.make-it-in-germany.com/de/visum-aufenthalt/arten/berufsausbildung",
        "focus_metric": "每周 20 小时独立兼职权、BA Vorabzustimmung 加急预批流程与非欧盟雇主科普",
        "fetch_mode": "curated_waf_shielded",
        "min_diff_chars": 80,
    },
    {
        "id": "anabin-anerkennung-guide",
        "doc_id": "anabin-anerkennung-guide",
        "category": "beruf_anerkennung",
        "zh_name": "Anabin & Anerkennung · 学历评估与各州毕业证等效认证操作指引",
        "de_name": "anabin (KMK) & Zeugnisanerkennungsstellen – Schulabschluss-Gleichwertigkeit",
        "url": "https://anabin.kmk.org",
        "portal_url": "https://www.anerkennung-in-deutschland.de",
        "focus_metric": "MTR/MTL/OTA 医院学校必备的州级中等学历等效认定周期（4–8 周）与海牙认证",
        "fetch_mode": "curated_waf_shielded",
        "min_diff_chars": 60,
    },
    {
        "id": "stag-10-einbuergerung",
        "doc_id": "stag-10-einbuergerung",
        "category": "long_term_horizon",
        "zh_name": "德国《国籍法》StAG §10 & 居留法 §18c · 5 年入籍与 2 年永居条款",
        "de_name": "§ 10 Staatsangehörigkeitsgesetz (StAG) & § 18c AufenthG – Niederlassung & Einbürgerung",
        "url": "https://www.gesetze-im-internet.de/stag/__10.html",
        "secondary_watch_url": "https://www.gesetze-im-internet.de/aufenthg_2004/__18c.html",
        "portal_url": "https://www.gesetze-im-internet.de/stag/__10.html",
        "focus_metric": "2025.10 废除 3 年极速入籍后现行 5 年常规入籍（3年§16a + 2年§18a）与本土毕业 2 年永居",
        "fetch_mode": "auto_live",
        "min_diff_chars": 45,
    },
    {
        "id": "aufenthg-18a-familiennachzug",
        "doc_id": "aufenthg-18a-familiennachzug",
        "category": "long_term_horizon",
        "zh_name": "居留法 §18a / §30 · 技术工签、配偶团聚与新西兰绿名单跨国档案",
        "de_name": "§ 18a & § 30 AufenthG – Fachkräfte mit Berufsausbildung, Ehegattennachzug & NZ Green List",
        "url": "https://www.gesetze-im-internet.de/aufenthg_2004/__18a.html",
        "secondary_watch_url": "https://www.gesetze-im-internet.de/aufenthg_2004/__30.html",
        "portal_url": "https://www.gesetze-im-internet.de/aufenthg_2004/__18a.html",
        "focus_metric": "§16a 与 §18a 配偶团聚收入/住房/A1豁免对比，及德国护照衔接新西兰 WHV / Tier 1 绿名单",
        "fetch_mode": "auto_live",
        "min_diff_chars": 45,
    },
]
