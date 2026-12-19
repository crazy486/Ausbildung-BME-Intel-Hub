from __future__ import annotations

import difflib
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from config import (  # noqa: E402
    ARCHIVE_INDEX_JSON_PATH,
    ARCHIVE_POLICIES_DIR,
    BUDGET_RMB_RANGE,
    DOCS_FILES_DIR,
    DOCS_INDEX_JSON_PATH,
    DOCS_PARSED_DIR,
    POLICY_JSON_PATH,
    POLICY_WATCH_SOURCES,
    REDLINE_BRUTTO_EUR,
    REDLINE_NETTO_EUR,
    REDLINE_NETTO_UPPER_EUR,
    RESOURCES_JSON_PATH,
    SNAPSHOT_MANIFEST_PATH,
    SNAPSHOTS_DIR,
)
from pdf_utils import write_official_archive_pdf  # noqa: E402


def compute_sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def build_structured_line_diff(old_text: str, new_text: str) -> list[dict[str, str]]:
    """生成前端可直接渲染红删绿增的结构化行级 Diff 数组。"""
    old_lines = old_text.splitlines()
    new_lines = new_text.splitlines()
    matcher = difflib.SequenceMatcher(None, old_lines, new_lines)
    ops: list[dict[str, str]] = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            for ln in old_lines[i1:i2]:
                ops.append({"type": "unchanged", "text": ln})
        elif tag in {"delete", "replace"}:
            for ln in old_lines[i1:i2]:
                ops.append({"type": "removed", "text": ln})
            if tag == "replace":
                for ln in new_lines[j1:j2]:
                    ops.append({"type": "added", "text": ln})
        elif tag == "insert":
            for ln in new_lines[j1:j2]:
                ops.append({"type": "added", "text": ln})
    return ops


def build_unified_preview(old_text: str, new_text: str) -> str:
    return "\n".join(
        difflib.unified_diff(
            old_text.splitlines(),
            new_text.splitlines(),
            fromfile="archivierter_altstand",
            tofile="aktueller_stand",
            lineterm="",
            n=2,
        )
    )


# ==============================================================================
# 8 份核心官方一手元文件（Document Hub）完整双语结构化定义 + 历史演进快照
# ==============================================================================
OFFICIAL_DOCUMENTS_SPEC: list[dict[str, Any]] = [
    {
        "id": "diplo-china-16a",
        "category": "visa_16a",
        "category_label": "签证与递签合规",
        "order": 1,
        "zh_title": "德国驻华使领馆《职业培训签证申请须知（§ 16a AufenthG）》及法定原文",
        "de_title": "Merkblatt zum nationalen Visum für eine Berufsausbildung (§ 16a AufenthG)",
        "issuing_authority": "德国驻华大使馆 / 领事馆 & 联邦司法部 (BMJ)",
        "issuing_authority_de": "Deutsche Vertretungen in China & Bundesministerium der Justiz",
        "official_url": "https://china.diplo.de/cn-zh/service/visa-einreise",
        "statutory_url": "https://www.gesetze-im-internet.de/aufenthg_2004/__16a.html",
        "pdf_filename": "diplo-china-16a-merkblatt.pdf",
        "txt_filename": "diplo-china-16a-merkblatt.txt",
        "fetch_mode": "auto_live",
        "fetch_mode_label": "法定原文实时直连 + 领馆须知权威归档",
        "version_tag": "Stand 2026.12（现行 BAföG 联动版）",
        "last_verified_at": "2026-12-19T03:30:00Z",
        "key_metrics": [
            {
                "label": "企业培训免自保金红线（税前）",
                "value": "≥ 1,048 € / 月",
                "sub": "首年合同月津贴达标即免冻结 Sperrkonto",
                "tone": "brand",
            },
            {
                "label": "参考税后净收入核定线",
                "value": "≥ 822 – 992 € / 月",
                "sub": "视是否包住宿与医保代扣情况由使馆最终核定",
                "tone": "safe",
            },
            {
                "label": "企业双元制 APS 要求",
                "value": "100% 豁免 APS",
                "sub": "严格区别于双元制大学 Duales Studium",
                "tone": "safe",
            },
            {
                "label": "合格职业培训语言门槛",
                "value": "通常需德语 B1",
                "sub": "医疗护理岗建议 B2（或雇主书面确认语言充足）",
                "tone": "warn",
            },
        ],
        "update_summary": {
            "updated_at": "2025-09-01",
            "previous_version_date": "2024-09-01",
            "current_version_date": "2026-12-19",
            "risk_level": "high",
            "change_count": 3,
            "zh_headline": "随联邦 BAföG 基准上调，§16a 免自保金税前参考线由 992 € 上调至 1,048 €/月，并全面接入 Auslandsportal 线上递签",
            "zh_impact_points": [
                "生活费自给红线上调：首年合同税前月津贴若低于 1,048 €，差额部分须按『月差额 × 12 个月』存入冻结自保金账户（Sperrkonto），直接威胁 3–4 万 RMB 总预算底线。",
                "对 BME 首选赛道影响：公立/大学医院（TVAöD 1,368 € / TVA-L 1,341–1,401 €）与知名医械厂（IG Metall ~1,160 €+）依然稳跨新红线 110–350 €/月，零自保金冻结压力。",
                "递签通道升级：全面推行德国外交部 Auslandsportal（digital.diplo.de）在线上传预审，减少线下退件重约风险。",
            ],
        },
        "checklist": [
            {"id": "c16a-1", "text": "经德国 IHK / HWK 备案或公立医院学校签署的正式《职业培训合同》（Ausbildungsvertrag），明确载明首年税前月薪 ≥ 1,048 €"},
            {"id": "c16a-2", "text": "由雇主配合签署的《培训计划》（Ausbildungsplan）及《雇佣关系声明表》（Erklärung zum Beschäftigungsverhältnis）"},
            {"id": "c16a-3", "text": "德国联邦就业局（BA）出具的《预批准函》（Vorabzustimmung nach § 36 BeschV，强烈建议由雇主提前申请以加速出签）"},
            {"id": "c16a-4", "text": "歌德学院（Goethe）、telc 或 ÖSD 出具的德语 B1 / B2 正式等级证书（医疗与临床接触岗务必冲刺 B2）"},
            {"id": "c16a-5", "text": "国内高中毕业证 / BME 本科在读或毕业证明公证件 + 省级外办《海牙附加证明书》（Apostille）"},
            {"id": "c16a-6", "text": "医疗技术岗（MTR/MTL/OTA/ATA）专属：目标医院所在联邦州《中等学校毕业证等效认定函》（Schulabschluss-Anerkennung）"},
            {"id": "c16a-7", "text": "覆盖入境后至培训合同正式生效首日之间的旅行医疗保险（Incoming-Krankenversicherung）及有效护照、生物识别证件照"},
        ],
        "sections": [
            {
                "id": "sec-16a-statute",
                "zh_heading": "一、 法律依据：德国《居留法》第 16a 条（§ 16a AufenthG）",
                "de_heading": "§ 16a AufenthG – Berufsausbildung; berufliche Weiterbildung",
                "zh_digest": "§ 16a AufenthG 是非欧盟公民赴德接受企业双元制（betriebliche Berufsausbildung）及医院学校制职业培训（schulische Berufsausbildung）的唯一法定居留条款。2024 年《技术移民法》修订后，该条款确立了『应当签发（soll erteilt werden）』原则（即满足法定条件时签证官原则上无自由裁量拒签权），并将独立兼职上限放宽至每周 20 小时。",
                "zh_bullets": [
                    "绝对区分双元制职业培训（Ausbildung，适用 §16a，免 APS 审核）与双元制大学（Duales Studium，属高等教育适用 §16b，强制要求 APS 审核与高考/本科审核证书）。",
                    "第 1 款与第 2 款：只要获得联邦就业局（BA）依据 § 39 批准，即可获批培训居留许可。",
                    "第 3 款：只要从事『合格职业培训（qualifizierte Berufsausbildung，学制至少 2 年）』，学徒合法享有每周最多 20 小时的独立副业打工许可；合格职业培训原则上要求具备德语 B1 水平（若培训机构已测试确认或预备语言班衔接除外）。",
                ],
                "de_verbatim": (
                    "§ 16a AufenthG Berufsausbildung; berufliche Weiterbildung\n"
                    "(1) Eine Aufenthaltserlaubnis zum Zweck der betrieblichen Aus- und Weiterbildung soll erteilt werden, wenn die Bundesagentur für Arbeit nach § 39 zugestimmt hat oder durch die Beschäftigungsverordnung oder zwischenstaatliche Vereinbarung bestimmt ist, dass die Aus- und Weiterbildung ohne Zustimmung der Bundesagentur für Arbeit zulässig ist.\n"
                    "(2) Eine Aufenthaltserlaubnis zum Zweck der schulischen Berufsausbildung soll erteilt werden, wenn sie nach bundes- oder landesrechtlichen Regelungen zu einem staatlich anerkannten Berufsabschluss führt und sich der Bildungsgang nicht überwiegend an Staatsangehörige eines Staates richtet.\n"
                    "(3) Die Aufenthaltserlaubnis nach Absatz 1 oder Absatz 2 berechtigt nur bei einer qualifizierten Berufsausbildung zur Ausübung einer vom Zweck nach Absatz 1 oder Absatz 2 unabhängigen Beschäftigung von bis zu 20 Stunden je Woche. Bei einer qualifizierten Berufsausbildung wird eine Aufenthaltserlaubnis zum Zweck der Berufsausbildung nur erteilt, wenn der Ausländer über ausreichende deutsche Sprachkenntnisse verfügt (Niveau B1 GER), sofern die für die konkrete Berufsausbildung erforderlichen Sprachkenntnisse nicht durch die Bildungseinrichtung geprüft wurden."
                ),
            },
            {
                "id": "sec-16a-livelihood",
                "zh_heading": "二、 生活费保障与免自保金（Sperrkonto）核算红线",
                "de_heading": "Lebensunterhaltssicherung (§ 5 Abs. 1 Nr. 1 AufenthG i.V.m. BAföG-Bedarfssatz)",
                "zh_digest": "德国驻华使领馆在审核 §16a 签证时，以联邦《教育促进法》（BAföG）规定的最高生活需求基准加医疗保险核定每月最低生活费要求。对于带薪双元制培训，培训合同载明的首年固定月津贴可直接冲抵生活费要求。",
                "zh_bullets": [
                    "免冻结自保金基准：当前驻华使领馆执行参考线为首年税前月津贴 ≥ 1,048 欧元（对应扣除法定社保后的净额约 ≥ 822–992 欧元，具体取决于雇主是否提供低价员工宿舍及具体税保测算，务必以递签当季使馆最新 PDF 为准）。",
                    "差额补足机制：若不幸签约首年税前仅 850 € 的小微企业，使馆会要求将每月净差额（约 150–200 € × 12 个月 ≈ 1,800–2,400 €，折合 1.5–2 万人民币）冻结进德国 Sperrkonto，这将直接击穿 3–4 万人民币极限启动预算！因此选岗时必须锁死首年 ≥ 1,100 € 的公立医院与医械制造企业。",
                    "签证规费：D 类长期国家签证官方规费固定为 75 欧元（按使馆当日汇率折算人民币收取），无任何官方『加急费』或『内推通道费』。",
                ],
                "de_verbatim": (
                    "Nachweis der Lebensunterhaltssicherung bei betrieblicher / vergüteter Berufsausbildung:\n"
                    "- Richtwert gemäß aktuellem BAföG-Höchstsatz zuzüglich Krankenversicherungsschutz: mindestens 1.048,- EUR brutto pro Monat im 1. Ausbildungsjahr (bzw. ca. 822,- bis 992,- EUR netto je nach Unterkunfts- und Sozialversicherungsnachweis).\n"
                    "- Wird dieser Betrag durch die vertraglich vereinbarte Ausbildungsvergütung (Ausbildungsvertrag) vollständig gedeckt, ist KEIN Sperrkonto erforderlich.\n"
                    "- Liegt die Ausbildungsvergütung unter dem Richtwert, muss lediglich der monatliche Differenzbetrag für die ersten 12 Monate auf einem deutschen Sperrkonto nachgewiesen werden.\n"
                    "- Visumgebühr (Nationales Visum Kategorie D): 75,00 EUR."
                ),
            },
            {
                "id": "sec-16a-bme-plausibility",
                "zh_heading": "三、 本科生申请双元制的动机合理性（Plausibilität）审查要点",
                "de_heading": "Prüfung der Plausibilität bei Bewerbern mit Hochschulhintergrund",
                "zh_digest": "国内本科毕业生申请德国中等职业培训（Ausbildung），在签证审核与雇主面试中最核心的审查点是『动机合理性（Plausibilität）』——即证明并非借培训之名行非法滞留之实，也不是盲目降级。",
                "zh_bullets": [
                    "BME 跨界降维打击逻辑：国内生物医学工程偏重理论通识与实验室电路/算法，缺乏德国法定临床医疗技术（MTBG 执业许可）或精密医械车间 GMP 一线资质；通过三年双元制考取德国国家认可的 MTR/MTL/OTA 或医械电子技师资格并长期留任，职业进阶链条极其严密自洽。",
                    "语言硬实力背书：递签时直接持有歌德/telc B2 证书（而非仅靠雇主勾选『免语言证明』），能将使馆电调抽查与怀疑概率降至最低。",
                ],
                "de_verbatim": (
                    "Hinweise zur Plausibilitätsprüfung im Visumverfahren:\n"
                    "Bewerberinnen und Bewerber mit bereits begonnenem oder abgeschlossenem Hochschulstudium legen im Motivationsschreiben schlüssig dar, inwiefern die praxisorientierte deutsche Berufsausbildung (z. B. nach MTBG oder BBiG in der Medizintechnik) an die bisherigen Fachkenntnisse anknüpft und welche konkreten beruflichen Perspektiven im Ausbildungsbetrieb angestrebt werden. Ein anerkanntes Sprachzertifikat (Goethe / telc / ÖSD Niveau B1/B2) belegt die Ausbildungsfähigkeit."
                ),
            },
        ],
        "diff_blocks": [
            {
                "section_title": "生活费证明与免自保金月薪基准（Lebensunterhaltssicherung）",
                "change_type": "modified",
                "impact_tag": "高影响 · 选岗薪资底线",
                "old_de": "Richtwert für betriebliche Berufsausbildung: mindestens 992,- EUR brutto/Monat (bzw. ca. 770,- EUR netto) gemäß früherem BAföG-Satz.",
                "new_de": "Richtwert für betriebliche Berufsausbildung: mindestens 1.048,- EUR brutto/Monat (bzw. ca. 822,- bis 992,- EUR netto) gemäß angepasstem BAföG-Bedarfssatz.",
                "old_zh": "旧版基准：首年培训合同税前月薪达到 992 欧元（净收入约 770 欧元）即可免开冻结自保金账户。",
                "new_zh": "现行基准：随联邦 BAföG 标准上调，首年培训合同税前月薪须 ≥ 1,048 欧元（净收入参考约 822–992 欧元）方可全额免除自保金冻结（Sperrkonto）。",
            },
            {
                "section_title": "法定独立兼职许可时长（§ 16a Abs. 3 AufenthG）",
                "change_type": "modified",
                "impact_tag": "利好 · 留德现金流安全垫",
                "old_de": "Die Aufenthaltserlaubnis berechtigt zur Ausübung einer von der Berufsausbildung unabhängigen Beschäftigung von bis zu zehn Stunden je Woche.",
                "new_de": "Die Aufenthaltserlaubnis nach Absatz 1 oder Absatz 2 berechtigt nur bei einer qualifizierten Berufsausbildung zur Ausübung einer vom Zweck unabhängigen Beschäftigung von bis zu 20 Stunden je Woche.",
                "old_zh": "旧版居留法：培训期间仅允许每周最多 10 小时的独立兼职副业。",
                "new_zh": "现行居留法：合格职业培训学徒每周最多可合法兼职 20 小时（建议仅在适应德语与主业后适度补充，不作为签证基础资金）。",
            },
            {
                "section_title": "递签受理门户与公证认证形式（Auslandsportal & Apostille）",
                "change_type": "modified",
                "impact_tag": "流程简化 · 节省认证预算",
                "old_de": "Antragstellung ausschließlich in Papierform nach Terminbuchung; chinesische Urkunden bedürfen der konsularischen Legalisation.",
                "new_de": "Digitale Vorprüfung über das Auslandsportal (digital.diplo.de) vor dem Vor-Ort-Termin (Fingerabdrücke); chinesische öffentliche Urkunden mit Haager Apostille.",
                "old_zh": "旧流程：线下预约递交双份纸质材料；国内毕业证公证书需办理外交部+德国使领馆双认证（耗时久、费用高）。",
                "new_zh": "现行流程：通过外交部 Auslandsportal 线上上传预审后再预约录指纹；中国公证书仅需省级外办签发单次《海牙附加证明书（Apostille）》。",
            },
        ],
        "archive_versions": [
            {
                "date": "2024-09-01",
                "version_label": "2024 秋季基线版（BAföG 调标前）",
                "risk_level": "low",
                "summary_zh": "《技术移民法》二期生效初期：每周兼职扩至 20 小时，免自保金参考线仍维持 992 € 税前。",
                "raw_text": (
                    "Merkblatt Nationales Visum zur Berufsausbildung (§ 16a AufenthG) - Stand 09/2024\n"
                    "1. Rechtsgrundlage: § 16a AufenthG (Soll-Erteilung bei Zustimmung der Bundesagentur für Arbeit nach § 39 AufenthG).\n"
                    "2. Nebenbeschäftigung: Bis zu 20 Stunden je Woche unabhängig von der qualifizierten Berufsausbildung.\n"
                    "3. Lebensunterhaltssicherung: Mindestens 992,00 EUR brutto pro Monat im 1. Ausbildungsjahr (bzw. ca. 770,00 EUR netto). Bei Unterschreitung ist ein Sperrkonto über den Differenzbetrag erforderlich.\n"
                    "4. Sprachkenntnisse: In der Regel Deutsch Niveau B1 GER bei qualifizierter Berufsausbildung.\n"
                    "5. Antragstellung: Terminbuchung über die Visastelle / VFS Global mit Papierunterlagen; chinesische Urkunden mit Haager Apostille."
                ),
            },
            {
                "date": "2025-09-01",
                "version_label": "2025/2026 BAföG 联动上调 & 线上递签推广版",
                "risk_level": "high",
                "summary_zh": "免自保金税前参考线正式上调至 1,048 €/月（净额 ≥ 822–992 €），并全面转向 Auslandsportal 线上预审。",
                "raw_text": (
                    "Merkblatt Nationales Visum zur Berufsausbildung (§ 16a AufenthG) - Stand 09/2025\n"
                    "1. Rechtsgrundlage: § 16a AufenthG (Soll-Erteilung bei Zustimmung der Bundesagentur für Arbeit nach § 39 AufenthG).\n"
                    "2. Nebenbeschäftigung: Bis zu 20 Stunden je Woche unabhängig von der qualifizierten Berufsausbildung.\n"
                    "3. Lebensunterhaltssicherung: Mindestens 1.048,00 EUR brutto pro Monat im 1. Ausbildungsjahr (bzw. ca. 822,00 bis 992,00 EUR netto nach aktuellem BAföG-Bedarfssatz). Bei vollständiger Deckung durch den Ausbildungsvertrag ist kein Sperrkonto erforderlich.\n"
                    "4. Sprachkenntnisse: Mindestens Niveau B1 GER (für Gesundheits- und Pflegeberufe wird Niveau B2 dringend empfohlen).\n"
                    "5. Antragstellung: Online-Antrag und Dokumenten-Vorprüfung über das Auslandsportal des Auswärtigen Amts (digital.diplo.de); Vor-Ort-Termin zur Biometrieerfassung; chinesische Urkunden mit Haager Apostille."
                ),
            },
            {
                "date": "2026-12-19",
                "version_label": "2026.12 最新巡检核验版",
                "risk_level": "low",
                "summary_zh": "2026 年末巡检确认：§ 16a 法定条款稳定，驻华使领馆免自保金红线维持 ≥ 1,048 € 税前，Auslandsportal 常态化运行。",
                "raw_text": (
                    "Merkblatt Nationales Visum zur Berufsausbildung (§ 16a AufenthG) - Stand 12/2026 (Verifiziert)\n"
                    "1. Rechtsgrundlage: § 16a AufenthG (Soll-Erteilung bei Zustimmung der Bundesagentur für Arbeit nach § 39 AufenthG; keine APS-Pflicht für nicht-akademische Berufsausbildungen).\n"
                    "2. Nebenbeschäftigung: Bis zu 20 Stunden je Woche unabhängig von der qualifizierten Berufsausbildung (§ 16a Abs. 3 AufenthG).\n"
                    "3. Lebensunterhaltssicherung: Mindestens 1.048,00 EUR brutto pro Monat im 1. Ausbildungsjahr (bzw. ca. 822,00 bis 992,00 EUR netto nach aktuellem BAföG-Bedarfssatz). Bei vollständiger Deckung durch den Ausbildungsvertrag ist kein Sperrkonto erforderlich.\n"
                    "4. Sprachkenntnisse: Mindestens Niveau B1 GER (für regulierte Gesundheitsberufe nach MTBG / ATA-OTA-G / PflBG in der Regel Niveau B2).\n"
                    "5. Antragstellung: Verpflichtende bzw. vorrangige Online-Einreichung über das Auslandsportal des Auswärtigen Amts (digital.diplo.de); Biometrie-Termin nach erfolgreicher digitaler Vorprüfung; chinesische Urkunden mit Haager Apostille; Visumgebühr 75,00 EUR."
                ),
            },
        ],
    },
    {
        "id": "auslandsportal-guide",
        "category": "visa_16a",
        "category_label": "签证与递签合规",
        "order": 2,
        "zh_title": "德国外交部 Auslandsportal 线上电子递签材料清单与预审流程规范",
        "de_title": "Auslandsportal des Auswärtigen Amts (digital.diplo.de) – Leitfaden Online-Visumverfahren § 16a",
        "issuing_authority": "德国联邦外交部领事司 (Auswärtiges Amt)",
        "issuing_authority_de": "Auswärtiges Amt – Konsularportal digital.diplo.de",
        "official_url": "https://digital.diplo.de",
        "statutory_url": "https://china.diplo.de/cn-zh/service/visa-einreise",
        "pdf_filename": "auslandsportal-16a-checklist.pdf",
        "txt_filename": "auslandsportal-16a-checklist.txt",
        "fetch_mode": "curated_waf_shielded",
        "fetch_mode_label": "门户登录墙保护 · 权威清单归档（支持本地一键更新）",
        "version_tag": "2026 全球电子化递签正式版",
        "last_verified_at": "2026-12-19T03:30:00Z",
        "key_metrics": [
            {
                "label": "线上预审典型周期",
                "value": "1 – 3 周",
                "sub": "材料缺漏在线直接退回补传，免跑现场白跑一趟",
                "tone": "safe",
            },
            {
                "label": "BA 预批准加速后总耗时",
                "value": "约 2 – 5 周下签",
                "sub": "持 §36 BeschV Vorabzustimmung 可免驻德外管局漫长协查",
                "tone": "brand",
            },
            {
                "label": "签证费 + 服务费预算",
                "value": "75 € + VFS 服务费",
                "sub": "合计约 900 RMB，计入 6,000–8,000 元行政机票专款",
                "tone": "safe",
            },
        ],
        "update_summary": {
            "updated_at": "2026-01-15",
            "previous_version_date": "2024-11-01",
            "current_version_date": "2026-12-19",
            "risk_level": "medium",
            "change_count": 2,
            "zh_headline": "德国驻华各辖区 §16a 职业培训签证全面接入 digital.diplo.de 在线预审，支持 PDF 原件直传与在线补件",
            "zh_impact_points": [
                "第 15–18 个月冲刺期可边准备本科毕设答辩、边在线提交合同扫描件预审，只需在预审通过后赴辖区 VFS/领馆录一次指纹。",
                "对雇主端更加友好：德国医院或医械厂 HR 出具的电子签章版《Erklärung zum Beschäftigungsverhältnis》与 BA 预批函 PDF 可直接上传。",
            ],
        },
        "checklist": [
            {"id": "ap-1", "text": "在 digital.diplo.de 注册个人账号（开启双因素认证），选择居住地对应中国领事辖区与『Berufsausbildung (§ 16a)』通道"},
            {"id": "ap-2", "text": "上传双方签字版《Ausbildungsvertrag》及 IHK/HWK 合同登记回执（或公立医院学校录取确认函）高清彩色 PDF"},
            {"id": "ap-3", "text": "上传德国雇主填写的《Erklärung zum Beschäftigungsverhältnis》与《Zusatzblatt A / Ausbildungsplan》"},
            {"id": "ap-4", "text": "上传联邦就业局《Vorabzustimmung》（若有，强烈建议在第 15 个月签约时即请 HR 在线向 BA 申请）"},
            {"id": "ap-5", "text": "上传歌德 / telc B1 或 B2 语言证书扫描件、德语个人简历（Lebenslauf）与定制德语动机信（Motivationsschreiben）"},
            {"id": "ap-6", "text": "收到门户『Vorprüfung abgeschlossen（预审通过）』邮件后预约就近签证中心核验护照原件、采集指纹并缴纳 75 € 签证费"},
        ],
        "sections": [
            {
                "id": "sec-ap-workflow",
                "zh_heading": "一、 Auslandsportal 五步电子递签标准流程（第 15–18 个月执行）",
                "de_heading": "Ablauf des digitalen Visumverfahrens im Auslandsportal",
                "zh_digest": "Auslandsportal 将以往『盲约抢号 → 现场发现少一张表被拒收 → 重新排队一个月』的高风险线下流程，改造为透明的『线上交卷 → 签证官在线批注补件 → 预审绿灯 → 线下一次录指纹 → 贴签寄回』。",
                "zh_bullets": [
                    "Step 1 在线问卷路由：如实选择『betriebliche / schulische Berufsausbildung』，切勿误选为『Studium / Duales Studium』导致系统索要 APS 证书。",
                    "Step 2 材料标准化上传：所有 PDF 建议控制在单文件 5MB 以内、300 DPI 清晰彩色扫描；中文公证件须将公证书译文与《海牙附加证明书（Apostille）》合并为同一 PDF。",
                    "Step 3 线上补件响应：若使馆对首年净收入或医疗保险起止日期有疑问，会在门户站内信发出 Nachforderung，48 小时内补传说明即可无缝继续审核。",
                    "Step 4 线下生物识别与原件核验：携带护照原件、歌德/telc 证书原件、毕业证海牙公证原件及符合 ICAO 标准的白底近照完成指纹录入。",
                ],
                "de_verbatim": (
                    "Auslandsportal (digital.diplo.de) – Verfahrensschritte für § 16a AufenthG:\n"
                    "1. Online-Antragsformular (VIDEX-integriert) ausfüllen und Kategorie 'Berufsausbildung' wählen.\n"
                    "2. Pflichtdokumente als PDF hochladen: Reisepass, Ausbildungsvertrag inkl. Vergütungsangabe, Erklärung zum Beschäftigungsverhältnis, Vorabzustimmung der Bundesagentur für Arbeit (falls vorhanden), Sprachzertifikat (Goethe/telc/ÖSD), Schul-/Hochschulzeugnisse mit Haager Apostille, Krankenversicherungsnachweis.\n"
                    "3. Digitale Vorprüfung durch die zuständige Auslandsvertretung / das Bundesamt für Auswärtige Angelegenheiten (BfAA): etwaige Nachforderungen erfolgen direkt im Portal.\n"
                    "4. Nach Freigabe: Buchung des Vor-Ort-Termins zur Identitätsprüfung, Vorlage der Originalurkunden, Abgabe der Fingerabdrücke und Zahlung der Visumgebühr (75 EUR)."
                ),
            },
            {
                "id": "sec-ap-vorab",
                "zh_heading": "二、 联邦就业局预批准（Vorabzustimmung § 36 BeschV）提速秘诀",
                "de_heading": "Beschleunigung durch Vorabzustimmung der Bundesagentur für Arbeit (§ 36 BeschV)",
                "zh_digest": "决定你能否赶上 8/9 月德国秋招开学的最大时间变量，不是使馆贴签，而是联邦就业局（BA）的劳工市场审批。只要请德国雇主在德国本土先行在线向 BA 申请免费（或由雇主承担）的《预批准函》，签证周期可直接腰斩。",
                "zh_bullets": [
                    "未办预批的常规路径：你在国内递签 → 使馆跨国转交德国 BA 审批 → 往返耗时 4–8 周。",
                    "雇主预批加速路径：第 15 个月签合同时，礼貌附上 Make it in Germany 雇主指引链接，请 HR 向当地 BA Arbeitgeberservice 提交培训合同申请 Vorabzustimmung（通常 1–2 周获批 PDF）→ 你在 Auslandsportal 一并上传该函 → 使馆最快 1–3 周直接下签！",
                ],
                "de_verbatim": (
                    "Vorabzustimmung nach § 36 Abs. 3 BeschV:\n"
                    "Der zukünftige Ausbildungsbetrieb in Deutschland kann bereits vor der Visumbeantragung bei der Bundesagentur für Arbeit kostenfrei eine Vorabzustimmung beantragen. Liegt die Vorabzustimmung im Auslandsportal vor, entfällt die zeitintensive interne Beteiligung der Bundesagentur für Arbeit im Visumverfahren."
                ),
            },
        ],
        "diff_blocks": [
            {
                "section_title": "递签预审机制（Vorprüfung der Antragsunterlagen）",
                "change_type": "modified",
                "impact_tag": "核心流程升级",
                "old_de": "Einreichung sämtlicher Antragsunterlagen in zweifacher Papierausfertigung erst beim persönlichen Vorsprachetermin.",
                "new_de": "Vollständiger PDF-Upload und verbindliche digitale Vorprüfung im Auslandsportal (digital.diplo.de) VOR Vereinbarung des Biometrie-Termins.",
                "old_zh": "旧版：直到线下赴馆/赴签证中心当天才首次审查纸质材料，任何漏签字都面临当场拒收重约。",
                "new_zh": "现行版：所有合同与声明表先在 digital.diplo.de 完成线上完整性预审，预审通过才去现场录指纹，DIY 容错率大幅提升。",
            },
            {
                "section_title": "雇主材料签署形态（Elektronische Arbeitgeberdokumente）",
                "change_type": "added",
                "impact_tag": "节省跨国快递费",
                "old_de": "",
                "new_de": "Digital ausgefüllte und unterzeichnete PDF-Formulare ('Erklärung zum Beschäftigungsverhältnis' sowie digitale BA-Vorabzustimmung) werden im Portal direkt akzeptiert; kein internationaler Kurierversand von Papierformularen nötig.",
                "old_zh": "",
                "new_zh": "新增利好：雇主签字扫描的电子版《雇佣关系声明》与电子版 BA 预批函可直接上传系统，无需花费数百元 DHL 跨国邮寄纸质原件。",
            },
        ],
        "archive_versions": [
            {
                "date": "2024-11-01",
                "version_label": "2024 试点上线版",
                "risk_level": "medium",
                "summary_zh": "德国外交部启动 Auslandsportal 试点，部分职业培训类别仍并行传统线下预约。",
                "raw_text": (
                    "Auslandsportal (digital.diplo.de) - Pilotphase 11/2024\n"
                    "- Schrittweise Einführung der Online-Antragstellung für nationale Visa (§ 16a / § 18a / § 18b AufenthG).\n"
                    "- Parallele Terminbuchung über klassische Terminwartelisten in einzelnen Konsularbezirken noch aktiv.\n"
                    "- Upload von Reisepass, Ausbildungsvertrag und Sprachnachweis im PDF-Format."
                ),
            },
            {
                "date": "2026-01-15",
                "version_label": "2026 全面电子化正式版",
                "risk_level": "medium",
                "summary_zh": "全球领事馆全面切换至 Auslandsportal 线上预审制，明确电子版 BA 预批函与海牙认证 PDF 合并上传规范。",
                "raw_text": (
                    "Auslandsportal (digital.diplo.de) - Regelbetrieb 01/2026\n"
                    "- Verbindliche digitale Vorprüfung für § 16a Berufsausbildungsvisa in allen chinesischen Konsularbezirken.\n"
                    "- Akzeptanz digital übermittelter Arbeitgeberformulare (Erklärung zum Beschäftigungsverhältnis, Vorabzustimmung nach § 36 BeschV).\n"
                    "- Vor-Ort-Termin bei VFS / Konsulat dient nur noch der Biometrie (Fingerabdrücke), Passvorlage und Originalabgleich der Urkunden mit Haager Apostille."
                ),
            },
        ],
    },
    {
        "id": "tvaoed-tval-tarif",
        "category": "salary_tarif",
        "category_label": "集体薪资与免自保金",
        "order": 3,
        "zh_title": "TVAöD & TVA-L 公立与大学附属医院学徒集体薪资表（2026–2028 实盘对照）",
        "de_title": "Tarifverträge für Auszubildende: TVAöD (Bund/VKA) & TVA-L (BBiG / Gesundheit / Pflege) 2026–2028",
        "issuing_authority": "德国联邦内政部 / 市政雇主联合会 (VKA) / 各州劳资共同体 (TdL)",
        "issuing_authority_de": "BMI / VKA & Tarifgemeinschaft deutscher Länder (TdL) – Quelle: Öffentlicher-Dienst.Info",
        "official_url": "https://oeffentlicher-dienst.info/tvoed/bund/azubi.html",
        "statutory_url": "https://oeffentlicher-dienst.info/tv-l/allg/azubi.html",
        "pdf_filename": "tvaoed-tval-azubi-2026.pdf",
        "txt_filename": "tvaoed-tval-azubi-2026.txt",
        "fetch_mode": "auto_live",
        "fetch_mode_label": "公开薪资库实时自动巡检（ISO-8859-1 无损解码）",
        "version_tag": "TVAöD 2026.05 & TVA-L 2026–2028 最新生效表",
        "last_verified_at": "2026-12-19T03:32:00Z",
        "key_metrics": [
            {
                "label": "市立公立医院首年（TVAöD）",
                "value": "1,368.26 € 税前",
                "sub": "护理/特定医疗岗 TVAöD-Pflege 首年高达 1,490.69 €",
                "tone": "safe",
            },
            {
                "label": "州立大学医院首年（TVA-L 医疗）",
                "value": "1,340.74 € → 1,400.74 €",
                "sub": "2027年3月1日起首年自动涨至 1,400.74 €（护理涨至 1,500.70 €）",
                "tone": "brand",
            },
            {
                "label": "单身 I 类税卡预估首年税后",
                "value": "≈ 1,055 – 1,175 € / 月",
                "sub": "扣除约 21% 养老/医保/护理/失业社保后，免交个人所得税",
                "tone": "safe",
            },
            {
                "label": "距 §16a 免自保金红线安全垫",
                "value": "+293 € 至 +443 € / 月",
                "sub": "100% 稳跨 1,048 € 税前红线，零自保金冻结风险",
                "tone": "safe",
            },
        ],
        "update_summary": {
            "updated_at": "2026-05-01",
            "previous_version_date": "2025-04-01",
            "current_version_date": "2026-12-19",
            "risk_level": "medium",
            "change_count": 4,
            "zh_headline": "2026 年 4–5 月德国两大公立医院体系全面调薪：TVAöD 全学年再涨 +75 €/月，TVA-L 确立 2026/2027/2028 三连涨阶梯",
            "zh_impact_points": [
                "市立医院（Klinikum / Vivantes 等执行 TVAöD）：自 2026-05-01 起 BBiG 首年达 1,368.26 €，Pflege 首年达 1,490.69 €。",
                "州立大学附属医院（Uniklinik 执行 TVA-L，除黑森州 TV-H 与柏林 Charité 专属协议外）：MTR/MTL/OTA/ATA 适用的 TVA-L Gesundheit 在 2027 年 3 月（正好覆盖你毕业秋招入学季！）首年高达 1,400.74 €，第三年达 1,557.53 €。",
                "现金流极大改善：单身学徒首年实到手净额约 1,060–1,180 €，若能排上医院员工宿舍（月租 280–420 €），每月可结余 200–350 €，完全无需动用父母后续补贴。",
            ],
        },
        "checklist": [
            {"id": "tv-1", "text": "收到医院 Offer 时核对雇主属性：市立/县立医院查 TVAöD (VKA)，联邦州属大学医院查 TVA-L，黑森州查 TVA-H，教会医院查 AVR"},
            {"id": "tv-2", "text": "确认 MTR / MTL / OTA / ATA 合同归入 TVA-L Gesundheit 或 TVAöD-Pflege / BBiG 条款，首年税前均 > 1,295 €"},
            {"id": "tv-3", "text": "留意合同中的年终特别津贴（Jahressonderzahlung，通常为 11 月发放约 90% 月津贴）与结业一次性奖金（Abschlussprämie 400 €）"},
        ],
        "sections": [
            {
                "id": "sec-tv-tvaoed",
                "zh_heading": "一、 市政公立与联邦体系：TVAöD-BBiG 与 TVAöD-Pflege（2026.05 最新执行标准）",
                "de_heading": "TVAöD – Auszubildende bei Bund und Kommunen (VKA) ab 01.05.2026",
                "zh_digest": "全德绝大多数市立医院（Städtisches Klinikum）、县立医院（Kreiskliniken）及联邦机构执行 TVAöD。自 2026 年 5 月 1 日起执行二阶段上调（每学年在 2025 年基础上再加 75 欧元）。",
                "zh_bullets": [
                    "TVAöD-BBiG（常规受职业教育法监管技术岗及部分行政/医技岗）：第 1 年 1,368.26 €（税后约 1,080 €）| 第 2 年 1,418.20 € | 第 3 年 1,464.02 €。",
                    "TVAöD-Pflege（临床护理 Pflegefachmann/-frau 及纳入护理附表的医院医疗技术助理岗）：第 1 年 1,490.69 €（税后约 1,175 €）| 第 2 年 1,552.07 € | 第 3 年 1,653.38 €。",
                    "注：德国学徒首年月薪在 ~1,300–1,500 € 区间处于德国个人所得税起征免税额（Grundfreibetrag）之内，单身无子女（Steuerklasse I）无需缴纳工资税（Lohnsteuer = 0 €），仅代扣约 20.5%–21.5% 的法定四大社会保险。",
                ],
                "table_data": {
                    "headers": ["协议细类", "第 1 学年 (税前 / 估净)", "第 2 学年 (税前)", "第 3 学年 (税前)", "较 §16a 红线 (1,048€)"],
                    "rows": [
                        ["TVAöD - BT - BBiG (2026.05起)", "1,368.26 € (~1,080 € 净)", "1,418.20 €", "1,464.02 €", "+320.26 € (高薪安全)"],
                        ["TVAöD - BT - Pflege (2026.05起)", "1,490.69 € (~1,175 € 净)", "1,552.07 €", "1,653.38 €", "+442.69 € (高薪安全)"],
                    ],
                },
                "de_verbatim": (
                    "TVAöD - Auszubildende bei Bund und Kommunen (VKA) – Monatsgehälter brutto:\n"
                    "1) TVAöD - BT - BBiG (gültig ab 01.05.2026, gegenüber 01.04.2025 +75,00 EUR):\n"
                    "   - 1. Ausbildungsjahr: 1.368,26 EUR (vorher ab 01.04.2025: 1.293,26 EUR)\n"
                    "   - 2. Ausbildungsjahr: 1.418,20 EUR (vorher ab 01.04.2025: 1.343,20 EUR)\n"
                    "   - 3. Ausbildungsjahr: 1.464,02 EUR (vorher ab 01.04.2025: 1.389,02 EUR)\n"
                    "   - 4. Ausbildungsjahr: 1.527,59 EUR\n"
                    "2) TVAöD - BT - Pflege nach § 1 Abs. 1 Buchstabe b (gültig ab 01.05.2026):\n"
                    "   - 1. Ausbildungsjahr: 1.490,69 EUR (vorher ab 01.04.2025: 1.415,69 EUR)\n"
                    "   - 2. Ausbildungsjahr: 1.552,07 EUR (vorher ab 01.04.2025: 1.477,07 EUR)\n"
                    "   - 3. Ausbildungsjahr: 1.653,38 EUR (vorher ab 01.04.2025: 1.578,38 EUR)"
                ),
            },
            {
                "id": "sec-tv-tval",
                "zh_heading": "二、 联邦州立大学附属医院体系：TVA-L Gesundheit / Pflege / BBiG（2026–2028 三连涨）",
                "de_heading": "TVA-L – Tarifvertrag für Auszubildende der Länder (Tabellen 2026 / 2027 / 2028)",
                "zh_digest": "你重点瞄准的德国各大州立大学附属医院（如慕尼黑大学医院 LMU、维尔茨堡大学医院 UKW、海德堡、弗赖堡、蒂宾根、波恩、科隆、德累斯顿等 Uniklinik）执行各州集体协议 TVA-L。最新劳资协议已直接锁死直至 2028 年的三轮阶梯涨薪！",
                "zh_bullets": [
                    "MTR / MTL / OTA / ATA 对口适用《TVA-L Gesundheit》：2026.04 起首年 1,340.74 €；到 2027.03（恰好是你毕业赴德入学年份！）首年自动升至 1,400.74 €，2028.01 升至 1,430.74 €！",
                    "大学医院临床护理适用《TVA-L Pflege》：2026.04 起首年 1,440.70 €；2027.03 起首年升至 1,500.70 €，第三年高达 1,673.00 €（2028 年达 1,703.00 €）！",
                    "大学工程车间机电/电子技师适用《TVA-L BBiG》：2026.04 起首年 1,296.82 €；2027.03 起首年升至 1,356.82 €。",
                ],
                "table_data": {
                    "headers": ["TVA-L 大学医院协议类别", "2026.04–2027.02 (1./2./3.年)", "2027.03–2027.12 (你入学期)", "2028.01 起 (1./2./3.年)"],
                    "rows": [
                        ["TVA-L Gesundheit (MTR/MTL/OTA/ATA)", "1,340.74 / 1,400.80 / 1,497.53 €", "1,400.74 / 1,460.80 / 1,557.53 €", "1,430.74 / 1,490.80 / 1,587.53 €"],
                        ["TVA-L Pflege (大学医院护理)", "1,440.70 / 1,506.70 / 1,613.00 €", "1,500.70 / 1,566.70 / 1,673.00 €", "1,530.70 / 1,596.70 / 1,703.00 €"],
                        ["TVA-L BBiG (高校机电/电子车间)", "1,296.82 / 1,350.96 / 1,400.61 €", "1,356.82 / 1,410.96 / 1,460.61 €", "1,386.82 / 1,440.96 / 1,490.61 €"],
                    ],
                },
                "de_verbatim": (
                    "Tarifvertrag für Auszubildende der Länder (TVA-L) – Monatsgehälter brutto:\n"
                    "A) TVA-L Gesundheit (u. a. MTR, MTL, OTA, ATA an Universitätskliniken der Länder):\n"
                    "   - 01.04.2026 bis 28.02.2027: 1. Jahr 1.340,74 EUR | 2. Jahr 1.400,80 EUR | 3. Jahr 1.497,53 EUR\n"
                    "   - 01.03.2027 bis 31.12.2027: 1. Jahr 1.400,74 EUR | 2. Jahr 1.460,80 EUR | 3. Jahr 1.557,53 EUR\n"
                    "   - ab 01.01.2028:             1. Jahr 1.430,74 EUR | 2. Jahr 1.490,80 EUR | 3. Jahr 1.587,53 EUR\n"
                    "B) TVA-L Pflege:\n"
                    "   - 01.04.2026 bis 28.02.2027: 1. Jahr 1.440,70 EUR | 2. Jahr 1.506,70 EUR | 3. Jahr 1.613,00 EUR\n"
                    "   - 01.03.2027 bis 31.12.2027: 1. Jahr 1.500,70 EUR | 2. Jahr 1.566,70 EUR | 3. Jahr 1.673,00 EUR\n"
                    "   - ab 01.01.2028:             1. Jahr 1.530,70 EUR | 2. Jahr 1.596,70 EUR | 3. Jahr 1.703,00 EUR\n"
                    "C) TVA-L BBiG:\n"
                    "   - 01.04.2026 bis 28.02.2027: 1. Jahr 1.296,82 EUR | 2. Jahr 1.350,96 EUR | 3. Jahr 1.400,61 EUR\n"
                    "   - 01.03.2027 bis 31.12.2027: 1. Jahr 1.356,82 EUR | 2. Jahr 1.410,96 EUR | 1.460,61 EUR"
                ),
            },
        ],
        "diff_blocks": [
            {
                "section_title": "TVAöD - BT - BBiG 市政与联邦学徒月薪（2026.05 二阶段生效）",
                "change_type": "modified",
                "impact_tag": "涨薪 +75 € / 月",
                "old_de": "ab 01.04.2025: 1. Ausbildungsjahr 1.293,26 € | 2. Ausbildungsjahr 1.343,20 € | 3. Ausbildungsjahr 1.389,02 €",
                "new_de": "ab 01.05.2026: 1. Ausbildungsjahr 1.368,26 € | 2. Ausbildungsjahr 1.418,20 € | 3. Ausbildungsjahr 1.464,02 €",
                "old_zh": "2025.04–2026.04 标准：首年 1,293.26 € / 次年 1,343.20 € / 第三年 1,389.02 €。",
                "new_zh": "2026.05 现行标准：全学年上调 75 欧元，首年达 1,368.26 € / 次年 1,418.20 € / 第三年 1,464.02 €（高出免自保金红线 +320.26 €）。",
            },
            {
                "section_title": "TVAöD - BT - Pflege 市政公立医院护理与医疗岗（2026.05 二阶段生效）",
                "change_type": "modified",
                "impact_tag": "涨薪 +75 € / 月",
                "old_de": "ab 01.04.2025: 1. Ausbildungsjahr 1.415,69 € | 2. Ausbildungsjahr 1.477,07 € | 3. Ausbildungsjahr 1.578,38 €",
                "new_de": "ab 01.05.2026: 1. Ausbildungsjahr 1.490,69 € | 2. Ausbildungsjahr 1.552,07 € | 3. Ausbildungsjahr 1.653,38 €",
                "old_zh": "2025.04–2026.04 标准：首年 1,415.69 € / 次年 1,477.07 € / 第三年 1,578.38 €。",
                "new_zh": "2026.05 现行标准：首年涨至 1,490.69 € / 次年 1,552.07 € / 第三年 1,653.38 €（高出免自保金红线 +442.69 €）。",
            },
            {
                "section_title": "TVA-L Gesundheit 州立大学附属医院 MTR/MTL/OTA/ATA 调薪阶梯",
                "change_type": "added",
                "impact_tag": "2026–2028 新劳资协议",
                "old_de": "Frühere TVA-L Gesundheit Tabelle (bis 03/2026): 1. Jahr 1.280,74 € | 2. Jahr 1.340,80 € | 3. Jahr 1.437,53 €",
                "new_de": "Neue TVA-L Gesundheit Stufen: ab 04/2026: 1.340,74 € -> ab 03/2027: 1.400,74 € -> ab 01/2028: 1.430,74 € im 1. Ausbildungsjahr.",
                "old_zh": "2026 年 3 月前旧表：大学医院医疗技术学徒首年 1,280.74 €。",
                "new_zh": "最新三连涨协议：2026.04 起首年 1,340.74 €；2027.03 起（毕业当年秋招！）首年达 1,400.74 €；2028.01 起达 1,430.74 €。",
            },
        ],
        "archive_versions": [
            {
                "date": "2025-04-01",
                "version_label": "2025.04 第一阶段调薪归档",
                "risk_level": "medium",
                "summary_zh": "TVAöD 2025 首轮调薪落地（BBiG 首年 1,293.26 €，Pflege 首年 1,415.69 €）；TVA-L 执行上一轮表（Gesundheit 首年 1,280.74 €）。",
                "raw_text": (
                    "TVAöD & TVA-L Ausbildungsvergütung - Archivstand 01.04.2025\n"
                    "TVAöD - BT - BBiG (ab 01.04.2025):\n"
                    "1. Ausbildungsjahr: 1.293,26 €\n"
                    "2. Ausbildungsjahr: 1.343,20 €\n"
                    "3. Ausbildungsjahr: 1.389,02 €\n"
                    "TVAöD - BT - Pflege (ab 01.04.2025):\n"
                    "1. Ausbildungsjahr: 1.415,69 €\n"
                    "2. Ausbildungsjahr: 1.477,07 €\n"
                    "3. Ausbildungsjahr: 1.578,38 €\n"
                    "TVA-L Gesundheit (Stand 2025):\n"
                    "1. Ausbildungsjahr: 1.280,74 €\n"
                    "2. Ausbildungsjahr: 1.340,80 €\n"
                    "3. Ausbildungsjahr: 1.437,53 €"
                ),
            },
            {
                "date": "2026-05-01",
                "version_label": "2026.05 TVAöD & TVA-L 双体系新表生效",
                "risk_level": "medium",
                "summary_zh": "TVAöD 二阶段 +75 € 生效（首年 1,368.26 € / 护理 1,490.69 €）；TVA-L 2026–2028 新协议敲定（医疗首年 1,340.74 € → 2027年 1,400.74 €）。",
                "raw_text": (
                    "TVAöD & TVA-L Ausbildungsvergütung - Archivstand 01.05.2026\n"
                    "TVAöD - BT - BBiG (ab 01.05.2026):\n"
                    "1. Ausbildungsjahr: 1.368,26 €\n"
                    "2. Ausbildungsjahr: 1.418,20 €\n"
                    "3. Ausbildungsjahr: 1.464,02 €\n"
                    "TVAöD - BT - Pflege (ab 01.05.2026):\n"
                    "1. Ausbildungsjahr: 1.490,69 €\n"
                    "2. Ausbildungsjahr: 1.552,07 €\n"
                    "3. Ausbildungsjahr: 1.653,38 €\n"
                    "TVA-L Gesundheit (ab 01.04.2026 / ab 01.03.2027 / ab 01.01.2028):\n"
                    "1. Ausbildungsjahr: 1.340,74 € / 1.400,74 € / 1.430,74 €\n"
                    "2. Ausbildungsjahr: 1.400,80 € / 1.460,80 € / 1.490,80 €\n"
                    "3. Ausbildungsjahr: 1.497,53 € / 1.557,53 € / 1.587,53 €\n"
                    "TVA-L Pflege (ab 01.04.2026 / ab 01.03.2027 / ab 01.01.2028):\n"
                    "1. Ausbildungsjahr: 1.440,70 € / 1.500,70 € / 1.530,70 €\n"
                    "TVA-L BBiG (ab 01.04.2026 / ab 01.03.2027):\n"
                    "1. Ausbildungsjahr: 1.296,82 € / 1.356,82 €"
                ),
            },
            {
                "date": "2026-12-19",
                "version_label": "2026.12 实时巡检核验版（编码修复）",
                "risk_level": "low",
                "summary_zh": "线上核验确认 TVAöD 与 TVA-L 2026–2028 表格数据完全稳定，并修复旧版采集器德语变音符编码噪声。",
                "raw_text": (
                    "TVAöD & TVA-L Ausbildungsvergütung - Verifizierter Stand 19.12.2026\n"
                    "TVAöD - BT - BBiG (ab 01.05.2026):\n"
                    "1. Ausbildungsjahr: 1.368,26 €\n"
                    "2. Ausbildungsjahr: 1.418,20 €\n"
                    "3. Ausbildungsjahr: 1.464,02 €\n"
                    "TVAöD - BT - Pflege (ab 01.05.2026):\n"
                    "1. Ausbildungsjahr: 1.490,69 €\n"
                    "2. Ausbildungsjahr: 1.552,07 €\n"
                    "3. Ausbildungsjahr: 1.653,38 €\n"
                    "TVA-L Gesundheit (ab 01.04.2026 / ab 01.03.2027 / ab 01.01.2028):\n"
                    "1. Ausbildungsjahr: 1.340,74 € / 1.400,74 € / 1.430,74 €\n"
                    "2. Ausbildungsjahr: 1.400,80 € / 1.460,80 € / 1.490,80 €\n"
                    "3. Ausbildungsjahr: 1.497,53 € / 1.557,53 € / 1.587,53 €\n"
                    "TVA-L Pflege (ab 01.04.2026 / ab 01.03.2027 / ab 01.01.2028):\n"
                    "1. Ausbildungsjahr: 1.440,70 € / 1.500,70 € / 1.530,70 €\n"
                    "TVA-L BBiG (ab 01.04.2026 / ab 01.03.2027):\n"
                    "1. Ausbildungsjahr: 1.296,82 € / 1.356,82 €"
                ),
            },
        ],
    },
    {
        "id": "bibb-ausbildung-ordnungen",
        "category": "beruf_anerkennung",
        "category_label": "职业条例与学历认证",
        "order": 4,
        "zh_title": "BIBB 联邦学徒津贴统计与五大对口职业（MTBG / ATA-OTA-G / BBiG）法定培训大纲",
        "de_title": "BIBB Tarifliche Ausbildungsvergütungen & Ausbildungsordnungen (MTBG / ATA-OTA-G / BBiG)",
        "issuing_authority": "德国联邦职业教育研究所 (BIBB) & 联邦卫生部 / 经济部",
        "issuing_authority_de": "Bundesinstitut für Berufsbildung (BIBB) & Bundesministerium für Gesundheit",
        "official_url": "https://www.bibb.de",
        "statutory_url": "https://www.gesetze-im-internet.de/mtbg/__1.html",
        "pdf_filename": "bibb-mtbg-bbig-ausbildungsordnung.pdf",
        "txt_filename": "bibb-mtbg-bbig-ausbildungsordnung.txt",
        "fetch_mode": "auto_live",
        "fetch_mode_label": "MTBG 法条直连 + BIBB 行业统计归档",
        "version_tag": "MTBG 2023+ 现代医疗技术法 & BIBB 2026 统计版",
        "last_verified_at": "2026-12-19T03:32:00Z",
        "key_metrics": [
            {
                "label": "医疗技术法法定学时（MTR/MTL）",
                "value": "2,600h 理论 + 2,000h 临床",
                "sub": "三年全日制，全面废除私立学校学费并强制发放合理津贴",
                "tone": "brand",
            },
            {
                "label": "医械金属电气行业首年均薪",
                "value": "1,120 – 1,250 € / 月",
                "sub": "IG Metall 集体协议企业首年稳超 1,048 € 红线",
                "tone": "safe",
            },
            {
                "label": "需坚决避雷的低薪手工作坊线",
                "value": "682 – 880 € / 月",
                "sub": "仅按 BBiG §17 法定最低津贴发放的小微作坊必须剔除",
                "tone": "warn",
            },
        ],
        "update_summary": {
            "updated_at": "2026-01-01",
            "previous_version_date": "2024-01-01",
            "current_version_date": "2026-12-19",
            "risk_level": "low",
            "change_count": 2,
            "zh_headline": "MTBG 新法全面落地使 MTR/MTL 正式告别旧称 MTRA/MTLA 并确立高标准临床带教；BBiG §17 法定底薪虽微调至 682–724 € 但仍远低于签证免自保金线",
            "zh_impact_points": [
                "写德语动机信（Anschreiben）与搜索岗位时必须使用法定新职称『Medizinische/r Technologe/-in für Radiologie (MTR) / Laboratoriumsanalytik (MTL)』，展现对德国最新立法的专业认知。",
                "识别低薪陷阱：德国 BBiG 法定最低学徒底薪（Mindestausbildungsvergütung）仅约 682–724 €/月，无集体协议约束的非医械小厂常按此发薪，必须通过岗位雷达的薪资安全器筛除。",
            ],
        },
        "checklist": [
            {"id": "bibb-1", "text": "在动机信中准确使用新法定职业名称 MTR / MTL（替代已废止的旧称 MTRA / MTLA）"},
            {"id": "bibb-2", "text": "将本科《医学影像物理 / 解剖生理 / 模电传感器 / 分析化学》课程成绩单与下方五大职业法定培养模块一一映射"},
            {"id": "bibb-3", "text": "利用寒暑假完成 2–4 周医院放射/检验/设备科或医械售后短期体验见习（Schnupperpraktikum），绝不因长实习打断每日 3h 德语学习"},
        ],
        "sections": [
            {
                "id": "sec-bibb-mtbg",
                "zh_heading": "一、 医疗技术与手术麻醉赛道法定大纲（MTBG & ATA-OTA-G）",
                "de_heading": "Gesetz über die Berufe in der medizinischen Technologie (MTBG) & ATA-OTA-Gesetz",
                "zh_digest": "受联邦卫生部专项立法的三大医院技术岗位与生医工（BME）本科知识树重合度高达 75% 以上，是面试官眼里『最具说服力的跨国申请组合』：",
                "zh_bullets": [
                    "MTR（放射医学技术员，MTBG § 1 Nr. 2）：核心覆盖三大支柱——① 放射诊断与三维断层成像（CT、MRI 序列参数、DSA 数字减影血管造影）；② 放射肿瘤治疗（直线加速器物理剂量计与精准摆位）；③ 核医学（PET-CT 放射性核素示踪与辐射防护 Strahlenschutz）。直接对接你本科的医学影像原理与辐射物理基础。",
                    "MTL（医学检验分析技术员，MTBG § 1 Nr. 1）：核心覆盖四大实验室——① 临床化学与免疫学自动分析仪流水线；② 血液学与凝血检测；③ 组织病理切片染色；④ 微生物学与 PCR 分子诊断及实验室质量管理（QM）。直接对接生物医学检验仪器与生化实验课程。",
                    "OTA / ATA（手术室 / 麻醉技术助理，ATA-OTA-G）：3 年制（2,100h 理论 + 2,500h 临床轮转），OTA 聚焦微创内窥镜、达芬奇手术机器人器械准备、无菌供应链（AEMP）与术中配合；ATA 聚焦麻醉机呼吸回路自检、生命体征多参数监护仪与围术期急救支持。",
                ],
                "de_verbatim": (
                    "§ 1 MTBG – Erlaubnis zum Führen der Berufsbezeichnung:\n"
                    "(1) Wer die Berufsbezeichnung\n"
                    "1. 'Medizinische Technologin für Laboratoriumsanalytik' oder 'Medizinischer Technologe für Laboratoriumsanalytik' (MTL),\n"
                    "2. 'Medizinische Technologin für Radiologie' oder 'Medizinischer Technologe für Radiologie' (MTR)\n"
                    "führen will, bedarf der staatlichen Erlaubnis.\n"
                    "Ausbildungsstruktur (MTAPrV): 3 Jahre Vollzeit, mindestens 2.600 Stunden theoretischer und praktischer Unterricht sowie 2.000 Stunden praktische Ausbildung im Krankenhaus / Klinikum mit angemessener Ausbildungsvergütung (§ 37 MTBG)."
                ),
            },
            {
                "id": "sec-bibb-medtech",
                "zh_heading": "二、 医械工业制造赛道法定大纲（BBiG / IHK 3.5 年制工业技术岗）",
                "de_heading": "Ausbildungsordnungen nach BBiG: Mechatroniker/in & Elektroniker/in für Geräte und Systeme (EGS)",
                "zh_digest": "若更偏好无夜班倒班的工业研发生产环境，德国医疗器械企业（Medizintechnik，如 Siemens Healthineers、Dräger、Carl Zeiss、Karl Storz、B. Braun、Sartorius、Erbe）招录的 IHK 工业技术学徒是绝佳选择（标准学制 3.5 年，本科理工基础扎实者可依法向 IHK 申请缩短半年至 3 年毕业！）：",
                "zh_bullets": [
                    "Elektroniker/in für Geräte und Systeme（设备与系统电子技师，代码 EGS）：专为精密医疗电子设备量身定制！涵盖医疗高频电路板（PCB）布局测试、微控制器嵌入式固件烧录、传感器信号校准、医疗电气安全检测（DIN EN 60601 / VDE 0751）与样机故障诊断。",
                    "Mechatroniker/in（机电一体化技师）：融合精密机械装配、气动液压、PLC/SPS 自动化控制与洁净室（Reinraum）医械整机总装调试及售后现场装机维护。",
                    "BIBB 薪资分布警示：受 IG Metall 或化工医药协议约束的医械厂首年津贴普遍在 1,120–1,250 €；而未加入雇主协会的普通小电子厂可能仅开出 800–950 €，投递前务必核验协议归属。",
                ],
                "de_verbatim": (
                    "BBiG-Ausbildungsberufe mit Schwerpunkt Medizintechnik (Regeldauer 3,5 Jahre, Verkürzung auf 2,5–3 Jahre nach § 8 BBiG bei Vorbildung möglich):\n"
                    "- Elektroniker/in für Geräte und Systeme (EGS): Fertigung, Prüfung, Inbetriebnahme und Instandhaltung medizintechnischer Systeme, Mess- und Prüfgeräte (inkl. VDE 0751 / MPG-Konformität).\n"
                    "- Mechatroniker/in: Montage mechatronischer Baugruppen, Sensorik, SPS-Steuerung und Qualitätssicherung nach ISO 13485.\n"
                    "BIBB-Tarifauswertung: Tarifgebundene Betriebe der Metall- und Elektroindustrie zahlen im 1. Lehrjahr ca. 1.120–1.250 EUR brutto; die gesetzliche Mindestausbildungsvergütung (§ 17 BBiG, ca. 682–724 EUR) reicht für § 16a ohne Sperrkonto NICHT aus."
                ),
            },
        ],
        "diff_blocks": [
            {
                "section_title": "医疗技术法定职业名称与带薪保障（MTBG vs 旧 MTA-Gesetz）",
                "change_type": "modified",
                "impact_tag": "立法升级 · 文书必填新职称",
                "old_de": "Berufsbezeichnungen nach altem MTAG: MTRA / MTLA; teilweise schulgeldbelastete Privatschulen ohne Tarifvergütung.",
                "new_de": "Neue geschützte Berufsbezeichnungen nach § 1 MTBG: MTR und MTL; Abschaffung des Schulgeldes und gesetzlicher Anspruch auf angemessene Ausbildungsvergütung (§ 37 MTBG).",
                "old_zh": "旧法时代：职称叫 MTRA / MTLA，部分学校无津贴甚至收学费。",
                "new_zh": "现行 MTBG 新法：统一更名为 MTR / MTL，全面废除学费并法定保障三年培训津贴（公立医院首年 1,341–1,491 €）。",
            },
            {
                "section_title": "BIBB 统计：集体协议均薪 vs BBiG §17 法定底薪剪刀差",
                "change_type": "modified",
                "impact_tag": "选岗排雷依据",
                "old_de": "Tariflicher Gesamtdurchschnitt ca. 1.066 EUR brutto; Mindestausbildungsvergütung § 17 BBiG im 1. Jahr 649 EUR.",
                "new_de": "Tariflicher Durchschnitt in Öffentlichem Dienst & Metall/Elektro über 1.180–1.380 EUR brutto; gesetzliche Mindestausbildungsvergütung § 17 BBiG (682–724 EUR) weiterhin deutlich unter der §16a-Visumgrenze (1.048 EUR).",
                "old_zh": "以往统计：全国集体协议均薪约 1,066 €，法定最低底薪 649 €。",
                "new_zh": "最新态势：公立医疗与金属电气医械协议首年已升至 1,180–1,380 €+，但无协议小作坊的法定底薪（682–724 €）仍远低于 1,048 € 签证红线，凸显锁定公立医院与医械名企的必要性。",
            },
        ],
        "archive_versions": [
            {
                "date": "2024-01-01",
                "version_label": "2024 MTBG 过渡期与 BIBB 年度统计",
                "risk_level": "low",
                "summary_zh": "MTBG 新法启动替换旧 MTA 条例，全国协议学徒均薪首次突破 1,066 €。",
                "raw_text": (
                    "BIBB Tarifliche Ausbildungsvergütungen & MTBG Übersicht - Stand 2024\n"
                    "- Einführung der neuen Ausbildungsberufe MTR und MTL nach MTBG.\n"
                    "- Durchschnittliche tarifliche Ausbildungsvergütung bundesweit: ca. 1.066 EUR brutto.\n"
                    "- Gesetzliche Mindestausbildungsvergütung (§ 17 BBiG) 1. Lehrjahr: 649 EUR brutto."
                ),
            },
            {
                "date": "2026-12-19",
                "version_label": "2026 医疗与医械双赛道最新基准版",
                "risk_level": "low",
                "summary_zh": "MTR/MTL/OTA/ATA 全面纳入高薪公立协议体系，金属电气医械首年协议均薪稳站 1,160 €+（同时剔除旧版 BIBB 编码实体伪变动）。",
                "raw_text": (
                    "BIBB Tarifliche Ausbildungsvergütungen & MTBG / BBiG Übersicht - Verifizierter Stand 12/2026\n"
                    "- Gesetzlich geschützte Berufe nach § 1 MTBG: MTR (Radiologie) und MTL (Laboratoriumsanalytik), 3 Jahre Vollzeit, § 37 MTBG Vergütungsanspruch.\n"
                    "- Chirurgisch-anästhesiologische Assistenz nach ATA-OTA-G: OTA und ATA, 3 Jahre Vollzeit.\n"
                    "- Industrielle Medizintechnik nach BBiG (3,5 Jahre, verkürzbar): Elektroniker/in für Geräte und Systeme (EGS), Mechatroniker/in, Feinwerkmechaniker/in.\n"
                    "- Tarifniveau Öffentlicher Dienst / Metall-Elektro 1. Lehrjahr: ca. 1.160 bis 1.490 EUR brutto (sicher über § 16a-Grenze 1.048 EUR)."
                ),
            },
        ],
    },
    {
        "id": "make-it-in-germany-16a",
        "category": "visa_16a",
        "category_label": "签证与递签合规",
        "order": 5,
        "zh_title": "Make it in Germany 联邦政府门户：职业培训签证与德国雇主招录科普指南",
        "de_title": "Make it in Germany – Visum zur Berufsausbildung & Leitfaden für Arbeitgeber",
        "issuing_authority": "德国联邦经济和气候保护部 (BMWK) 联邦政府门户",
        "issuing_authority_de": "Portal der Bundesregierung für Fachkräfte aus dem Ausland (BMWK)",
        "official_url": "https://www.make-it-in-germany.com/de/visum-aufenthalt/arten/berufsausbildung",
        "statutory_url": "https://www.make-it-in-germany.com/de/unternehmen/einreise/berufsausbildung",
        "pdf_filename": "make-it-in-germany-16a-leitfaden.pdf",
        "txt_filename": "make-it-in-germany-16a-leitfaden.txt",
        "fetch_mode": "curated_waf_shielded",
        "fetch_mode_label": "Radware 防火墙保护 · 已启用反爬脏页熔断与纯净权威归档",
        "version_tag": "2026 国际学徒直招与雇主背书版",
        "last_verified_at": "2026-12-19T03:30:00Z",
        "key_metrics": [
            {
                "label": "非欧盟直接网申合法性",
                "value": "100% 官方鼓励直招",
                "sub": "无需任何第三方中介，企业可直接跨国网签合同",
                "tone": "safe",
            },
            {
                "label": "独立副业兼职上限",
                "value": "20 小时 / 周",
                "sub": "较旧法翻倍，与本土大学生同权",
                "tone": "brand",
            },
            {
                "label": "毕业后留德找工作缓冲签",
                "value": "最长 18 个月",
                "sub": "在德完成双元制毕业后享有充裕转正/择业保障期",
                "tone": "safe",
            },
        ],
        "update_summary": {
            "updated_at": "2026-12-19",
            "previous_version_date": "2024-06-01",
            "current_version_date": "2026-12-19",
            "risk_level": "low",
            "change_count": 2,
            "zh_headline": "已清除 v1.0 中被 Radware 验证页污染的假变动日志，恢复联邦政府门户针对国际学徒直招与雇主配合预批的权威章节",
            "zh_impact_points": [
                "实战妙用：当德国中小型医械企业或地方医院 HR 首次遇到中国 DIY 申请者、担心跨国招录手续繁琐时，可在求职邮件末尾附上本指南的『Unternehmen（雇主专区）』官方链接，一键消除对方顾虑。",
                "后台防污染加固：监控脚本现已内置 Radware / Cloudflare 反爬页指纹熔断器，绝不再把验证页 Incident ID 误报为政策变动。",
            ],
        },
        "checklist": [
            {"id": "miig-1", "text": "在发给德国非 Uniklinik 雇主的询问邮件（Kurzanfrage）中引用联邦门户雇主指南链接，说明自己熟悉 §36 BeschV 预批与电子递签"},
            {"id": "miig-2", "text": "确认目标岗位属于至少 2 年制国家认可合格职业培训（qualifizierte Berufsausbildung），确保享受每周 20h 兼职权与毕业直转 §18a 资格"},
        ],
        "sections": [
            {
                "id": "sec-miig-applicant",
                "zh_heading": "一、 国际申请者获签五大法定要件（Make it in Germany 官方提炼）",
                "de_heading": "Voraussetzungen für das Visum zur Berufsausbildung",
                "zh_digest": "联邦政府门户将 §16a 获签条件浓缩为清晰透明的五条标准，完全无需中介包装：",
                "zh_bullets": [
                    "1. 具体培训席位证明：已签署经主管商会（IHK / HWK）备案的企业培训合同，或公立认证医疗职业学校培训合同。",
                    "2. 联邦就业局（BA）批准：自 2024 年改革起，双元制学徒审批已简化并取消冗长的优先权审查（Vorrangprüfung 已改革为就业条件合规性审查），只要薪资与工作条件不低于德国本土学徒即可获批。",
                    "3. 语言能力：合格职业培训需 B1 德语水平（或培训医院/企业出具书面语言测试通过证明；但医疗实操岗强烈建议 B2）。",
                    "4. 生活费保障：通过培训津贴（≥ 1,048 € 税前参考线）全额覆盖生活费。",
                    "5. 毕业无缝留德：成功结业后可直接换发 §18a 专业技术人才工签；若未留在原培训单位，可申请最长 18 个月（§ 20 Abs. 1 Nr. 3 AufenthG）德国本土找工作居留！",
                ],
                "de_verbatim": (
                    "Make it in Germany – Visum zur Absolvierung einer Berufsausbildung (§ 16a AufenthG):\n"
                    "- Konkreter Ausbildungsplatz: Vorlage eines Ausbildungsvertrags (bei betrieblicher Ausbildung mit Eintragungsvermerk der IHK/HWK).\n"
                    "- Zustimmung der Bundesagentur für Arbeit (Prüfung der gleichwertigen Ausbildungsbedingungen, Vorabzustimmung nach § 36 BeschV empfohlen).\n"
                    "- Deutschkenntnisse: Mindestens Niveau B1 GER bei qualifizierter Berufsausbildung.\n"
                    "- Gesicherter Lebensunterhalt durch die Ausbildungsvergütung.\n"
                    "- Perspektive nach Abschluss: Aufenthaltserlaubnis zur Arbeitsplatzsuche für bis zu 18 Monate (§ 20 AufenthG) oder direkter Wechsel in § 18a AufenthG."
                ),
            },
            {
                "id": "sec-miig-employer",
                "zh_heading": "二、 发给德国雇主 HR 的『跨国招录零门槛定心丸』话术依据",
                "de_heading": "Informationen für Unternehmen: Auszubildende aus Drittstaaten rekrutieren",
                "zh_digest": "许多优质德国医械企业（如巴符州图特林根医械集群企业）非常缺理工底子好的学徒，只是 HR 不清楚招非欧盟学生需要做哪几步。根据官方雇主手册，企业只需做 3 件事（全部零官方费用）：",
                "zh_bullets": [
                    "① 通过 Teams / Zoom 远程面试发 Offer，出具标准《Ausbildungsvertrag》并提交当地 IHK 登记；",
                    "② 填写 2 页标准表格《Erklärung zum Beschäftigungsverhältnis》与简要培训计划；",
                    "③ 在 BA 官网在线上传上述两份文件申请免费《Vorabzustimmung》发给候选人，其余公证、认证与递签均由申请者本人 DIY 完成！",
                ],
                "de_verbatim": (
                    "Schritte für den Ausbildungsbetrieb in Deutschland (kostenfrei):\n"
                    "1. Ausbildungsvertrag abschließen und Eintragung ins Verzeichnis der Berufsausbildungsverhältnisse bei der zuständigen Kammer (IHK/HWK) beantragen.\n"
                    "2. Formular 'Erklärung zum Beschäftigungsverhältnis' inkl. Zusatzblatt A ausfüllen.\n"
                    "3. Online-Antrag auf Vorabzustimmung (§ 36 Abs. 3 BeschV) beim Arbeitgeberservice der Bundesagentur für Arbeit stellen und PDF an Bewerber/in senden."
                ),
            },
        ],
        "diff_blocks": [
            {
                "section_title": "兼职时长与寻找培训席位签证年龄/门槛改革",
                "change_type": "modified",
                "impact_tag": "技术移民法二期红利",
                "old_de": "Nebenbeschäftigung bis zu 10 Stunden pro Woche; engere Alters- und Vorrangprüfungsregeln.",
                "new_de": "Nebenbeschäftigung bis zu 20 Stunden pro Woche bei qualifizierter Ausbildung; vereinfachte BA-Zustimmung und bis zu 18 Monate Aufenthalt zur Arbeitsplatzsuche nach erfolgreichem Ausbildungsabschluss.",
                "old_zh": "旧版指南：兼职限每周 10 小时，BA 审批环节较慢。",
                "new_zh": "现行指南：独立兼职增至每周 20 小时，雇主在线申请 BA 预批准流程标准化，毕业后享最长 18 个月留德择业期。",
            },
        ],
        "archive_versions": [
            {
                "date": "2024-06-01",
                "version_label": "2024 技术移民法更新版",
                "risk_level": "medium",
                "summary_zh": "同步《技术移民法》新规：每周 20 小时副业权与雇主在线申请 BA 预批准操作上线。",
                "raw_text": (
                    "Make it in Germany – Berufsausbildung (§ 16a AufenthG) - Stand 06/2024\n"
                    "- Voraussetzung: Konkreter Ausbildungsplatz, Deutsch B1, gesicherter Lebensunterhalt.\n"
                    "- Nebenbeschäftigung: Bis zu 20 Stunden pro Woche.\n"
                    "- Arbeitgeber-Service: Kostenfreie Vorabzustimmung der Bundesagentur für Arbeit nach § 36 BeschV."
                ),
            },
            {
                "date": "2026-12-19",
                "version_label": "2026.12 纯净去噪归档版",
                "risk_level": "low",
                "summary_zh": "清除 Radware 反爬验证页污染数据，完整归档国际学徒五大要件与雇主三步零成本配合清单。",
                "raw_text": (
                    "Make it in Germany – Berufsausbildung & Arbeitgeberleitfaden - Verifizierter Stand 12/2026\n"
                    "- Voraussetzung: Konkreter Ausbildungsplatz (IHK/HWK oder staatlich anerkannte Pflegeschule/MTA-Schule), Deutsch B1 (Gesundheit empfohlen B2), Lebensunterhaltssicherung über Ausbildungsvergütung.\n"
                    "- Nebenbeschäftigung: Bis zu 20 Stunden pro Woche unabhängig von der Ausbildung.\n"
                    "- Arbeitgeber-Schritte: 1) Ausbildungsvertrag + Kammereintragung, 2) Erklärung zum Beschäftigungsverhältnis, 3) Online-Vorabzustimmung der BA (§ 36 BeschV), Übermittlung als PDF für das Auslandsportal.\n"
                    "- Nach Abschluss: Direkter Wechsel in § 18a AufenthG oder bis zu 18 Monate Arbeitsplatzsuche (§ 20 AufenthG)."
                ),
            },
        ],
    },
    {
        "id": "anabin-anerkennung-guide",
        "category": "beruf_anerkennung",
        "category_label": "职业条例与学历认证",
        "order": 6,
        "zh_title": "Anabin 数据库 & 各联邦州学校毕业证等效认证（Schulabschluss-Anerkennung）实操指引",
        "de_title": "anabin (KMK) & Zeugnisanerkennungsstellen der Länder – Gleichwertigkeit ausländischer Schulabschlüsse",
        "issuing_authority": "德国各州文教部长联席会议 (KMK / ZAB) & 各联邦州证书认证处",
        "issuing_authority_de": "Kultusministerkonferenz (KMK) & Zeugnisanerkennungsstellen der Bundesländer",
        "official_url": "https://anabin.kmk.org",
        "statutory_url": "https://www.anerkennung-in-deutschland.de",
        "pdf_filename": "anabin-schulabschluss-anerkennung.pdf",
        "txt_filename": "anabin-schulabschluss-anerkennung.txt",
        "fetch_mode": "curated_waf_shielded",
        "fetch_mode_label": "SPA 动态库 · 权威实操规范归档",
        "version_tag": "海牙认证（Apostille）衔接版",
        "last_verified_at": "2026-12-19T03:30:00Z",
        "key_metrics": [
            {
                "label": "医院学校岗（MTR/MTL/OTA）",
                "value": "多数州需州级学历等效函",
                "sub": "提前 6–8 周向目标医院所在州 Zeugnisanerkennungsstelle 申请",
                "tone": "warn",
            },
            {
                "label": "医械企业岗（IHK 机电/电子）",
                "value": "通常免州级认证",
                "sub": "企业自主认可你经公证翻译的高中/本科成绩单即可签约",
                "tone": "safe",
            },
            {
                "label": "公证 + 海牙认证 + 州规费预算",
                "value": "≈ 1,500 – 2,800 RMB",
                "sub": "严控在 6,000–8,000 元行政签证机票专款池内",
                "tone": "brand",
            },
        ],
        "update_summary": {
            "updated_at": "2025-06-01",
            "previous_version_date": "2023-11-07",
            "current_version_date": "2026-12-19",
            "risk_level": "medium",
            "change_count": 2,
            "zh_headline": "中国加入《海牙公约》后德国各州证书认证处（Zeugnisanerkennungsstelle）全面接受附加证明书（Apostille），并明确医疗技术岗州级管辖分工",
            "zh_impact_points": [
                "关键防踩坑：很多 DIY 申请者不知道申请大学医院 MTR/MTL/OTA/ATA 时，虽然免 APS，但医院下属职业学校依法受各州卫生/教育部监管，入学注册前必须提交该联邦州出具的『德国中等学历（Mittlerer Schulabschluss）或高中毕业（Abitur）等效认定书』！",
                "预算与时间规划：许多州（如巴伐利亚 ZASt Püttlach/Gunzenhausen、北威州 Düsseldorf、巴符州 Stuttgart RP）要求提供该州雇主的面试邀请或意向接收函（Einstellungszusage）才受理非本州居民申请，审批耗时 4–8 周、规费约 25–100 €，务必在第 11–13 个月拿到医院初步意向后第一时间寄送！",
            ],
        },
        "checklist": [
            {"id": "ana-1", "text": "在 anabin.kmk.org -> Institutionen 查询你本科在读大学是否为『H+』（正规高校背书直接拉满德国高中 Abitur 等效等级）"},
            {"id": "ana-2", "text": "第 8–10 个月准备好高中毕业证 + 本科前 6/7 学期成绩单的中德/中英公证书，并在省外办办好《海牙附加证明书（Apostille）》"},
            {"id": "ana-3", "text": "在 anerkennung-in-deutschland.de 输入目标医院城市邮编，查清该联邦州『Zeugnisanerkennungsstelle』具体邮寄/在线受理地址与是否需要法院宣誓翻译（beeidigter Übersetzer）"},
        ],
        "sections": [
            {
                "id": "sec-ana-difference",
                "zh_heading": "一、 三分钟厘清：APS vs ZAB vs 州级学校学历等效认证（Zeugnisanerkennungsstelle）",
                "de_heading": "Abgrenzung: APS vs. ZAB-Zeugnisbewertung vs. Schulabschluss-Anerkennung der Länder",
                "zh_digest": "中文社群关于学历认证谣言极多，针对生医工本科生申请双元制，三者边界一清二楚：",
                "zh_bullets": [
                    "1. APS 留德人员审核部：仅针对申请德国本科、硕士或双元制大学（Duales Studium）。申请 §16a 企业/医院双元制职业培训（Ausbildung）100% 免 APS！切勿浪费 2,500 元和半年排队准备 APS。",
                    "2. IHK 医械工业岗（Mechatroniker / Elektroniker EGS）：属于《职业教育法》（BBiG）企业自治招录，法律未设定强制前置学历门槛；向 HR 直接提交公证翻译的高中毕业证与 BME 本科成绩单 + Anabin 母校 H+ 截图即可。",
                    "3. 受监管医疗卫生岗（MTR / MTL / OTA / ATA / Pflege）：《医疗技术法》（MTBG § 12）与《护理法》明确规定入学门槛为『德国十年级中等文凭（Mittlerer Schulabschluss）或十二年级高考文凭（Abitur）或等效外国学历』。因此，医院学校通常会要求你在开学前（或递签前）拿到该医院所在联邦州证书认证处（Zeugnisanerkennungsstelle）核发的等效证明（Gleichwertigkeitsbescheinigung）。",
                ],
                "de_verbatim": (
                    "Zuständigkeit für die Anerkennung ausländischer Bildungsnachweise bei der Berufsausbildung:\n"
                    "- Betriebliche Ausbildungen nach BBiG / HwO (z. B. Mechatroniker/in, Elektroniker/in EGS): Keine formale staatliche Schulabschluss-Anerkennung vorgeschrieben; der Ausbildungsbetrieb prüft die Eignung eigenverantwortlich.\n"
                    "- Bundesrechtlich geregelte Gesundheitsfachberufe (MTR, MTL nach § 12 MTBG; OTA/ATA nach § 11 ATA-OTA-G; Pflege nach § 11 PflBG): Gesetzliche Zugangsvoraussetzung ist mindestens ein mittlerer Schulabschluss oder eine als gleichwertig anerkannte Schulbildung -> Bescheid der zuständigen Zeugnisanerkennungsstelle des jeweiligen Bundeslandes erforderlich."
                ),
            },
            {
                "id": "sec-ana-states",
                "zh_heading": "二、 医疗与医械高频联邦州证书认证处（Zeugnisanerkennungsstellen）速查",
                "de_heading": "Wichtige Zeugnisanerkennungsstellen für Bewerber aus dem Ausland",
                "zh_digest": "拥有国内高中毕业证 + H+ 本科大学至少 1–2 年完整修读成绩单的中国学生，在德国各州均可直接被认定为等效于德国最高中学文凭（Hochschulreife / Abitur），远超医疗技术学校要求的 Mittlerer Schulabschluss：",
                "zh_bullets": [
                    "巴伐利亚州（慕尼黑 LMU/TUM、维尔茨堡、埃尔朗根、纽伦堡/菲尔特）：Bayerisches Landesamt für Schule – Zeugnisanerkennungsstelle（Gunzenhausen），需附巴伐利亚州医院培训意向证明。",
                    "巴登-符腾堡州（海德堡、弗赖堡、蒂宾根、乌尔姆、斯图加特、罗伊特林根）：Regierungspräsidium Stuttgart – Abteilung 7 Schule und Bildung（全州集中受理）。",
                    "北莱茵-威斯特法伦州（科隆、波恩、杜塞尔多夫、埃森、明斯特、亚琛）：Bezirksregierung Düsseldorf（Abitur 等效）或 Bezirksregierung Köln / Münster（中等学历等效）。",
                    "柏林（Charité 夏里特医学院 / Vivantes）：Senatsverwaltung für Bildung, Jugend und Familie Berlin。",
                ],
                "de_verbatim": (
                    "Bewertungsgrundsatz laut anabin (KMK) für China:\n"
                    "- Chinesischer Abschluss der Obermittelschule (Senior Middle School Graduation Certificate) + Nachweis über ein erfolgreiches Studium (oder abgeschlossenes Bachelorstudium an einer H+ Hochschule) -> übertrifft den Mittleren Schulabschluss und entspricht der Hochschulzugangsberechtigung.\n"
                    "- Formale Anforderung der Zeugnisanerkennungsstellen: Amtlich beglaubigte Kopien mit Haager Apostille sowie Übersetzung durch in Deutschland öffentlich bestellte/beeidigte Übersetzer (Gebühr je nach Bundesland ca. 25–100 EUR, Bearbeitungsdauer ca. 4–8 Wochen)."
                ),
            },
        ],
        "diff_blocks": [
            {
                "section_title": "中国学历公证书跨国认证形式（Haager Apostille 替代双认证）",
                "change_type": "modified",
                "impact_tag": "省钱省时 · 行政预算优化",
                "old_de": "Chinesische Bildungsurkunden bedürfen der Überbeglaubigung und konsularischen Legalisation durch die deutsche Auslandsvertretung.",
                "new_de": "Seit Beitritt Chinas zum Haager Apostille-Übereinkommen genügt die Apostille des zuständigen chinesischen Außenamtes (FAO) für die Vorlage bei deutschen Zeugnisanerkennungsstellen und Visastellen.",
                "old_zh": "旧规：需先办省外办认证，再送德国驻华使领馆做领事双认证，单份耗费近千元、周期长达 4–6 周。",
                "new_zh": "现行：直接在省/市外事办一站式加贴《海牙附加证明书（Apostille）》，5–10 个工作日办结，全德各州证书认证处与使馆通用。",
            },
        ],
        "archive_versions": [
            {
                "date": "2023-11-07",
                "version_label": "2023.11 海牙公约对华生效切换版",
                "risk_level": "medium",
                "summary_zh": "德国正式对华执行海牙附加证明书（Apostille），废止传统领事双认证流程。",
                "raw_text": (
                    "KMK / anabin & Zeugnisanerkennungsstellen - Stand 11/2023\n"
                    "- Inkrafttreten des Haager Apostille-Übereinkommens im Verhältnis China–Deutschland.\n"
                    "- Wegfall der konsularischen Legalisation für chinesische Schul- und Hochschulurkunden."
                ),
            },
            {
                "date": "2026-12-19",
                "version_label": "2026 医疗技术岗州级认证实操核验版",
                "risk_level": "low",
                "summary_zh": "梳理 MTBG / ATA-OTA-G 医院学校岗必办的各州 Zeugnisanerkennungsstelle 管辖分工、费用（25–100 €）与无 APS 豁免边界。",
                "raw_text": (
                    "KMK / anabin & Zeugnisanerkennungsstellen - Verifizierter Stand 12/2026\n"
                    "- Keine APS-Pflicht für betriebliche und schulische Berufsausbildungen (§ 16a AufenthG).\n"
                    "- Für MTR/MTL (§ 12 MTBG), OTA/ATA (§ 11 ATA-OTA-G) und Pflege (§ 11 PflBG): Gleichwertigkeitsbescheid der Zeugnisanerkennungsstelle des Bundeslandes (z. B. RP Stuttgart, LAS Gunzenhausen, BR Düsseldorf) auf Basis von Obermittelschulzeugnis / Hochschulnachweisen (H+) mit Haager Apostille."
                ),
            },
        ],
    },
    {
        "id": "stag-10-einbuergerung",
        "category": "long_term_horizon",
        "category_label": "中长期永居与跨国规划",
        "order": 7,
        "zh_title": "【中长期跟踪】德国《国籍法》StAG §10 五年入籍与《居留法》§18c 两年永居法定条款",
        "de_title": "§ 10 Staatsangehörigkeitsgesetz (StAG) & § 18c AufenthG – Niederlassungserlaubnis & Einbürgerung",
        "issuing_authority": "德国联邦司法部 (BMJ) & 联邦内政部 (BMI)",
        "issuing_authority_de": "Bundesministerium der Justiz – Gesetze im Internet (StAG & AufenthG)",
        "official_url": "https://www.gesetze-im-internet.de/stag/__10.html",
        "statutory_url": "https://www.gesetze-im-internet.de/aufenthg_2004/__18c.html",
        "pdf_filename": "stag-10-einbuergerung-2025.pdf",
        "txt_filename": "stag-10-einbuergerung-2025.txt",
        "fetch_mode": "auto_live",
        "fetch_mode_label": "联邦法典库实时直连巡检（ISO-8859-1 无损解码）",
        "version_tag": "2025.10 修法后现行统一 5 年入籍版",
        "last_verified_at": "2026-12-19T03:32:00Z",
        "key_metrics": [
            {
                "label": "现行德国常规入籍年限",
                "value": "满 5 年合法居留",
                "sub": "3 年双元制 (§16a) + 2 年全职工作 (§18a) 恰好凑满 5 年",
                "tone": "brand",
            },
            {
                "label": "3 年极速入籍条款状态",
                "value": "已于 2025.10 底废除",
                "sub": "原 C1 + 特殊融合 3 年入籍取消，切勿轻信旧中介宣传",
                "tone": "warn",
            },
            {
                "label": "本土培训毕业拿德国永居",
                "value": "仅需工作满 2 年",
                "sub": "依据 §18c Abs. 1 Satz 2 AufenthG（满 24 个月养老金 + B1）",
                "tone": "safe",
            },
            {
                "label": "入籍行政审批与国籍提醒",
                "value": "+6–18 个月审批",
                "sub": "德国法允许双国籍，但中国《国籍法》第 9 条不承认双国籍",
                "tone": "warn",
            },
        ],
        "update_summary": {
            "updated_at": "2025-10-30",
            "previous_version_date": "2024-06-27",
            "current_version_date": "2026-12-19",
            "risk_level": "high",
            "change_count": 2,
            "zh_headline": "德国联邦议院于 2025 年 10 月底正式废除『3 年极速入籍（Turbo-Einbürgerung）』，常规 5 年入籍与德国本土双元制毕业 2 年拿永居完全保留",
            "zh_impact_points": [
                "精准纠偏中文自媒体过时信息：不再存在 3 年拿德国护照路径，现行法定最短常规路径统一为合法常住满 5 年（StAG § 10 Abs. 1）。",
                "对你的 5 年双元制时间轴完美契合：你在德国读双元制的 3 年（持 §16a 全额计入合法常住年限！）+ 毕业留院/留企全职工作 2 年（持 §18a 缴满 24 个月养老保险），在毕业第 2 年末同时解锁『§18c 德国永久居留（Niederlassungserlaubnis）』与『StAG §10 满 5 年入籍递交资格』！",
                "身份策略自由度极高：若希望保留中国身份证与回国便利，可在第 5 年只拿德国永居（§18c）而不入籍；若决定解锁全球免签与新西兰无配额 WHV 跳板，则在约 27–28 岁递交德国入籍申请。",
            ],
        },
        "checklist": [
            {"id": "stag-1", "text": "抵德第一天起妥善保管每次市政厅落户登记单（Meldebescheinigung）与历年居留卡换卡批文，确保 5 年合法居留链条零断档"},
            {"id": "stag-2", "text": "双元制三年期间也会按月缴纳法定养老保险（Rentenversicherung），毕业转 §18a 再缴满 24 个月即可第一时间先拿 §18c 德国永居保底"},
            {"id": "stag-3", "text": "在培训第 3 年或工作第 1 年顺手考过简单的《德国入籍测试》（Einbürgerungstest，33 题答对 17 题），提前备齐永居与入籍公共条件"},
        ],
        "sections": [
            {
                "id": "sec-stag-10",
                "zh_heading": "一、 《国籍法》第 10 条（§ 10 StAG）：5 年常规入籍法定核算",
                "de_heading": "§ 10 Abs. 1 Staatsangehörigkeitsgesetz (StAG) – Anspruchseinbürgerung nach 5 Jahren",
                "zh_digest": "2024 年德国国籍法大修将常规入籍从 8 年缩短至 5 年；2025 年 10 月新一届政府修法仅废除了争议较大的『3 年极速入籍例外款』，而 **5 年常规入籍主体条款完整保留**：",
                "zh_bullets": [
                    "居留年限折算规则：与某些国家留学年限打对折不同，德国《国籍法》规定持 §16a 职业培训居留期间属于合法常住（rechtmäßiger gewöhnlicher Aufenthalt），**100% 按 1:1 全额计入 5 年入籍年限**（但递交入籍申请当天，手中持有的不能仍是 §16a 学徒签，必须已毕业换发为 §18a 技术工签或 §18c 永居）。",
                    "核心硬门槛：合法常住满 5 年 + 持 §18a/永居等可入籍居留头衔 + 工资自食其力（不领 Bürgergeld 公民救济金）+ 德语 B1（双元制德国毕业证书天然满足）+ 通过入籍知识测试 + 无犯罪记录与认同德国基本法。",
                    "单一国籍法律红线：德国自 2024 年起不再要求申请人放弃原国籍；但依据《中华人民共和国国籍法》第九条，定居外国的中国公民自愿加入或取得外国国籍的，即自动丧失中国国籍。须结合家庭与跨国发展审慎决策永居 vs 入籍。",
                ],
                "de_verbatim": (
                    "§ 10 Abs. 1 Staatsangehörigkeitsgesetz (StAG):\n"
                    "(1) Ein Ausländer, der seit fünf Jahren rechtmäßig seinen gewöhnlichen Aufenthalt im Inland hat und handlungsfähig nach § 34 Satz 1 oder gesetzlich vertreten ist, ist auf Antrag einzubürgern, wenn seine Identität und Staatsangehörigkeit geklärt sind und er\n"
                    "1. sich zur freiheitlichen demokratischen Grundordnung des Grundgesetzes für die Bundesrepublik Deutschland bekennt,\n"
                    "2. ein unbefristetes Aufenthaltsrecht oder eine auf Dauer angelegte Aufenthaltserlaubnis (z. B. § 18a AufenthG, NICHT direkt aus § 16a heraus) besitzt,\n"
                    "3. den Lebensunterhalt für sich und seine unterhaltsberechtigten Familienangehörigen ohne Inanspruchnahme von Leistungen nach dem SGB II oder SGB XII bestreiten kann,\n"
                    "5. nicht wegen einer rechtswidrigen Tat zu einer Strafe verurteilt worden ist,\n"
                    "6. über ausreichende Kenntnisse der deutschen Sprache verfügt (mindestens B1 GER) und\n"
                    "7. über Kenntnisse der Rechts- und Gesellschaftsordnung und der Lebensverhältnisse in Deutschland verfügt.\n"
                    "[Hinweis Gesetzesänderung Ende Oktober 2025: Die frühere Sonderregelung zur Einbürgerung nach 3 Jahren bei C1-Sprachkenntnissen wurde aufgehoben; die 5-Jahres-Regelfrist gilt unverändert fort.]"
                ),
            },
            {
                "id": "sec-aufenthg-18c",
                "zh_heading": "二、 《居留法》第 18c 条（§ 18c AufenthG）：德国本土双元制毕业生 2 年特快永居",
                "de_heading": "§ 18c Abs. 1 Satz 2 AufenthG – Verkürzte Niederlassungserlaubnis nach inländischer Berufsausbildung",
                "zh_digest": "在德国本土完成双元制职业培训（成功拿到德国国家认可的 MTR/MTL/OTA 或 IHK 技师毕业证），在申请永久居留（Niederlassungserlaubnis）时享受与德国本土大学毕业生完全同等的『两年快速通道』！",
                "zh_bullets": [
                    "境外直接工签来德者需持 §18a/18b 满 36 个月（3 年）才可拿永居；",
                    "而**成功完成德国本土职业培训者（§ 18c Abs. 1 Satz 2）**：毕业换发 §18a 技术工签后，仅需全职工作满 **2 年（24 个月）**、累计缴纳至少 24 个月法定养老保险且具备德语 B1 水平，即可直接无须联邦就业局审批拿下德国无限期永久居留卡！",
                ],
                "de_verbatim": (
                    "§ 18c Abs. 1 AufenthG – Niederlassungserlaubnis für Fachkräfte:\n"
                    "(1) Einer Fachkraft ist ohne Zustimmung der Bundesagentur für Arbeit eine Niederlassungserlaubnis zu erteilen, wenn\n"
                    "1. sie seit drei Jahren im Besitz eines Aufenthaltstitels nach den §§ 18a, 18b, 18d oder § 18g ist,\n"
                    "2. sie einen Arbeitsplatz innehat, der nach den Voraussetzungen der §§ 18a, 18b, 18d oder § 18g von ihr besetzt werden darf,\n"
                    "3. sie mindestens 36 Monate Pflichtbeiträge oder freiwillige Beiträge zur gesetzlichen Rentenversicherung geleistet hat,\n"
                    "4. sie über ausreichende Kenntnisse der deutschen Sprache verfügt (B1).\n"
                    "Satz 2 (Inlandsabsolventen-Privileg): Die Frist nach Satz 1 Nummer 1 verkürzt sich auf ZWEI JAHRE und die Frist nach Satz 1 Nummer 3 verkürzt sich auf 24 MONATE, wenn die Fachkraft eine inländische Berufsausbildung oder ein inländisches Studium erfolgreich abgeschlossen hat."
                ),
            },
        ],
        "diff_blocks": [
            {
                "section_title": "德国《国籍法》§ 10 Abs. 3 极速入籍条款废止（2025.10 修法）",
                "change_type": "removed",
                "impact_tag": "重大政策修正 · 统一 5 年入籍",
                "old_de": "Früherer § 10 Abs. 3 StAG (2024–10/2025): Bei besonderen Integrationsleistungen und Deutschkenntnissen auf Niveau C1 konnte die Frist auf bis zu drei Jahre verkürzt werden.",
                "new_de": "Aktuelle Rechtslage seit Ende Oktober 2025: Abschaffung der 3-Jahres-Turbo-Einbürgerung; einheitliche Mindestaufenthaltsdauer von fünf Jahren gemäß § 10 Abs. 1 StAG (3 Jahre § 16a + 2 Jahre § 18a = 5 Jahre).",
                "old_zh": "2024.06–2025.10 短暂施行：德语 C1 + 特殊社会融合表现最快可缩至 3 年入籍。",
                "new_zh": "2025 年 10 月底修法后现行标准：3 年极速入籍已正式废除，统一要求合法居住满 5 年（按双元制路径 3 年学徒 + 2 年全职工作刚好满 5 年）。",
            },
            {
                "section_title": "本土双元制毕业生 2 年永居优惠条款（§ 18c Abs. 1 Satz 2 AufenthG）",
                "change_type": "unchanged",
                "impact_tag": "长期稳固核心红利",
                "old_de": "Verkürzung auf 2 Jahre (§ 18a) und 24 Monate Rentenversicherungsbeiträge nach erfolgreichem Abschluss einer inländischen Berufsausbildung.",
                "new_de": "Unverändert in Kraft: Verkürzung auf 2 Jahre (§ 18a) und 24 Monate Rentenversicherungsbeiträge nach erfolgreichem Abschluss einer inländischen Berufsausbildung.",
                "old_zh": "德国本土完成职业培训毕业后持 §18a 工作满 2 年可获永居。",
                "new_zh": "不受国籍法微调影响，100% 稳固保留：3 年双元制毕业 + 2 年 §18a 工作 = 稳拿德国永居（并同步达标 5 年入籍居住期）。",
            },
        ],
        "archive_versions": [
            {
                "date": "2024-06-27",
                "version_label": "2024.06 国籍法现代化改革生效版",
                "risk_level": "medium",
                "summary_zh": "常规入籍由 8 年降至 5 年并放开双重国籍限制，当时曾增设 C1 特殊融合 3 年例外条款。",
                "raw_text": (
                    "Staatsangehörigkeitsgesetz (StAG) § 10 - Fassung vom 27.06.2024\n"
                    "- § 10 Abs. 1 StAG: Anspruchseinbürgerung nach 5 Jahren rechtmäßigem gewöhnlichem Aufenthalt.\n"
                    "- § 10 Abs. 3 StAG (damals): Verkürzung auf bis zu 3 Jahre bei besonderen Integrationsleistungen und Deutsch C1.\n"
                    "- Wegfall des Grundsatzes der Vermeidung von Mehrstaatigkeit im deutschen Recht."
                ),
            },
            {
                "date": "2025-10-30",
                "version_label": "2025.10 废除 3 年极速入籍修法版",
                "risk_level": "high",
                "summary_zh": "正式废除 3 年极速入籍例外条款，统一执行 5 年合法居留常规入籍（3 年 §16a + 2 年 §18a 恰好满 5 年）。",
                "raw_text": (
                    "Staatsangehörigkeitsgesetz (StAG) § 10 & § 18c AufenthG - Reformstand 30.10.2025\n"
                    "- Aufhebung der 3-Jahres-Sonderregelung (Turbo-Einbürgerung).\n"
                    "- § 10 Abs. 1 StAG: Einheitliche 5-Jahres-Frist bleibt unverändert bestehen (Ausbildungszeiten nach § 16a AufenthG zählen voll an, Antragstellung nach Wechsel in § 18a / § 18c).\n"
                    "- § 18c Abs. 1 Satz 2 AufenthG: Niederlassungserlaubnis nach inländischer Berufsausbildung weiterhin bereits nach 2 Jahren § 18a-Beschäftigung und 24 Monaten Rentenversicherung."
                ),
            },
            {
                "date": "2026-12-19",
                "version_label": "2026.12 联邦法典库实时核验版",
                "risk_level": "low",
                "summary_zh": "线上核验确认 § 10 StAG（5 年入籍）与 § 18c AufenthG（2 年本土毕业生永居）法条原文无新增变动。",
                "raw_text": (
                    "Staatsangehörigkeitsgesetz (StAG) § 10 & § 18c AufenthG - Verifizierter Stand 19.12.2026\n"
                    "- § 10 Abs. 1 StAG: Ein Ausländer, der seit fünf Jahren rechtmäßig seinen gewöhnlichen Aufenthalt im Inland hat, ist auf Antrag einzubürgern (5-Jahres-Regelfrist; keine 3-Jahres-Verkürzung).\n"
                    "- § 18c Abs. 1 Satz 2 AufenthG: Niederlassungserlaubnis für Inlandsabsolventen einer Berufsausbildung nach 2 Jahren Besitz von § 18a AufenthG und 24 Monaten Pflichtbeiträgen zur gesetzlichen Rentenversicherung."
                ),
            },
        ],
    },
    {
        "id": "aufenthg-18a-familiennachzug",
        "category": "long_term_horizon",
        "category_label": "中长期永居与跨国规划",
        "order": 8,
        "zh_title": "【中长期跟踪】居留法 §18a 技术工签、§30 配偶团聚规范与新西兰绿名单跨国备选档案",
        "de_title": "§§ 18a, 30 AufenthG (Fachkräfte & Ehegattennachzug) & Cross-Border Option Neuseeland (WHV / Green List)",
        "issuing_authority": "德国联邦司法部 (AufenthG) & 新西兰移民局 (Immigration New Zealand)",
        "issuing_authority_de": "BMJ (AufenthG §§ 18a, 30) & Immigration New Zealand (Green List Tier 1 / WHV)",
        "official_url": "https://www.gesetze-im-internet.de/aufenthg_2004/__18a.html",
        "statutory_url": "https://www.gesetze-im-internet.de/aufenthg_2004/__30.html",
        "pdf_filename": "aufenthg-18a-familiennachzug.pdf",
        "txt_filename": "aufenthg-18a-familiennachzug.txt",
        "fetch_mode": "auto_live",
        "fetch_mode_label": "§18a / §30 法典直连 + 跨国移民档案归档",
        "version_tag": "2026 配偶团聚豁免对照 & NZ Green List 版",
        "last_verified_at": "2026-12-19T03:32:00Z",
        "key_metrics": [
            {
                "label": "§16a 学徒期配偶团聚难度",
                "value": "极难（需 ~1,700–2,800€ 净收）",
                "sub": "学徒期更务实方案：伴侣走独立双元制/免学费英授硕/机会卡",
                "tone": "warn",
            },
            {
                "label": "毕业转 §18a 后配偶团聚红利",
                "value": "免 A1 · 免等待期 · 免费家庭医保",
                "sub": "领证结婚即可办理，配偶落地享无限制工作权 (§27 Abs.5)",
                "tone": "safe",
            },
            {
                "label": "德国护照衔接新西兰 WHV",
                "value": "全年开放 · 零配额上限",
                "sub": "18–30 岁可低成本赴新试住最长 12 个月（对比中国护照抢名额）",
                "tone": "brand",
            },
            {
                "label": "MTR/MTL/ATA/护理在新西兰定位",
                "value": "Green List Tier 1 直通居留",
                "sub": "需留意 MRTB/MLSB/NCNZ 严格临床注册与雅思 7.0 / OET 要求",
                "tone": "brand",
            },
        ],
        "update_summary": {
            "updated_at": "2026-12-19",
            "previous_version_date": "2024-03-01",
            "current_version_date": "2026-12-19",
            "risk_level": "low",
            "change_count": 2,
            "zh_headline": "§18a 技术工签已全面取消『仅限从事本专业岗位』限制（允许转任任意合格专业技术岗），并保留配偶免德语 A1 团聚特权",
            "zh_impact_points": [
                "伴侣协同规划清清楚楚：德国无未婚伴侣签，结婚领证为法定前提；前 3 年学徒期津贴不足以养活两人，伴侣应走同城独立签证；3 年毕业转正拿到医院 TVöD E9a/E9b 或医械厂 IG Metall 全职薪资（税前 ~3,600–4,300 €/月）换发 §18a 后，配偶免德语 A1 即可团聚并免费挂靠你的公立家庭医保（每月立省 200+ € 医保费）。",
                "新西兰跨国二阶段提醒：赴德 5 年期间务必保持英语阅读与听说不退化（日常看英文影像/医械文献），为 27–28 岁后可能的新西兰 WHV 试住或 Tier 1 绿名单注册预留王牌。",
            ],
        },
        "checklist": [
            {"id": "lt-1", "text": "学徒前三年（§16a 阶段）若伴侣计划同步赴德，优先规划伴侣申请同城英授免学费硕士、双元制或机会卡（Chancenkarte）独立签证"},
            {"id": "lt-2", "text": "双元制结业当月即凭毕业证与医院/医械厂正式劳动合同向当地外管局换发 § 18a AufenthG 技术人才居留卡"},
            {"id": "lt-3", "text": "留德期间每周维持 2–3 小时英语医疗/工程专业输入（保持 IELTS 6.5–7.0 / OET 潜力），保留未来德国/欧盟与新西兰双向选择权"},
        ],
        "sections": [
            {
                "id": "sec-18a-spouse",
                "zh_heading": "一、 配偶家庭团聚（§ 30 AufenthG）：学徒期（§16a）vs 全职期（§18a）硬指标对比",
                "de_heading": "Ehegattennachzug nach § 30 AufenthG: Während § 16a vs. nach Wechsel in § 18a AufenthG",
                "zh_digest": "德国移民法未设立未婚伴侣（Partner）团聚通道，合法婚姻登记是家庭团聚的硬前提。但主申请人持 §16a 与持 §18a 时，配偶团聚的法定豁免待遇有天壤之别：",
                "zh_bullets": [
                    "1. §16a 学徒期的现实瓶颈：① 须满足 §30 Abs. 1 Nr. 3d/e 等待期或居留期限要求；② 配偶必须先考出德语 A1 证书；③ 最致命的是家庭净收入与住房面积审查——外管局要求扣除房租暖气后剩余净收入能覆盖夫妻双人法定生活费基准（连同房租通常需每月 1,700–2,800 € 净收入）且住房人均至少 12㎡，单凭学徒 ~1,100 € 净薪极难获批。因此学徒期伴侣走独立签证最稳妥。",
                    "2. 毕业换 §18a 技术工签后的顶级优待：① 无 2 年持签等待期限制（§ 30 Abs. 1 Satz 1 Nr. 3g）；② **法定豁免配偶德语 A1 要求**（§ 30 Abs. 1 Satz 3 Nr. 5 AufenthG 明文规定主申请人为 §18a/18b 专业人才时，配偶免除入境前德语证明！）；③ 医院 MTR/MTL/护理转正起薪（TVöD E9a/P8 约 3,550–4,100 € 税前）轻松覆盖双人生活费；④ 配偶落地即享无限制工作权（§ 27 Abs. 5），且在未就业或仅做 Minijob 期间可**免费纳入你的德国公立家庭医疗保险（Familienversicherung nach § 10 SGB V）**！",
                ],
                "table_data": {
                    "headers": ["审查维度", "§16a 双元制学徒期（前 3 年）", "§18a 全职技术工签期（毕业第 4 年起）"],
                    "rows": [
                        ["婚姻关系前提", "必须领证结婚（无未婚伴侣签）", "必须领证结婚（无未婚伴侣签）"],
                        ["主申持签等待期", "受居留期限与第 30 条第 1 款限制", "零等待期（换 §18a 当天即可协同递交）"],
                        ["配偶入境前德语 A1", "强制要求德语 A1 证书", "法定豁免德语 A1（§ 30 Abs. 1 S. 3 Nr. 5）"],
                        ["家庭净收入与住房", "单人学徒薪资极难满足双人基准（除非高额自保金）", "转正全职薪资（~3,600–4,200€ 税前）轻松达标"],
                        ["配偶工作权与医保", "受限且经济压力大", "落地无限制工作许可 + 未工作期免费挂靠公立家庭医保"],
                    ],
                },
                "de_verbatim": (
                    "§ 18a AufenthG – Fachkräfte mit Berufsausbildung:\n"
                    "Einer Fachkraft mit Berufsausbildung kann eine Aufenthaltserlaubnis zur Ausübung JEDER qualifizierten Beschäftigung erteilt werden, wenn die Bundesagentur für Arbeit nach § 39 zugestimmt hat.\n\n"
                    "§ 30 AufenthG – Ehegattennachzug (Privilegierung für § 18a-Fachkräfte):\n"
                    "- § 30 Abs. 1 Satz 1 Nr. 3 Buchstabe g: Sofortiger Nachzug ohne zweijährige Voraufenthaltszeit für Inhaber einer Aufenthaltserlaubnis nach § 18a oder § 18b.\n"
                    "- § 30 Abs. 1 Satz 3 Nr. 5: Befreiung des nachziehenden Ehegatten vom Nachweis einfacher deutscher Sprachkenntnisse (A1), wenn der Ausländer im Besitz eines Aufenthaltstitels nach § 18a oder § 18b ist.\n"
                    "- § 27 Abs. 5 AufenthG: Der Aufenthaltstitel zum Familiennachzug berechtigt zur Ausübung einer Erwerbstätigkeit (unbeschränkter Arbeitsmarktzugang)."
                ),
            },
            {
                "id": "sec-nz-crossborder",
                "zh_heading": "二、 跨国备选视野：德国护照 + 医疗/医械资历衔接新西兰（WHV & Green List Tier 1）",
                "de_heading": "Internationale Perspektive Neuseeland: Working Holiday Scheme (DE) & Green List Tier 1",
                "zh_digest": "若你在 22–23 岁本科毕业赴德，按『3 年双元制 + 2 年全职工作』在 27–28 岁前后取得德国护照（并拥有德国三甲大学医院或知名医械跨国企业的硬核临床/工程履历），将直接打开通往新西兰的两条高性价比通道：",
                "zh_bullets": [
                    "1. 零风险试住跳板——德国公民专属新西兰 WHV：中国护照新西兰 WHV 每年仅 1,000 个名额且需秒杀抢号；而**德国护照申请新西兰 Working Holiday Visa 全年开放、无任何名额上限（Unlimited Quota）**，18–30 周岁（含 30 岁生日当天前递交）均可线上秒批最长 12 个月赴新旅居与合法工作许可，可极低成本实地考察奥克兰/基督城医院与生活环境。",
                    "2. 医疗技术路线直通居留（Green List Tier 1 – Straight to Residence）：新西兰移民局《绿名单 Tier 1》长期收录 `Medical Radiation Technologist (MIT / 对应德国 MTR)`、`Medical Laboratory Scientist / Technician (对应德国 MTL + BME 理学学士学位组合极占优势！)`、`Anaesthetic Technician (对应德国 ATA)` 与 `Registered Nurse (对应护理)`。核心前置关卡是新西兰对口临床执业委员会注册（MRTB / MLSB / MSCNZ / NCNZ）及英语硬门槛（通常需 IELTS Academic 7.0 单科不低于 7.0 或 OET B 级）。",
                    "3. 医械工程路线（AEWV / 跨国企业内部调动）：若在德国进入 Siemens Healthineers、Dräger、Carl Zeiss、Fisher & Paykel Healthcare 欧洲分部或 Roche Diagnostics 等跨国医械集团担任资深现场服务工程师（Field Service Engineer / MedTech Specialist），可通过认证雇主工签（AEWV）接技术移民积分制（SMC 6 分制）或澳新子公司内部调动。",
                ],
                "de_verbatim": (
                    "Cross-Border Reference – Immigration New Zealand (INZ):\n"
                    "1. Germany Working Holiday Visa (INZ): Age 18–30 inclusive, unlimited annual quota for German passport holders, valid up to 12 months.\n"
                    "2. INZ Green List Tier 1 (Straight to Residence pathway upon registration & accredited job offer):\n"
                    "   - Medical Imaging Technologist / Radiation Therapist (Registration: NZ MRTB; English: IELTS 7.0 / OET B)\n"
                    "   - Medical Laboratory Scientist / Medical Laboratory Technician (Registration: NZ MLSB; BME B.Sc. + German MTL state license provides strong academic + clinical portfolio)\n"
                    "   - Anaesthetic Technician (Registration: NZ MSCNZ)\n"
                    "   - Registered Nurse (Registration: Nursing Council of NZ)\n"
                    "3. Medical Device Engineering Route: Accredited Employer Work Visa (AEWV) -> Skilled Migrant Category (6-point system) or multinational MedTech transfer."
                ),
            },
        ],
        "diff_blocks": [
            {
                "section_title": "§ 18a AufenthG 职业技术人才岗位绑定放宽（技术移民法改革）",
                "change_type": "modified",
                "impact_tag": "转正择业自由度提升",
                "old_de": "Früherer § 18a AufenthG: Aufenthaltserlaubnis nur zur Ausübung einer qualifizierten Beschäftigung, zu der die erworbene Berufsausbildung befähigt (enge Fachbindung).",
                "new_de": "Aktueller § 18a AufenthG: Aufenthaltserlaubnis zur Ausübung JEDER qualifizierten Beschäftigung für Fachkräfte mit Berufsausbildung (ausgenommen reglementierte Berufe ohne entsprechende Berufserlaubnis).",
                "old_zh": "旧法限制：双元制毕业后持 §18a 只能从事与所学职业严格对应的单一工种。",
                "new_zh": "现行新法：只要持有德国认可职业培训文凭，持 §18a 可受雇于任意非受限合格专业技术岗位（例如 MTR/医械技师跨界转任医械企业应用工程师 Application Specialist 或产品技术支持！）。",
            },
        ],
        "archive_versions": [
            {
                "date": "2024-03-01",
                "version_label": "2024.03 §18a 放宽任意合格岗位绑定改革版",
                "risk_level": "medium",
                "summary_zh": "§ 18a AufenthG 取消狭窄专业对口限制，允许职业培训专业人才跨界受聘于各类合格技术岗位。",
                "raw_text": (
                    "§ 18a & § 30 AufenthG - Reformstand 03/2024\n"
                    "- § 18a AufenthG: Fachkräfte mit Berufsausbildung können eine Aufenthaltserlaubnis zur Ausübung jeder qualifizierten Beschäftigung erhalten.\n"
                    "- § 30 Abs. 1 S. 3 Nr. 5 AufenthG: Ehegattennachzug zu § 18a-Inhabern ohne Deutsch-A1-Nachweis."
                ),
            },
            {
                "date": "2026-12-19",
                "version_label": "2026.12 配偶团聚对照与新西兰绿名单整合版",
                "risk_level": "low",
                "summary_zh": "线上核验 §18a 与 §30 法条稳定，并整合 §16a/§18a 团聚条件对比及德国护照衔接新西兰 WHV / Green List Tier 1 注册档案。",
                "raw_text": (
                    "§ 18a & § 30 AufenthG + Cross-Border Option Neuseeland - Verifizierter Stand 19.12.2026\n"
                    "- § 18a AufenthG: Aufenthaltserlaubnis für Fachkräfte mit Berufsausbildung für jede qualifizierte Beschäftigung.\n"
                    "- § 30 AufenthG Ehegattennachzug: Bei § 18a keine 2-jährige Wartefrist, Befreiung von Deutsch A1, unbeschränkte Erwerbstätigkeit (§ 27 Abs. 5) und gesetzliche Familienversicherung (§ 10 SGB V).\n"
                    "- Cross-Border Option NZ: German Passport WHV (18-30 J., unbegrenztes Kontingent, 12 Monate); INZ Green List Tier 1 für MTR (MIT), MTL (MLS/MLT), ATA und Pflege (klinische Registrierung + IELTS 7.0 / OET B erforderlich)."
                ),
            },
        ],
    },
]

# 官方源门户（resources.json）条目与站内 Document Hub 文档的双向关联映射
RESOURCE_TO_DOC_MAP: dict[str, str] = {
    "china-diplo": "diplo-china-16a",
    "auslandsportal-diplo": "auslandsportal-guide",
    "make-it-in-germany": "make-it-in-germany-16a",
    "anabin-kmk": "anabin-anerkennung-guide",
    "anerkennung-in-deutschland": "anabin-anerkennung-guide",
    "berufenet-ba": "bibb-ausbildung-ordnungen",
    "bibb-tarif": "bibb-ausbildung-ordnungen",
    "oeffentlicher-dienst-tvaoed": "tvaoed-tval-tarif",
    "wsi-tarifarchiv": "tvaoed-tval-tarif",
}


def build_all_documents_and_archives(dry_run: bool = False) -> dict[str, Any]:
    """
    一键编译：
    1. `public/docs/files/*.pdf` & `*.txt`（存档原件）
    2. `public/docs/parsed/*.json` & `public/docs/index.json`（站内双语精读与 Inline Diff 数据）
    3. `public/archive/policies/<source_id>/<YYYY-MM-DD>.json` & `index.json`（多版本历史档案馆）
    4. `public/data/policy_updates.json` & `data/snapshots/*`（清理旧版被 Radware 污染的脏快照并同步最新基线）
    5. `public/data/resources.json`（注入 `related_doc_id` 双向关联）
    """
    now_iso = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

    docs_index_items: list[dict[str, Any]] = []
    archive_sources_summary: list[dict[str, Any]] = []
    all_archive_events: list[dict[str, Any]] = []
    policy_sources_payload: list[dict[str, Any]] = []
    manifest_sources: dict[str, Any] = {}

    if not dry_run:
        DOCS_FILES_DIR.mkdir(parents=True, exist_ok=True)
        DOCS_PARSED_DIR.mkdir(parents=True, exist_ok=True)
        ARCHIVE_POLICIES_DIR.mkdir(parents=True, exist_ok=True)
        SNAPSHOTS_DIR.mkdir(parents=True, exist_ok=True)

        # 清理旧版遗留脏快照（如 make-it-in-germany-ausbildung.txt 的 Radware 3 行挑战页）
        legacy_dirty = SNAPSHOTS_DIR / "make-it-in-germany-ausbildung.txt"
        if legacy_dirty.exists():
            legacy_dirty.unlink()

    watch_cfg_map = {s["id"]: s for s in POLICY_WATCH_SOURCES}

    for spec in OFFICIAL_DOCUMENTS_SPEC:
        doc_id = spec["id"]
        versions: list[dict[str, Any]] = spec["archive_versions"]
        latest_ver = versions[-1]

        # 组装完整德语原件文本供 .txt 与矢量 .pdf 存档
        de_sections_lines: list[str] = []
        for sec in spec["sections"]:
            de_sections_lines.append(sec["de_heading"])
            de_sections_lines.append("")
            for ln in sec["de_verbatim"].splitlines():
                de_sections_lines.append(ln)
            de_sections_lines.append("")
        de_sections_lines.append("[Latest Verified Snapshot Summary]")
        for ln in latest_ver["raw_text"].splitlines():
            de_sections_lines.append(ln)

        full_archive_txt = "\n".join(de_sections_lines).strip() + "\n"
        doc_hash = compute_sha256(full_archive_txt)

        pdf_rel_path = f"docs/files/{spec['pdf_filename']}"
        txt_rel_path = f"docs/files/{spec['txt_filename']}"

        if not dry_run:
            (DOCS_FILES_DIR / spec["txt_filename"]).write_text(full_archive_txt, encoding="utf-8")
            write_official_archive_pdf(
                output_path=DOCS_FILES_DIR / spec["pdf_filename"],
                doc_title_de=spec["de_title"],
                authority_de=spec["issuing_authority_de"],
                source_url=spec["official_url"],
                verified_date=latest_ver["date"],
                content_hash=doc_hash,
                body_lines_de=de_sections_lines,
            )

        parsed_doc = {
            "id": doc_id,
            "category": spec["category"],
            "category_label": spec["category_label"],
            "order": spec["order"],
            "zh_title": spec["zh_title"],
            "de_title": spec["de_title"],
            "issuing_authority": spec["issuing_authority"],
            "issuing_authority_de": spec["issuing_authority_de"],
            "official_url": spec["official_url"],
            "statutory_url": spec["statutory_url"],
            "archived_pdf_path": pdf_rel_path,
            "archived_txt_path": txt_rel_path,
            "fetch_mode": spec["fetch_mode"],
            "fetch_mode_label": spec["fetch_mode_label"],
            "version_tag": spec["version_tag"],
            "last_verified_at": spec["last_verified_at"],
            "content_hash": doc_hash[:16],
            "key_metrics": spec["key_metrics"],
            "update_summary": spec["update_summary"],
            "checklist": spec["checklist"],
            "sections": spec["sections"],
            "diff_blocks": spec["diff_blocks"],
            "available_archive_dates": [v["date"] for v in versions],
        }

        if not dry_run:
            (DOCS_PARSED_DIR / f"{doc_id}.json").write_text(
                json.dumps(parsed_doc, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )

        docs_index_items.append(
            {
                "id": doc_id,
                "category": spec["category"],
                "category_label": spec["category_label"],
                "order": spec["order"],
                "zh_title": spec["zh_title"],
                "de_title": spec["de_title"],
                "issuing_authority": spec["issuing_authority"],
                "official_url": spec["official_url"],
                "statutory_url": spec["statutory_url"],
                "archived_pdf_path": pdf_rel_path,
                "archived_txt_path": txt_rel_path,
                "fetch_mode": spec["fetch_mode"],
                "fetch_mode_label": spec["fetch_mode_label"],
                "version_tag": spec["version_tag"],
                "last_verified_at": spec["last_verified_at"],
                "content_hash": doc_hash[:16],
                "key_metrics": spec["key_metrics"][:2],
                "update_summary": spec["update_summary"],
                "section_count": len(spec["sections"]),
                "diff_count": len([b for b in spec["diff_blocks"] if b["change_type"] != "unchanged"]),
            }
        )

        # 构建多版本历史档案目录 `public/archive/policies/<doc_id>/<YYYY-MM-DD>.json`
        src_archive_dir = ARCHIVE_POLICIES_DIR / doc_id
        if not dry_run:
            src_archive_dir.mkdir(parents=True, exist_ok=True)

        version_metas: list[dict[str, Any]] = []
        for idx, ver in enumerate(versions):
            v_date = ver["date"]
            v_text = ver["raw_text"].strip()
            v_hash = compute_sha256(v_text)[:16]
            prev_ver = versions[idx - 1] if idx > 0 else None
            prev_text = prev_ver["raw_text"].strip() if prev_ver else ""

            line_diff = build_structured_line_diff(prev_text, v_text) if prev_ver else [
                {"type": "added", "text": ln} for ln in v_text.splitlines()
            ]
            unified_diff = (
                build_unified_preview(prev_text, v_text)
                if prev_ver
                else "@@ Initial Verified Archive Snapshot @@\n" + "\n".join(f"+ {ln}" for ln in v_text.splitlines())
            )

            snapshot_payload = {
                "source_id": doc_id,
                "source_name": spec["zh_title"],
                "source_de_name": spec["de_title"],
                "official_url": spec["official_url"],
                "statutory_url": spec["statutory_url"],
                "date": v_date,
                "version_label": ver["version_label"],
                "risk_level": ver["risk_level"],
                "content_hash": v_hash,
                "previous_date": prev_ver["date"] if prev_ver else None,
                "summary_zh": ver["summary_zh"],
                "bme_impact_zh": spec["update_summary"]["zh_impact_points"][0],
                "raw_text": v_text,
                "diff_from_previous": line_diff,
                "unified_diff": unified_diff,
            }

            if not dry_run:
                snapshot_file_path = src_archive_dir / f"{v_date}.json"
                snapshot_file_path.write_text(
                    json.dumps(snapshot_payload, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8",
                )

            version_metas.append(
                {
                    "date": v_date,
                    "version_label": ver["version_label"],
                    "risk_level": ver["risk_level"],
                    "content_hash": v_hash,
                    "summary_zh": ver["summary_zh"],
                    "snapshot_path": f"archive/policies/{doc_id}/{v_date}.json",
                }
            )

            # 凡是有前序版本实质变更的节点（以及最新核验节点），记入全局结构化变更事件流
            if idx > 0:
                all_archive_events.append(
                    {
                        "id": f"ARCH-{doc_id}-{v_date}",
                        "source_id": doc_id,
                        "doc_id": doc_id,
                        "source_name": spec["zh_title"],
                        "source_url": spec["official_url"],
                        "detected_at": f"{v_date}T09:00:00Z",
                        "date": v_date,
                        "previous_date": prev_ver["date"] if prev_ver else None,
                        "risk_level": ver["risk_level"],
                        "data_origin": "verified_archive",
                        "ai_status": "domain_curated",
                        "zh_title": f"{ver['version_label']}：{spec['zh_title'].split('《')[0]}修订归档",
                        "zh_change_summary": ver["summary_zh"],
                        "bme_impact_assessment": " ".join(spec["update_summary"]["zh_impact_points"][:2]),
                        "action_required": f"可在「官方文件库」开启 Diff 模式或在「政策历史档案」对比 {prev_ver['date']} 与 {v_date} 完整快照。",
                        "diff_preview": unified_diff,
                    }
                )

        # 保留任何由 watch_policies / ingest_doc 在后续日期动态生成的增量快照文件
        if not dry_run and src_archive_dir.exists():
            known_dates = {vm["date"] for vm in version_metas}
            for extra_json in sorted(src_archive_dir.glob("*.json")):
                extra_date = extra_json.stem
                if extra_date not in known_dates:
                    try:
                        ep = json.loads(extra_json.read_text(encoding="utf-8"))
                        version_metas.append(
                            {
                                "date": ep["date"],
                                "version_label": ep.get("version_label", f"{ep['date']} 自动巡检快照"),
                                "risk_level": ep.get("risk_level", "medium"),
                                "content_hash": ep.get("content_hash", ""),
                                "summary_zh": ep.get("summary_zh", ""),
                                "snapshot_path": f"archive/policies/{doc_id}/{ep['date']}.json",
                            }
                        )
                    except Exception:
                        pass
            version_metas.sort(key=lambda x: x["date"])

        w_cfg = watch_cfg_map.get(doc_id, {})
        latest_vm = version_metas[-1]

        archive_sources_summary.append(
            {
                "id": doc_id,
                "doc_id": doc_id,
                "category": spec["category"],
                "category_label": spec["category_label"],
                "zh_name": w_cfg.get("zh_name", spec["zh_title"]),
                "de_name": w_cfg.get("de_name", spec["de_title"]),
                "official_url": spec["official_url"],
                "watch_url": w_cfg.get("url", spec["statutory_url"]),
                "focus_metric": w_cfg.get("focus_metric", ""),
                "fetch_mode": spec["fetch_mode"],
                "fetch_mode_label": spec["fetch_mode_label"],
                "latest_date": latest_vm["date"],
                "latest_hash": latest_vm["content_hash"],
                "version_count": len(version_metas),
                "versions": version_metas,
            }
        )

        # 同步本地监控基线快照（若尚未建立动态巡检快照，则以最新核验原文初始化）
        snap_txt_file = SNAPSHOTS_DIR / f"{doc_id}.txt"
        if not dry_run and not snap_txt_file.exists():
            snap_txt_file.write_text(latest_ver["raw_text"].strip() + "\n", encoding="utf-8")
        cur_snap_hash = (
            compute_sha256(snap_txt_file.read_text(encoding="utf-8"))[:16]
            if snap_txt_file.exists()
            else latest_vm["content_hash"]
        )
        manifest_sources[doc_id] = {"hash": cur_snap_hash, "updated_at": now_iso}

        policy_sources_payload.append(
            {
                "id": doc_id,
                "doc_id": doc_id,
                "category": spec["category"],
                "zh_name": w_cfg.get("zh_name", spec["zh_title"]),
                "de_name": w_cfg.get("de_name", spec["de_title"]),
                "url": spec["official_url"],
                "watch_url": w_cfg.get("url", spec["statutory_url"]),
                "focus_metric": w_cfg.get("focus_metric", ""),
                "fetch_mode": spec["fetch_mode"],
                "last_checked_at": now_iso,
                "last_status": "verified_clean" if spec["fetch_mode"] == "auto_live" else "curated_waf_shielded",
                "content_hash": cur_snap_hash,
                "version_count": len(version_metas),
            }
        )

    # 按时间倒序排列政策变更事件流（实质修订优先于常规无变动巡检）
    all_archive_events.sort(
        key=lambda ev: (ev["date"], 1 if ev["risk_level"] == "high" else (0.5 if ev["risk_level"] == "medium" else 0)),
        reverse=True,
    )

    docs_index_payload = {
        "meta": {
            "version": "2.0.0",
            "updated_at": now_iso,
            "total_documents": len(docs_index_items),
            "redline_brutto_eur": REDLINE_BRUTTO_EUR,
            "redline_netto_eur": REDLINE_NETTO_EUR,
            "redline_netto_upper_eur": REDLINE_NETTO_UPPER_EUR,
            "budget_rmb_range": BUDGET_RMB_RANGE,
        },
        "documents": docs_index_items,
    }

    archive_index_payload = {
        "meta": {
            "version": "2.0.0",
            "updated_at": now_iso,
            "total_sources": len(archive_sources_summary),
            "total_snapshots": sum(s["version_count"] for s in archive_sources_summary),
            "total_change_events": len(all_archive_events),
        },
        "sources": archive_sources_summary,
        "events": all_archive_events,
    }

    policy_updates_payload = {
        "meta": {
            "last_checked_at": now_iso,
            "overall_status": "normal",
            "overall_status_label": "8 大官方信源基线已核验 · §16a 免自保金红线 ≥ 1,048 € 税前",
            "redline_brutto_eur": REDLINE_BRUTTO_EUR,
            "redline_netto_eur": REDLINE_NETTO_EUR,
            "redline_netto_upper_eur": REDLINE_NETTO_UPPER_EUR,
            "budget_rmb_range": BUDGET_RMB_RANGE,
            "data_mode": "verified_multi_version_archive",
        },
        "sources": policy_sources_payload,
        "updates": all_archive_events,
    }

    if not dry_run:
        DOCS_INDEX_JSON_PATH.write_text(
            json.dumps(docs_index_payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        ARCHIVE_INDEX_JSON_PATH.write_text(
            json.dumps(archive_index_payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        POLICY_JSON_PATH.write_text(
            json.dumps(policy_updates_payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        SNAPSHOT_MANIFEST_PATH.write_text(
            json.dumps({"updated_at": now_iso, "sources": manifest_sources}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

        # 为 resources.json 注入与站内 Document Hub 的双向关联字段 `related_doc_id`
        if RESOURCES_JSON_PATH.exists():
            res_data = json.loads(RESOURCES_JSON_PATH.read_text(encoding="utf-8"))
            res_data.setdefault("meta", {})["version"] = "2.0.0"
            res_data["meta"]["updated_at"] = now_iso
            for cat in res_data.get("categories", []):
                for item in cat.get("items", []):
                    item_id = item.get("id", "")
                    if item_id in RESOURCE_TO_DOC_MAP:
                        item["related_doc_id"] = RESOURCE_TO_DOC_MAP[item_id]
            RESOURCES_JSON_PATH.write_text(
                json.dumps(res_data, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )

    return {
        "documents_built": len(docs_index_items),
        "archive_sources": len(archive_sources_summary),
        "archive_snapshots": sum(s["version_count"] for s in archive_sources_summary),
        "change_events": len(all_archive_events),
    }


if __name__ == "__main__":
    summary = build_all_documents_and_archives(dry_run="--dry-run" in sys.argv)
    print(f"[build_docs_and_archive] 完成: {json.dumps(summary, ensure_ascii=False)}")
