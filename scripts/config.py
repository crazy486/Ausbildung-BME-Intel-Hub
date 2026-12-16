from __future__ import annotations

import os
from pathlib import Path
from typing import Any

# 项目根目录与核心数据目录
ROOT_DIR = Path(__file__).resolve().parent.parent
PUBLIC_DIR = ROOT_DIR / "public"
DATA_DIR = PUBLIC_DIR / "data"
EXPORTS_DIR = PUBLIC_DIR / "exports"
SNAPSHOTS_DIR = ROOT_DIR / "data" / "snapshots"

RESOURCES_JSON_PATH = DATA_DIR / "resources.json"
JOBS_JSON_PATH = DATA_DIR / "jobs.json"
POLICY_JSON_PATH = DATA_DIR / "policy_updates.json"
BRIEFING_MD_PATH = EXPORTS_DIR / "latest_briefing.md"
LLMS_TXT_PATH = PUBLIC_DIR / "llms.txt"
SNAPSHOT_MANIFEST_PATH = SNAPSHOTS_DIR / "manifest.json"

# 核心业务风控红线（德国驻华使馆 §16a 免自保金标准）
REDLINE_BRUTTO_EUR = 1048
REDLINE_NETTO_EUR = 822
BUDGET_RMB_RANGE = "30,000 – 40,000 RMB"

# AI 模型配置（可通过环境变量 GEMINI_MODEL 覆盖，默认 gemini-2.5-flash）
DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"


def get_gemini_model() -> str:
    model = os.getenv("GEMINI_MODEL", "").strip()
    return model or DEFAULT_GEMINI_MODEL


# 德国联邦就业局（Bundesagentur für Arbeit）官方公开 Jobsuche API 配置
# 同时兼容 v4 与联邦就业局当前在线的 v6 网关端点
BA_JOBSUCHE_API_URL = "https://rest.arbeitsagentur.de/jobboerse/jobsuche-service/pc/v4/app/jobs"
BA_JOBSUCHE_API_ENDPOINTS: tuple[str, ...] = (
    "https://rest.arbeitsagentur.de/jobboerse/jobsuche-service/pc/v6/jobs",
    "https://rest.arbeitsagentur.de/jobboerse/jobsuche-service/pc/v4/app/jobs",
)
BA_JOBSUCHE_API_KEY = "jobboerse-jobsuche"
BA_JOB_DETAIL_URL_TEMPLATE = "https://www.arbeitsagentur.de/jobsuche/jobdetail/{refnr}"

# BME 核心瞄准的德国双元制（angebotsart=4）检索词组矩阵
BME_SEARCH_QUERIES: list[dict[str, str]] = [
    {
        "query": "Medizinische Technologen Radiologie",
        "default_category": "MTR",
        "hint_zh": "放射医学技术员 (MTR)",
    },
    {
        "query": "Medizinische Technologen Laboratoriumsanalytik",
        "default_category": "MTL",
        "hint_zh": "医学检验技术员 (MTL)",
    },
    {
        "query": "Operationstechnische Assistent",
        "default_category": "OTA-ATA",
        "hint_zh": "手术室技术助理 (OTA)",
    },
    {
        "query": "Anästhesietechnische Assistent",
        "default_category": "OTA-ATA",
        "hint_zh": "麻醉技术助理 (ATA)",
    },
    {
        "query": "Mechatroniker Medizintechnik",
        "default_category": "医械工业",
        "hint_zh": "机电一体化技术员 (医疗器械领域)",
    },
    {
        "query": "Elektroniker Geräte Systeme Medizintechnik",
        "default_category": "医械工业",
        "hint_zh": "设备与系统电子技术员 (医疗器械领域)",
    },
    {
        "query": "Feinwerkmechaniker Medizintechnik",
        "default_category": "医械工业",
        "hint_zh": "精密机械师 (医疗与光学器械)",
    },
    {
        "query": "Industriemechaniker Medizintechnik",
        "default_category": "医械工业",
        "hint_zh": "工业机械师 (医疗器械制造)",
    },
    {
        "query": "Pflegefachmann Universitätsklinikum",
        "default_category": "护理",
        "hint_zh": "大学医院临床护理专员 (高津贴保底)",
    },
]

# 公立大学医院与知名医械龙头特征词库（用于优雅降级规则评分及辅助校验）
PUBLIC_OR_MAJOR_EMPLOYER_KEYWORDS: tuple[str, ...] = (
    "universitätsklinik",
    "uniklinik",
    "charité",
    "universitätsmedizin",
    "klinikum",
    "krankenhaus",
    "helios",
    "asklepios",
    "sana ",
    "vivantes",
    "siemens healthineers",
    "siemens",
    "dräger",
    "draeger",
    "b. braun",
    "bbraun",
    "carl zeiss",
    "zeiss",
    "karl storz",
    "fresenius",
    "sartorius",
    "ottobock",
    "eppendorf",
    "roche",
    "philips",
    "olympus",
    "getinge",
    "stryker",
    "medtronic",
    "trumpf",
    "erbe elektromedizin",
    "richard wolf",
    "aesculap",
    "paul hartmann",
    "biotronik",
    "löwenstein",
    "loewenstein",
)

# 政策与薪资自动监控源配置
POLICY_WATCH_SOURCES: list[dict[str, Any]] = [
    {
        "id": "diplo-china-16a",
        "zh_name": "德国驻华使领馆 · §16a 职业培训签证须知",
        "de_name": "Auswärtiges Amt China – Nationales Visum Berufsausbildung (§16a)",
        "url": "https://china.diplo.de/cn-zh/service/visa-einreise",
        "focus_metric": "免自保金最低月薪线：≥ 1,048 € 税前 / ≥ 822 € 净收入",
        "min_diff_chars": 60,
    },
    {
        "id": "make-it-in-germany-ausbildung",
        "zh_name": "Make it in Germany · 双元制签证与资金证明标准",
        "de_name": "Make it in Germany – Visum zur Berufsausbildung",
        "url": "https://www.make-it-in-germany.com/de/visum-aufenthalt/arten/berufsausbildung",
        "focus_metric": "联邦生活费基准（BAföG 挂钩）与每周最多 20 小时兼职许可条款",
        "min_diff_chars": 80,
    },
    {
        "id": "tvaoed-azubi-salary",
        "zh_name": "Öffentlicher-Dienst.Info · 公立医院学徒集体薪资表 TVAöD",
        "de_name": "TVAöD-BBiG / TVAöD-Pflege Ausbildungsvergütung",
        "url": "https://oeffentlicher-dienst.info/tvoed/bund/azubi.html",
        "focus_metric": "公立医院 MTR/MTL/OTA/ATA/Pflege 首年税前薪资（当前 > 1,215 €）",
        "min_diff_chars": 50,
    },
    {
        "id": "bibb-tarif-verguetung",
        "zh_name": "BIBB 联邦职教所 · 全国集体协议学徒津贴统计",
        "de_name": "BIBB – Tarifliche Ausbildungsvergütungen",
        "url": "https://www.bibb.de/ausbildungplus/de/index.php",
        "focus_metric": "金属电气（医械工业）与公共服务行业全国首年均薪动态",
        "min_diff_chars": 80,
    },
]
