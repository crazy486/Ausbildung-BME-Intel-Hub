from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from config import (  # noqa: E402
    BA_JOB_DETAIL_URL_TEMPLATE,
    BA_JOBSUCHE_API_ENDPOINTS,
    BA_JOBSUCHE_API_KEY,
    BA_JOBSUCHE_API_URL,
    BME_SEARCH_QUERIES,
    JOBS_JSON_PATH,
    PUBLIC_OR_MAJOR_EMPLOYER_KEYWORDS,
    REDLINE_BRUTTO_EUR,
    REDLINE_NETTO_EUR,
    get_gemini_model,
)
from gemini_client import GeminiService  # noqa: E402

ALLOWED_CATEGORIES = {"MTR", "MTL", "OTA-ATA", "医械工业", "护理", "其他"}


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def load_existing_jobs() -> tuple[dict[str, Any], list[dict[str, Any]]]:
    if JOBS_JSON_PATH.exists():
        try:
            payload = json.loads(JOBS_JSON_PATH.read_text(encoding="utf-8"))
            if isinstance(payload, dict) and isinstance(payload.get("jobs"), list):
                return payload.get("meta", {}), payload["jobs"]
        except json.JSONDecodeError:
            pass
    return {}, []


def infer_rule_based_fields(raw_job: dict[str, Any], default_category: str) -> dict[str, Any]:
    """
    当未配置 GEMINI_API_KEY、传入 --skip-ai 或触发 API 限流时的精准德语规则清洗引擎。
    输出与 Gemini 完全一致的结构化 Schema。
    """
    title_de = str(raw_job.get("title_de", ""))
    employer = str(raw_job.get("employer", ""))
    combined = f"{title_de} {employer}".lower()

    # 1. 岗位分类识别
    if any(k in combined for k in ("radiologie", "mtr", "mt-r", "mtra")):
        category = "MTR"
        title_zh = "放射医学技术员（MTR）双元制培训"
    elif any(k in combined for k in ("laboratorium", "mtl", "mt-l", "mtla")):
        category = "MTL"
        title_zh = "医学检验分析技术员（MTL）双元制培训"
    elif any(k in combined for k in ("operationstechnisch", "anästhesietechnisch", "ota", "ata")):
        category = "OTA-ATA"
        title_zh = "手术室 / 麻醉技术助理（OTA/ATA）双元制培训"
    elif any(k in combined for k in ("pflegefach", "krankenpflege", "pflege")):
        category = "护理"
        title_zh = "临床护理专员（Pflegefachmann/-frau）双元制培训"
    elif any(
        k in combined
        for k in ("mechatroniker", "elektroniker", "feinwerkmechaniker", "industriemechaniker", "medizintechnik", "orthopädie")
    ):
        category = "医械工业"
        title_zh = "医疗器械机电 / 电子系统双元制培训"
    else:
        category = default_category if default_category in ALLOWED_CATEGORIES else "其他"
        title_zh = f"{category}方向德国双元制岗位"

    # 2. 是否为大学医院 / 公立医院 / 知名医械龙头
    is_public_or_major = any(kw in combined for kw in PUBLIC_OR_MAJOR_EMPLOYER_KEYWORDS)

    # 3. BME 匹配度评分 (1-10)
    base_score_map = {
        "MTR": 9,
        "MTL": 9,
        "医械工业": 9,
        "OTA-ATA": 8,
        "护理": 7,
        "其他": 5,
    }
    score = base_score_map.get(category, 6)
    if is_public_or_major and score < 10:
        score += 1
    if "medizintechnik" in combined and score < 10:
        score = min(10, score + 1)

    # 4. §16a 免自保金薪资安全预估
    if category in {"MTR", "MTL", "OTA-ATA", "护理"} and is_public_or_major:
        stipend_status = "safe"
        estimated_brutto = 1230 if category != "护理" else 1340
        stipend_note = (
            f"公立/大型医疗机构大概率执行 TVAöD / TVA-L / AVR 集体协议（预估首年 ~{estimated_brutto} € 税前），"
            f"大概率跨过 §16a 免自保金红线（≥ {REDLINE_BRUTTO_EUR} € 税前）。"
        )
    elif category == "医械工业" and is_public_or_major:
        stipend_status = "safe"
        estimated_brutto = 1150
        stipend_note = (
            f"知名医械制造企业通常执行 IG Metall 等行业集体协议（预估首年 ~{estimated_brutto} € 税前），"
            f"大概率满足 §16a 免自保金标准（≥ {REDLINE_BRUTTO_EUR} €）。"
        )
    else:
        stipend_status = "verify"
        estimated_brutto = None
        stipend_note = (
            f"⚠️ 需面试核实是否受集体薪资协议（Tarifvertrag）约束；务必确认合同首年税前 ≥ {REDLINE_BRUTTO_EUR} € "
            f"（或净额 ≥ {REDLINE_NETTO_EUR} €），否则将触发自保金差额冻结风险。"
        )

    city = raw_job.get("city") or "德国"
    zh_summary = f"位于{city}的{title_zh}（{employer[:22]}），契合BME理工与医学交叉背景。"[0:50]

    return {
        "title_zh": title_zh,
        "category": category,
        "is_public_or_major": is_public_or_major,
        "bme_match_score": score,
        "estimated_brutto_eur": estimated_brutto,
        "stipend_status": stipend_status,
        "stipend_safety_note": stipend_note,
        "zh_summary": zh_summary,
    }


def enrich_batch_with_gemini(
    raw_jobs: list[dict[str, Any]],
    gemini: GeminiService,
    batch_size: int = 12,
) -> list[dict[str, Any]]:
    """
    批量调用 Gemini API 清洗新增岗位；若未配置 Key 或任一批次触发速率限制，自动无缝回退至规则引擎。
    """
    enriched: list[dict[str, Any]] = []
    if not raw_jobs:
        return enriched

    system_instruction = (
        "你是德国双元制（Ausbildung）与生物医学工程（BME）职业规划专家。"
        "请对输入的德国联邦就业局 Ausbildung 岗位进行精准评估，仅输出合法的 JSON 数组。"
    )

    for start_idx in range(0, len(raw_jobs), batch_size):
        batch = raw_jobs[start_idx : start_idx + batch_size]
        ai_map: dict[str, dict[str, Any]] = {}
        batch_ai_status = f"rule_fallback:{gemini.unavailable_reason}"

        if gemini.is_available:
            compact_items = [
                {
                    "refnr": item["refnr"],
                    "title_de": item["title_de"],
                    "beruf": item.get("beruf", ""),
                    "employer": item["employer"],
                    "city": item["city"],
                    "state": item["state"],
                    "keyword_hit": item["keyword_hit"],
                }
                for item in batch
            ]
            prompt = f"""
目标申请者：中国生物医学工程（BME）本科在读生，18个月后毕业，纯 DIY 申请德国双元制（Ausbildung）。
核心免自保金红线：首年税前月薪 >= {REDLINE_BRUTTO_EUR} 欧元（或净收入 >= {REDLINE_NETTO_EUR} 欧元）。

请为以下 {len(compact_items)} 个岗位输出结构化 JSON 数组，每个元素必须包含：
- "refnr": 原样返回职位编号
- "title_zh": 简明中文岗位译名（20字内）
- "category": 严格取自 ["MTR", "MTL", "OTA-ATA", "医械工业", "护理", "其他"] 之一
- "is_public_or_major": boolean（是否为大学医院 Uniklinik、大型公立/教会医疗集团或知名医械制造商）
- "bme_match_score": 1 到 10 的整数（结合 BME 医学影像、医用电子、检验仪器、解剖生理课程匹配度）
- "stipend_status": 严格取自 ["safe", "verify", "risk"]（TVAöD/TVA-L/IG Metall 大厂大概率过 1048€ 为 safe；未知中小型企业需核实为 verify；明显低薪手工作坊为 risk）
- "estimated_brutto_eur": 预估首年税前欧元整数（无法确定填 null）
- "stipend_safety_note": 60字内中文评估：预估薪资体系及是否大概率跨过 {REDLINE_BRUTTO_EUR}€ 免自保金线
- "zh_summary": 50字以内中文核心亮点摘要

待评估岗位列表：
{json.dumps(compact_items, ensure_ascii=False)}
""".strip()

            parsed, batch_ai_status = gemini.generate_json(prompt=prompt, system_instruction=system_instruction)
            if isinstance(parsed, list):
                for row in parsed:
                    if isinstance(row, dict) and row.get("refnr"):
                        ai_map[str(row["refnr"])] = row

        for raw_item in batch:
            refnr = raw_item["refnr"]
            fallback = infer_rule_based_fields(raw_item, raw_item.get("default_category", "其他"))
            ai_row = ai_map.get(refnr)

            if ai_row:
                cat = str(ai_row.get("category", fallback["category"]))
                if cat not in ALLOWED_CATEGORIES:
                    cat = fallback["category"]
                try:
                    score = max(1, min(10, int(ai_row.get("bme_match_score", fallback["bme_match_score"]))))
                except (TypeError, ValueError):
                    score = fallback["bme_match_score"]

                stipend_status = str(ai_row.get("stipend_status", fallback["stipend_status"])).lower()
                if stipend_status not in {"safe", "verify", "risk"}:
                    stipend_status = fallback["stipend_status"]

                est_eur = ai_row.get("estimated_brutto_eur", fallback["estimated_brutto_eur"])
                if not isinstance(est_eur, (int, float)):
                    est_eur = fallback["estimated_brutto_eur"]
                else:
                    est_eur = int(est_eur)

                merged = {
                    **raw_item,
                    "ai_status": "gemini_enriched",
                    "title_zh": str(ai_row.get("title_zh") or fallback["title_zh"]).strip()[:32],
                    "category": cat,
                    "is_public_or_major": bool(ai_row.get("is_public_or_major", fallback["is_public_or_major"])),
                    "bme_match_score": score,
                    "estimated_brutto_eur": est_eur,
                    "stipend_status": stipend_status,
                    "stipend_safety_note": str(
                        ai_row.get("stipend_safety_note") or fallback["stipend_safety_note"]
                    ).strip(),
                    "zh_summary": str(ai_row.get("zh_summary") or fallback["zh_summary"]).strip()[:55],
                }
            else:
                merged = {
                    **raw_item,
                    "ai_status": batch_ai_status,
                    **fallback,
                }

            merged.pop("default_category", None)
            merged.pop("beruf", None)
            enriched.append(merged)

    return enriched


# 德国 16 个联邦州大写枚举到标准德语拼写映射（适配 BA API v6 region 字段）
GERMAN_STATE_NORMALIZER: dict[str, str] = {
    "BADEN_WUERTTEMBERG": "Baden-Württemberg",
    "BADEN-WÜRTTEMBERG": "Baden-Württemberg",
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
}


def _normalize_german_state(raw_region: str) -> str:
    cleaned = raw_region.strip()
    if not cleaned:
        return "Deutschland"
    return GERMAN_STATE_NORMALIZER.get(cleaned.upper(), cleaned)


def _extract_offer_fields(offer: dict[str, Any], query_str: str) -> dict[str, str] | None:
    """同时兼容德国联邦就业局 Jobsuche API v6 (`ergebnisliste`) 与 v4 (`stellenangebote`) 字段结构。"""
    refnr = str(
        offer.get("referenznummer") or offer.get("refnr") or offer.get("hashId") or ""
    ).strip()
    if not refnr:
        return None

    # 地点解析：优先读 v6 `stellenlokationen[0].adresse`，兼容 v4 `arbeitsort`
    city = ""
    state = ""
    lokationen = offer.get("stellenlokationen")
    if isinstance(lokationen, list) and lokationen and isinstance(lokationen[0], dict):
        adresse = lokationen[0].get("adresse") or {}
        if isinstance(adresse, dict):
            city = str(adresse.get("ort") or "").strip()
            state = _normalize_german_state(str(adresse.get("region") or ""))
    if not city:
        arbeitsort = offer.get("arbeitsort") or {}
        if isinstance(arbeitsort, dict):
            city = str(arbeitsort.get("ort") or "").strip()
            state = _normalize_german_state(str(arbeitsort.get("region") or ""))

    city = city or "Deutschland"
    state = state or "Deutschland"

    title_de = str(
        offer.get("stellenangebotsTitel")
        or offer.get("titel")
        or offer.get("hauptberuf")
        or offer.get("beruf")
        or query_str
    ).strip()
    beruf = str(offer.get("hauptberuf") or offer.get("beruf") or "").strip()
    employer = str(
        offer.get("firma") or offer.get("arbeitgeber") or "Deutscher Ausbildungsbetrieb"
    ).strip()

    eintrittszeitraum = offer.get("eintrittszeitraum")
    if isinstance(eintrittszeitraum, dict) and eintrittszeitraum.get("von"):
        start_date = str(eintrittszeitraum["von"]).strip()
    else:
        start_date = str(offer.get("eintrittsdatum") or "待定 / 秋季开班").strip()

    veroeff = offer.get("veroeffentlichungszeitraum")
    veroeff_von = veroeff.get("von") if isinstance(veroeff, dict) else None
    published_at = str(
        veroeff_von
        or offer.get("datumErsteVeroeffentlichung")
        or offer.get("aktuelleVeroeffentlichungsdatum")
        or str(offer.get("aenderungsdatum") or offer.get("modifikationsTimestamp") or "")[:10]
        or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    ).strip()[:10]

    ext_url = str(offer.get("externeUrl") or "").strip()
    job_url = ext_url if ext_url.startswith("http") else BA_JOB_DETAIL_URL_TEMPLATE.format(refnr=refnr)

    return {
        "refnr": refnr,
        "title_de": title_de,
        "beruf": beruf,
        "employer": employer,
        "city": city,
        "state": state,
        "start_date": start_date,
        "published_at": published_at,
        "job_url": job_url,
    }


def _http_get_json(endpoint: str, headers: dict[str, str], params: dict[str, str]) -> dict[str, Any]:
    """优先使用 requests，若本地未激活虚拟环境则自动回退至标准库 urllib.request。"""
    try:
        import requests  # type: ignore

        resp = requests.get(endpoint, headers=headers, params=params, timeout=20)
        resp.raise_for_status()
        return resp.json()
    except ImportError:
        import urllib.parse
        import urllib.request

        full_url = f"{endpoint}?{urllib.parse.urlencode(params)}"
        req = urllib.request.Request(full_url, headers=headers)
        with urllib.request.urlopen(req, timeout=20) as resp:
            return json.loads(resp.read().decode("utf-8"))


def fetch_ba_jobs_from_api(max_per_keyword: int = 12) -> tuple[list[dict[str, Any]], int]:
    """
    调用德国联邦就业局（BA）官方公开 Jobsuche API 获取最新 Ausbildung (`angebotsart=4`) 岗位。
    自动在 v6 与 v4 端点间无缝协商，返回 `(deduplicated_raw_jobs, failed_queries_count)`。
    """
    headers = {
        "X-API-Key": BA_JOBSUCHE_API_KEY,
        "Accept": "application/json",
        "User-Agent": "Ausbildung-BME-Hub/1.0 (+https://github.com)",
    }

    seen_refnrs: set[str] = set()
    collected: list[dict[str, Any]] = []
    failed_queries = 0
    active_endpoint = BA_JOBSUCHE_API_ENDPOINTS[0]

    for q_item in BME_SEARCH_QUERIES:
        query_str = q_item["query"]
        default_cat = q_item["default_category"]
        params = {
            "angebotsart": "4",  # 4 = Ausbildung / Duales Ausbildungsangebot
            "was": query_str,
            "page": "1",
            "size": str(max_per_keyword),
        }
        print(f"[fetch_jobs] 正在检索 BA Jobsuche API: was='{query_str}' (angebotsart=4) ...")

        data: dict[str, Any] | None = None
        last_exc: Exception | None = None
        endpoints_to_try = (
            [active_endpoint] + [ep for ep in BA_JOBSUCHE_API_ENDPOINTS if ep != active_endpoint]
        )
        for endpoint in endpoints_to_try:
            try:
                data = _http_get_json(endpoint, headers=headers, params=params)
                active_endpoint = endpoint
                break
            except Exception as exc:
                last_exc = exc
                continue

        if data is None:
            failed_queries += 1
            print(f"[fetch_jobs] 警告：关键词 '{query_str}' 请求失败 ({last_exc})，继续下一词组。")
            continue

        raw_offers = data.get("ergebnisliste")
        if not isinstance(raw_offers, list):
            raw_offers = data.get("stellenangebote") or []
        if not isinstance(raw_offers, list):
            continue

        for offer in raw_offers:
            if not isinstance(offer, dict):
                continue
            extracted = _extract_offer_fields(offer, query_str)
            if not extracted or extracted["refnr"] in seen_refnrs:
                continue
            refnr = extracted["refnr"]
            seen_refnrs.add(refnr)

            collected.append(
                {
                    "id": f"BA-{refnr}",
                    "refnr": refnr,
                    "data_origin": "live",
                    "title_de": extracted["title_de"],
                    "beruf": extracted["beruf"],
                    "employer": extracted["employer"],
                    "employer_zh": "德国联邦就业局（BA）实抓认证雇主",
                    "city": extracted["city"],
                    "state": extracted["state"],
                    "start_date": extracted["start_date"],
                    "published_at": extracted["published_at"],
                    "url": extracted["job_url"],
                    "keyword_hit": query_str,
                    "german_req_hint": "建议德语 B2（网申窗口期持 B1 + B2 在读证明可尝试直投）",
                    "raw_snippet_de": (
                        f"{extracted['title_de']} ({extracted['beruf']}) bei {extracted['employer']} "
                        f"in {extracted['city']}, {extracted['state']}. Ausbildungsbeginn: {extracted['start_date']}."
                    ),
                    "default_category": default_cat,
                }
            )

    print(f"[fetch_jobs] API 检索完成（端点: {active_endpoint}）：共去重捕获 {len(collected)} 个有效 Ausbildung 岗位。")
    return collected, failed_queries


def run_job_fetcher(
    dry_run: bool = False,
    skip_ai: bool = False,
    max_per_keyword: int = 12,
) -> dict[str, Any]:
    """
    执行 BME 岗位抓取、增量 AI/规则清洗并写回 `public/data/jobs.json`。
    保留已有缓存避免重复消耗 Gemini 额度，同时清晰隔离 `live` 实抓岗位与 `sample` 基准示例岗位。
    """
    gemini = GeminiService(skip_ai=skip_ai)
    existing_meta, existing_jobs = load_existing_jobs()

    sample_jobs = [j for j in existing_jobs if j.get("data_origin") == "sample"]
    cached_live_map: dict[str, dict[str, Any]] = {
        str(j.get("refnr") or j.get("id")): j
        for j in existing_jobs
        if j.get("data_origin") == "live"
    }

    if dry_run:
        print(
            f"[fetch_jobs] --dry-run 模式：本地现有岗位共 {len(existing_jobs)} 条 "
            f"(live={len(cached_live_map)}, sample={len(sample_jobs)})，验证规则评分器..."
        )
        # 在 dry-run 下演练一次规则降级清洗以自我校验代码路径
        demo_probe = infer_rule_based_fields(
            {
                "title_de": "Ausbildung Medizinische/r Technologe/-in für Radiologie",
                "employer": "Universitätsklinikum Musterstadt",
                "city": "Heidelberg",
            },
            default_category="MTR",
        )
        assert demo_probe["category"] == "MTR" and demo_probe["bme_match_score"] >= 9
        return {
            "fetched_total": len(cached_live_map),
            "newly_enriched": 0,
            "live_count": len(cached_live_map),
            "sample_count": len(sample_jobs),
            "gemini_status": gemini.status_summary(),
        }

    fetched_raw, failed_queries = fetch_ba_jobs_from_api(max_per_keyword=max_per_keyword)

    if not fetched_raw and failed_queries == len(BME_SEARCH_QUERIES):
        print("[fetch_jobs] 外部网络不可达或 API 暂时无响应，完整保留现有岗位数据库不覆盖。")
        return {
            "fetched_total": 0,
            "newly_enriched": 0,
            "live_count": len(cached_live_map),
            "sample_count": len(sample_jobs),
            "new_high_match_jobs": [],
            "gemini_status": gemini.status_summary(),
        }

    reused_live_jobs: list[dict[str, Any]] = []
    brand_new_raw_jobs: list[dict[str, Any]] = []

    for raw_item in fetched_raw:
        refnr = raw_item["refnr"]
        if refnr in cached_live_map:
            reused_live_jobs.append(cached_live_map[refnr])
        else:
            brand_new_raw_jobs.append(raw_item)

    print(f"[fetch_jobs] 命中历史缓存 {len(reused_live_jobs)} 条，新增待清洗岗位 {len(brand_new_raw_jobs)} 条。")
    newly_enriched = enrich_batch_with_gemini(brand_new_raw_jobs, gemini=gemini)

    all_live_jobs = newly_enriched + reused_live_jobs
    all_live_jobs.sort(
        key=lambda x: (
            int(x.get("bme_match_score", 0)),
            1 if x.get("is_public_or_major") else 0,
            str(x.get("published_at", "")),
        ),
        reverse=True,
    )

    # 实抓数据置顶，同时保留清晰标记为 `sample` 的教学基准数据（含低薪反面教材）供对比参考
    combined_jobs = all_live_jobs + sample_jobs
    now_iso = utc_now_iso()
    has_live = len(all_live_jobs) > 0

    output_payload = {
        "meta": {
            "updated_at": now_iso,
            "data_mode": "live_and_sample" if has_live else existing_meta.get("data_mode", "sample_baseline"),
            "data_mode_label": (
                f"已接入联邦就业局（BA）实抓数据（实抓 {len(all_live_jobs)} 条 + 基准示例 {len(sample_jobs)} 条）"
                if has_live
                else "高质量基准示例数据"
            ),
            "source_api": BA_JOBSUCHE_API_URL,
            "ai_engine": get_gemini_model() if gemini.is_available else f"rule-fallback ({gemini.unavailable_reason})",
            "total_count": len(combined_jobs),
            "live_count": len(all_live_jobs),
            "sample_count": len(sample_jobs),
            "redline_brutto_eur": REDLINE_BRUTTO_EUR,
            "redline_netto_eur": REDLINE_NETTO_EUR,
        },
        "jobs": combined_jobs,
    }

    JOBS_JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
    JOBS_JSON_PATH.write_text(json.dumps(output_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    new_high_match = [j for j in newly_enriched if int(j.get("bme_match_score", 0)) >= 8]
    return {
        "fetched_total": len(fetched_raw),
        "newly_enriched": len(newly_enriched),
        "live_count": len(all_live_jobs),
        "sample_count": len(sample_jobs),
        "new_high_match_jobs": new_high_match,
        "gemini_status": gemini.status_summary(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="从德国联邦就业局 Jobsuche API 抓取并清洗 BME 双元制岗位")
    parser.add_argument("--dry-run", action="store_true", help="本地干跑测试模式")
    parser.add_argument("--skip-ai", action="store_true", help="跳过 Gemini API，仅用规则清洗")
    parser.add_argument("--max-per-keyword", type=int, default=12, help="每个德语关键词单次拉取上限")
    args = parser.parse_args()
    res = run_job_fetcher(dry_run=args.dry_run, skip_ai=args.skip_ai, max_per_keyword=args.max_per_keyword)
    print(f"[fetch_jobs] 完成: {json.dumps(res, ensure_ascii=False, default=str)}")


if __name__ == "__main__":
    main()
