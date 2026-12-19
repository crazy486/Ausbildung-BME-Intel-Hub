from __future__ import annotations

import argparse
import base64
import concurrent.futures
import hashlib
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from bilingual_dict import (  # noqa: E402
    clean_and_translate_location,
    compute_bme_score,
    extract_salary_intelligence,
    parse_job_description_bilingual,
    translate_and_classify_employer,
    translate_job_title,
)
from config import (  # noqa: E402
    BA_JOB_DETAIL_WEB_URL_TEMPLATE,
    BA_JOBSUCHE_API_ENDPOINTS,
    BA_JOBSUCHE_API_KEY,
    BA_JOBSUCHE_DETAIL_URL_TEMPLATE,
    BA_JOBSUCHE_SEARCH_URL,
    BME_SEARCH_QUERIES,
    JOB_DETAILS_CACHE_PATH,
    JOBS_DETAILS_DIR,
    JOBS_JSON_PATH,
    MEDTECH_RELEVANCE_KEYWORDS,
    REDLINE_BRUTTO_EUR,
    REDLINE_NETTO_EUR,
    get_gemini_model,
)
from gemini_client import GeminiService  # noqa: E402

ALLOWED_CATEGORIES = {"MTR", "MTL", "OTA-ATA", "医械工业", "护理", "其他"}


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def shard_key_for_refnr(refnr: str) -> str:
    digest = hashlib.md5(refnr.encode("utf-8")).hexdigest()
    return f"shard_{digest[0]}"


def _http_get_json(url: str, headers: dict[str, str], params: dict[str, str] | None = None, timeout: int = 18) -> dict[str, Any]:
    try:
        import requests  # type: ignore

        resp = requests.get(url, headers=headers, params=params, timeout=timeout)
        resp.raise_for_status()
        return resp.json()
    except ImportError:
        import urllib.parse
        import urllib.request

        full_url = f"{url}?{urllib.parse.urlencode(params)}" if params else url
        req = urllib.request.Request(full_url, headers=headers)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))


def load_existing_jobs() -> tuple[dict[str, Any], list[dict[str, Any]]]:
    if JOBS_JSON_PATH.exists():
        try:
            payload = json.loads(JOBS_JSON_PATH.read_text(encoding="utf-8"))
            if isinstance(payload, dict) and isinstance(payload.get("jobs"), list):
                # v2.0 铁律：彻底过滤剔除任何历史遗留的 sample 假数据
                real_only = [j for j in payload["jobs"] if j.get("data_origin") == "live"]
                return payload.get("meta", {}), real_only
        except json.JSONDecodeError:
            pass
    return {}, []


def load_detail_cache() -> dict[str, dict[str, Any]]:
    cache: dict[str, dict[str, Any]] = {}
    if JOB_DETAILS_CACHE_PATH.exists():
        try:
            data = json.loads(JOB_DETAILS_CACHE_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                cache = data
        except json.JSONDecodeError:
            pass

    # 若在无本地缓存的 CI 环境（如 GitHub Actions 全新 Runner）运行，自动从已发布的分片库预热增量缓存
    if not cache and JOBS_JSON_PATH.exists() and JOBS_DETAILS_DIR.exists():
        try:
            jobs_payload = json.loads(JOBS_JSON_PATH.read_text(encoding="utf-8"))
            shard_Pool: dict[str, dict[str, Any]] = {}
            for sp in JOBS_DETAILS_DIR.glob("shard_*.json"):
                shard_Pool.update(json.loads(sp.read_text(encoding="utf-8")))
            for j in jobs_payload.get("jobs", []):
                ref = str(j.get("refnr") or "")
                jid = str(j.get("id") or "")
                mod_ts = str(j.get("modified_ts") or "")
                det_obj = shard_Pool.get(jid)
                if ref and mod_ts and det_obj and det_obj.get("full_description_de"):
                    cache[ref] = {
                        "fetched_ok": True,
                        "modified_ts": mod_ts,
                        "cached_at": str(j.get("last_seen_at") or ""),
                        "firma": str(j.get("employer") or ""),
                        "externeUrl": str(j.get("url") or ""),
                        "plz": str(j.get("plz") or ""),
                        "city": str(j.get("city") or ""),
                        "state": str(j.get("state") or ""),
                        "degree": str(det_obj.get("degree_code") or ""),
                        "description_de": str(det_obj.get("full_description_de") or ""),
                    }
        except Exception:
            pass
    return cache


def save_detail_cache(cache: dict[str, dict[str, Any]]) -> None:
    JOB_DETAILS_CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    # 仅保留最近活跃的最多 2,500 条缓存，防止无限增长
    if len(cache) > 2500:
        sorted_items = sorted(cache.items(), key=lambda kv: str(kv[1].get("cached_at", "")), reverse=True)[:2500]
        cache = dict(sorted_items)
    JOB_DETAILS_CACHE_PATH.write_text(json.dumps(cache, ensure_ascii=False) + "\n", encoding="utf-8")


def _detect_category(title_de: str, beruf: str, employer_de: str, default_cat: str) -> str:
    combined = f"{title_de} {beruf} {employer_de}".lower()
    if any(k in combined for k in ("radiologie", "mtr", "mt-r", "mtra")):
        return "MTR"
    if any(k in combined for k in ("laboratorium", "mtl", "mt-l", "mtla")):
        return "MTL"
    if any(k in combined for k in ("operationstechnisch", "anästhesietechnisch", "ota", "ata")):
        return "OTA-ATA"
    if any(k in combined for k in ("pflegefach", "krankenpflege", "gesundheits- und krankenpflege")):
        return "护理"
    if any(
        k in combined
        for k in ("mechatroniker", "elektroniker", "feinwerkmechaniker", "industriemechaniker", "medizintechnik", "orthopädie")
    ):
        return "医械工业"
    return default_cat if default_cat in ALLOWED_CATEGORIES else "其他"


def _extract_search_offer(offer: dict[str, Any], query_cfg: dict[str, Any]) -> dict[str, Any] | None:
    refnr = str(offer.get("referenznummer") or offer.get("refnr") or offer.get("hashId") or "").strip()
    if not refnr:
        return None

    # 严格排除需要 APS 审核的双元制大学（Duales Studium），100% 锁定免 APS 的双元制职业培训（Ausbildung）
    ausb_art = str(offer.get("ausbildungsart") or "").upper()
    raw_title_probe = str(offer.get("stellenangebotsTitel") or offer.get("titel") or "").lower()
    if "DUALES_STUDIUM" in ausb_art or "duales studium" in raw_title_probe or "bachelor of " in raw_title_probe:
        return None

    city = ""
    state = ""
    plz = ""
    lokationen = offer.get("stellenlokationen")
    if isinstance(lokationen, list) and lokationen and isinstance(lokationen[0], dict):
        adresse = lokationen[0].get("adresse") or {}
        if isinstance(adresse, dict):
            city = str(adresse.get("ort") or "").strip()
            state = str(adresse.get("region") or "").strip()
            plz = str(adresse.get("plz") or "").strip()
    if not city:
        arbeitsort = offer.get("arbeitsort") or {}
        if isinstance(arbeitsort, dict):
            city = str(arbeitsort.get("ort") or "").strip()
            state = str(arbeitsort.get("region") or "").strip()
            plz = str(arbeitsort.get("plz") or "").strip()

    title_de = str(
        offer.get("stellenangebotsTitel")
        or offer.get("titel")
        or offer.get("hauptberuf")
        or offer.get("beruf")
        or query_cfg["query"]
    ).strip()
    beruf = str(offer.get("hauptberuf") or offer.get("beruf") or "").strip()
    employer_raw = str(offer.get("firma") or offer.get("arbeitgeber") or "").strip()

    eintrittszeitraum = offer.get("eintrittszeitraum")
    if isinstance(eintrittszeitraum, dict) and eintrittszeitraum.get("von"):
        start_date = str(eintrittszeitraum["von"]).strip()[:10]
    else:
        start_date = str(offer.get("eintrittsdatum") or "2027-09-01").strip()[:10]

    veroeff = offer.get("veroeffentlichungszeitraum")
    veroeff_von = veroeff.get("von") if isinstance(veroeff, dict) else None
    published_at = str(
        veroeff_von
        or offer.get("datumErsteVeroeffentlichung")
        or offer.get("aktuelleVeroeffentlichungsdatum")
        or str(offer.get("aenderungsdatum") or "")[:10]
        or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    ).strip()[:10]

    modified_ts = str(offer.get("aenderungsdatum") or offer.get("modifikationsTimestamp") or published_at)
    ext_url = str(offer.get("externeUrl") or "").strip()

    return {
        "refnr": refnr,
        "title_de": title_de,
        "beruf": beruf,
        "employer_raw": employer_raw,
        "city_raw": city or "Deutschland",
        "state_raw": state or "Deutschland",
        "plz_raw": plz,
        "start_date": start_date,
        "published_at": published_at,
        "modified_ts": modified_ts,
        "ext_url": ext_url,
        "keyword_hit": query_cfg["query"],
        "default_category": query_cfg["default_category"],
        "require_medtech_context": bool(query_cfg.get("require_medtech_context", False)),
    }


def fetch_all_ba_search_pages(page_size: int = 100, max_per_keyword_override: int | None = None) -> tuple[list[dict[str, Any]], int]:
    """
    突破 v1.0 单页 12 条截断限制：按每个 BME 核心词根循环全分页拉取并跨词去重。
    """
    headers = {
        "X-API-Key": BA_JOBSUCHE_API_KEY,
        "Accept": "application/json",
        "User-Agent": "Ausbildung-BME-Hub/2.0 (+https://github.com)",
    }

    dedup_map: dict[str, dict[str, Any]] = {}
    failed_queries = 0
    active_endpoint = BA_JOBSUCHE_API_ENDPOINTS[0]

    for q_cfg in BME_SEARCH_QUERIES:
        query_str = q_cfg["query"]
        configured_max_pages = int(q_cfg.get("max_pages", 3))
        effective_size = min(page_size, max_per_keyword_override) if max_per_keyword_override else page_size
        max_pages = 1 if (max_per_keyword_override and max_per_keyword_override <= page_size) else configured_max_pages

        page = 1
        query_captured = 0
        total_available = 0

        while page <= max_pages:
            params = {
                "angebotsart": "4",
                "was": query_str,
                "page": str(page),
                "size": str(effective_size),
            }
            data: dict[str, Any] | None = None
            last_exc: Exception | None = None

            endpoints_to_try = [BA_JOBSUCHE_SEARCH_URL]
            for attempt_idx in range(3):
                try:
                    if attempt_idx > 0:
                        import time

                        time.sleep(0.8 * attempt_idx)
                    data = _http_get_json(endpoints_to_try[0], headers=headers, params=params, timeout=20)
                    break
                except Exception as exc:
                    last_exc = exc
                    continue

            if data is None:
                if page == 1:
                    failed_queries += 1
                print(f"[fetch_jobs] 警告：词组 '{query_str}' 第 {page} 页请求失败 ({last_exc})。")
                break

            total_available = int(data.get("maxErgebnisse") or 0)
            raw_offers = data.get("ergebnisliste")
            if not isinstance(raw_offers, list):
                raw_offers = data.get("stellenangebote") or []
            if not isinstance(raw_offers, list) or not raw_offers:
                break

            for offer in raw_offers:
                if not isinstance(offer, dict):
                    continue
                extracted = _extract_search_offer(offer, q_cfg)
                if not extracted:
                    continue
                refnr = extracted["refnr"]
                if refnr not in dedup_map:
                    dedup_map[refnr] = extracted
                    query_captured += 1
                else:
                    # 若某岗位既命中严格医疗词又命中泛工业词，优先豁免工业过滤
                    if not extracted["require_medtech_context"]:
                        dedup_map[refnr]["require_medtech_context"] = False

            if max_per_keyword_override and query_captured >= max_per_keyword_override:
                break
            if len(raw_offers) < effective_size or page * effective_size >= total_available:
                break
            page += 1

        print(
            f"[fetch_jobs] 检索 '{query_str}' (全网共 {total_available} 条) -> 新增去重候选 {query_captured} 条。"
        )

    return list(dedup_map.values()), failed_queries


def _fetch_single_job_detail(refnr: str, headers: dict[str, str]) -> tuple[str, dict[str, Any] | None]:
    encoded = base64.b64encode(refnr.encode("utf-8")).decode("ascii")
    url = BA_JOBSUCHE_DETAIL_URL_TEMPLATE.format(encoded_refnr=encoded)
    try:
        detail = _http_get_json(url, headers=headers, params=None, timeout=14)
        return refnr, detail
    except Exception:
        return refnr, None


def hydrate_job_details_incremental(
    candidates: list[dict[str, Any]],
    detail_cache: dict[str, dict[str, Any]],
    max_workers: int = 10,
) -> tuple[dict[str, dict[str, Any]], int, int]:
    """
    并发拉取 `pc/v4/jobdetails/{base64(refnr)}` 完整德语招工全文、邮编与学历要求；
    对 `modified_ts` 未变化的老岗位直接命中本地缓存，极速且零多余请求。
    """
    headers = {
        "X-API-Key": BA_JOBSUCHE_API_KEY,
        "Accept": "application/json",
        "User-Agent": "Ausbildung-BME-Hub/2.0 (+https://github.com)",
    }

    to_fetch: list[str] = []
    cache_hits = 0
    now_iso = utc_now_iso()

    for item in candidates:
        refnr = item["refnr"]
        cached = detail_cache.get(refnr)
        if cached and cached.get("modified_ts") == item["modified_ts"] and cached.get("fetched_ok"):
            cache_hits += 1
            cached["cached_at"] = now_iso
        else:
            to_fetch.append(refnr)

    fetched_count = 0
    if to_fetch:
        print(f"[fetch_jobs] 详情缓存命中 {cache_hits} 条，正在并发拉取 {len(to_fetch)} 条新增/更新岗位的完整德语招工启事...")
        mod_map = {c["refnr"]: c["modified_ts"] for c in candidates}

        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as pool:
            futures = [pool.submit(_fetch_single_job_detail, ref, headers) for ref in to_fetch]
            for fut in concurrent.futures.as_completed(futures):
                refnr, detail = fut.result()
                if detail and isinstance(detail, dict):
                    fetched_count += 1
                    plz = ""
                    city_det = ""
                    state_det = ""
                    loks = detail.get("stellenlokationen")
                    if isinstance(loks, list) and loks and isinstance(loks[0], dict):
                        adr = loks[0].get("adresse") or {}
                        if isinstance(adr, dict):
                            plz = str(adr.get("plz") or "").strip()
                            city_det = str(adr.get("ort") or "").strip()
                            state_det = str(adr.get("region") or "").strip()

                    detail_cache[refnr] = {
                        "fetched_ok": True,
                        "modified_ts": mod_map.get(refnr, ""),
                        "cached_at": now_iso,
                        "firma": str(detail.get("firma") or "").strip(),
                        "allianzpartnerName": str(detail.get("allianzpartnerName") or "").strip(),
                        "externeUrl": str(detail.get("externeUrl") or detail.get("allianzpartnerUrl") or "").strip(),
                        "plz": plz,
                        "city": city_det,
                        "state": state_det,
                        "degree": str(detail.get("geforderterBildungsabschluss") or "").strip(),
                        "verguetungsangabe": str(detail.get("verguetungsangabe") or "").strip(),
                        "description_de": str(detail.get("stellenangebotsBeschreibung") or "").strip(),
                    }
                else:
                    detail_cache[refnr] = {
                        "fetched_ok": False,
                        "modified_ts": mod_map.get(refnr, ""),
                        "cached_at": now_iso,
                        "description_de": "",
                    }

    return detail_cache, cache_hits, fetched_count


def is_medtech_relevant(candidate: dict[str, Any], detail_entry: dict[str, Any]) -> bool:
    """
    针对工业机电/电子岗，校验雇主或完整招工启事中是否确实涉及医疗器械/光学/实验室/医院工程领域，
    过滤掉被 BA 搜索引擎泛匹配带出的家电维修（Haushaltgeräte）、普通汽修或建筑布线岗。
    """
    title_low = candidate.get("title_de", "").lower()
    if "duales studium" in title_low or "bachelor of " in title_low:
        return False

    if not candidate.get("require_medtech_context"):
        return True

    if any(bad in title_low for bad in ("haushaltgerät", "kfz-", "kraftfahrzeug", "baumaschinen")):
        return False

    haystack = " ".join(
        [
            candidate.get("title_de", ""),
            candidate.get("employer_raw", ""),
            detail_entry.get("firma", ""),
            detail_entry.get("description_de", ""),
        ]
    ).lower()
    return any(kw in haystack for kw in MEDTECH_RELEVANCE_KEYWORDS)


def maybe_polish_new_jobs_with_gemini(
    jobs_to_polish: list[dict[str, Any]],
    details_map: dict[str, dict[str, Any]],
    gemini: GeminiService,
    max_ai_items: int = 36,
    batch_size: int = 12,
) -> int:
    """
    当配置了 GEMINI_API_KEY 时，对最新高优岗位增量调用 Gemini 进一步润色雇主译名与中文亮点摘要；
    严格控制单次批次数避免触发免费层 RPM 限流。
    """
    if not gemini.is_available or not jobs_to_polish:
        return 0

    targets = jobs_to_polish[:max_ai_items]
    polished_count = 0
    sys_inst = "你是德国双元制（Ausbildung）与生医工（BME）求职翻译专家。请输出合法的 JSON 数组，中文准确精炼、绝不截断句子。"

    for i in range(0, len(targets), batch_size):
        batch = targets[i : i + batch_size]
        payload = [
            {
                "id": j["id"],
                "title_de": j["title_de"],
                "employer_de": j["employer"],
                "city_de": j["city"],
                "desc_excerpt": details_map.get(j["id"], {}).get("full_description_de", "")[:700],
            }
            for j in batch
        ]
        prompt = f"""
请将以下 {len(payload)} 个德国双元制岗位补充精准中文信息，返回 JSON 数组，每项含：
- "id": 原样返回
- "employer_zh": 精准中文雇主机构译名（保留核心品牌/城市特征，不写废话）
- "zh_summary": 70-120字完整流畅的中文岗位培养方向与契合亮点概述（完整句号结尾）

输入：
{json.dumps(payload, ensure_ascii=False)}
""".strip()
        parsed, status = gemini.generate_json(prompt=prompt, system_instruction=sys_inst)
        if status == "gemini_enriched" and isinstance(parsed, list):
            by_id = {str(r.get("id")): r for r in parsed if isinstance(r, dict) and r.get("id")}
            for job in batch:
                row = by_id.get(job["id"])
                if row:
                    if row.get("employer_zh"):
                        job["employer_zh"] = str(row["employer_zh"]).strip()
                    if row.get("zh_summary"):
                        job["zh_summary"] = str(row["zh_summary"]).strip()
                    job["ai_status"] = "gemini_enriched"
                    polished_count += 1
    return polished_count


def run_job_fetcher(
    dry_run: bool = False,
    skip_ai: bool = False,
    max_per_keyword: int | None = None,
) -> dict[str, Any]:
    gemini = GeminiService(skip_ai=skip_ai)
    existing_meta, existing_live_jobs = load_existing_jobs()
    existing_by_refnr: dict[str, dict[str, Any]] = {
        str(j.get("refnr") or j.get("id", "").replace("BA-", "")): j for j in existing_live_jobs
    }

    if dry_run:
        # 演练双语地址清洗、薪资分离与去通胀评分
        loc = clean_and_translate_location("Fürth, Bayern", "BAYERN", "90766")
        assert loc["city_de"] == "Fürth" and loc["city_zh"] == "菲尔特" and loc["state_zh"] == "巴伐利亚州"
        sal = extract_salary_intelligence(
            "Vergütung nach TVAöD: 1. Ausbildungsjahr: 1.368,26 €, 2. Ausbildungsjahr: 1.418,20 €",
            "MTR",
            "public_hospital",
            "Klinikum Fürth",
        )
        assert sal["salary_source"] == "stated" and sal["y1_brutto_eur"] == 1368
        print(
            f"[fetch_jobs] --dry-run 校验通过：本地现有真实岗位 {len(existing_live_jobs)} 条（假数据 0 条），双语解析与薪资提取断言通过。"
        )
        return {
            "fetched_candidates": len(existing_live_jobs),
            "active_count": sum(1 for j in existing_live_jobs if j.get("status", "active") == "active"),
            "expired_count": sum(1 for j in existing_live_jobs if j.get("status") == "expired"),
            "new_last_7d_count": int(existing_meta.get("new_last_7d_count", 0)),
            "sample_count": 0,
            "gemini_status": gemini.status_summary(),
        }

    candidates, failed_queries = fetch_all_ba_search_pages(
        page_size=100,
        max_per_keyword_override=max_per_keyword,
    )

    if not candidates and failed_queries == len(BME_SEARCH_QUERIES):
        print("[fetch_jobs] 网络暂不可达，保留现有真实岗位数据。")
        return {
            "fetched_candidates": 0,
            "active_count": len(existing_live_jobs),
            "expired_count": 0,
            "new_last_7d_count": 0,
            "sample_count": 0,
            "new_high_match_jobs": [],
            "gemini_status": gemini.status_summary(),
        }

    detail_cache = load_detail_cache()
    detail_cache, cache_hits, newly_fetched_details = hydrate_job_details_incremental(candidates, detail_cache)
    save_detail_cache(detail_cache)

    now_dt = datetime.now(timezone.utc)
    now_iso = now_dt.replace(microsecond=0).isoformat().replace("+00:00", "Z")
    seven_days_ago_str = (now_dt - timedelta(days=7)).strftime("%Y-%m-%d")

    active_jobs: list[dict[str, Any]] = []
    details_by_id: dict[str, dict[str, Any]] = {}
    brand_new_jobs: list[dict[str, Any]] = []
    active_refnrs: set[str] = set()
    rejected_non_target_refnrs: set[str] = set()
    filtered_out_non_medtech = 0

    for cand in candidates:
        refnr = cand["refnr"]
        det = detail_cache.get(refnr, {})

        if not is_medtech_relevant(cand, det):
            filtered_out_non_medtech += 1
            rejected_non_target_refnrs.add(refnr)
            continue

        active_refnrs.add(refnr)
        prev_job = existing_by_refnr.get(refnr, {})

        employer_raw = det.get("firma") or cand["employer_raw"]
        plz_raw = det.get("plz") or cand["plz_raw"]
        city_raw = det.get("city") or cand["city_raw"]
        state_raw = det.get("state") or cand["state_raw"]
        desc_de = det.get("description_de") or ""
        degree_code = det.get("degree") or ""

        ext_url = cand["ext_url"] or det.get("externeUrl") or ""
        job_url = (
            ext_url
            if ext_url.startswith("http") and "arbeitsagentur.de" not in ext_url
            else BA_JOB_DETAIL_WEB_URL_TEMPLATE.format(refnr=refnr)
        )
        ba_official_url = BA_JOB_DETAIL_WEB_URL_TEMPLATE.format(refnr=refnr)

        category = _detect_category(cand["title_de"], cand["beruf"], employer_raw, cand["default_category"])
        loc_info = clean_and_translate_location(city_raw, state_raw, plz_raw)
        emp_info = translate_and_classify_employer(
            raw_employer=employer_raw,
            city_zh=loc_info["city_zh"],
            category=category,
            description_de=desc_de,
        )
        title_zh = translate_job_title(cand["title_de"], category, cand["start_date"])
        sal_info = extract_salary_intelligence(
            description_de=desc_de,
            category=category,
            institution_type=emp_info["institution_type"],
            employer_de=emp_info["employer_de"],
        )
        parsed_body = parse_job_description_bilingual(
            description_de=desc_de,
            degree_code=degree_code,
            category=category,
            title_zh=title_zh,
            employer_zh=emp_info["employer_zh"],
            location_zh=loc_info["location_zh"],
            start_date=cand["start_date"],
        )
        score, score_breakdown = compute_bme_score(
            category=category,
            institution_type=emp_info["institution_type"],
            salary_info=sal_info,
            start_date=cand["start_date"],
            has_dorm=parsed_body["has_dorm"],
            perk_count=len(parsed_body["zh_perks"]),
            has_full_desc=len(desc_de) >= 120,
        )

        first_seen_at = str(prev_job.get("first_seen_at") or now_iso)
        is_recent_7d = cand["published_at"] >= seven_days_ago_str
        shard_name = shard_key_for_refnr(refnr)
        job_id = f"BA-{refnr}"

        # 若老岗位曾被 Gemini 润色过，保留润色后的雇主译名与摘要
        prev_ai_status = str(prev_job.get("ai_status", ""))
        employer_zh_final = (
            str(prev_job["employer_zh"])
            if prev_ai_status == "gemini_enriched"
            and prev_job.get("employer_zh")
            and "实抓认证雇主" not in str(prev_job.get("employer_zh"))
            else emp_info["employer_zh"]
        )
        zh_summary_final = (
            str(prev_job["zh_summary"])
            if prev_ai_status == "gemini_enriched" and len(str(prev_job.get("zh_summary", ""))) >= 55
            else parsed_body["zh_summary"]
        )

        perk_tags: list[str] = []
        if parsed_body["has_dorm"]:
            perk_tags.append("提供宿舍")
        if any("交通" in p for p in parsed_body["zh_perks"]):
            perk_tags.append("交通票补贴")
        if any("年终" in p for p in parsed_body["zh_perks"]):
            perk_tags.append("年终津贴")
        if any("学习终端" in p for p in parsed_body["zh_perks"]):
            perk_tags.append("配发iPad/电脑")

        job_index_record = {
            "id": job_id,
            "refnr": refnr,
            "detail_shard": shard_name,
            "data_origin": "live",
            "status": "active",
            "is_new_7d": is_recent_7d,
            "ai_status": "gemini_enriched" if prev_ai_status == "gemini_enriched" else "domain_bilingual_v2",
            "title_de": cand["title_de"],
            "title_zh": title_zh,
            "beruf_de": cand["beruf"],
            "employer": emp_info["employer_de"],
            "employer_zh": employer_zh_final,
            "institution_type": emp_info["institution_type"],
            "institution_label": emp_info["institution_label"],
            "is_public_or_major": emp_info["is_public_or_major"],
            "plz": loc_info["plz"],
            "city": loc_info["city_de"],
            "city_zh": loc_info["city_zh"],
            "state": loc_info["state_de"],
            "state_zh": loc_info["state_zh"],
            "location_de": loc_info["location_de"],
            "location_zh": loc_info["location_zh"],
            "start_date": cand["start_date"],
            "published_at": cand["published_at"],
            "modified_ts": cand["modified_ts"],
            "first_seen_at": first_seen_at,
            "last_seen_at": now_iso,
            "url": job_url,
            "ba_url": ba_official_url,
            "category": category,
            "bme_match_score": score,
            "score_breakdown": score_breakdown,
            "salary_source": sal_info["salary_source"],
            "salary_source_label": sal_info["salary_source_label"],
            "tariff_label": sal_info["tariff_label"],
            "y1_brutto_eur": sal_info["y1_brutto_eur"],
            "y2_brutto_eur": sal_info["y2_brutto_eur"],
            "y3_brutto_eur": sal_info["y3_brutto_eur"],
            "estimated_brutto_eur": sal_info["y1_brutto_eur"],
            "estimated_netto_eur": sal_info["estimated_netto_eur"],
            "redline_margin_eur": sal_info["redline_margin_eur"],
            "redline_status": sal_info["redline_status"],
            "stipend_status": sal_info["stipend_status"],
            "stipend_safety_note": sal_info["stipend_note_zh"],
            "has_dorm": parsed_body["has_dorm"],
            "perk_tags": perk_tags,
            "zh_summary": zh_summary_final,
        }

        details_by_id[job_id] = {
            "id": job_id,
            "refnr": refnr,
            "intake_label_zh": parsed_body["intake_label_zh"],
            "zh_duties": parsed_body["zh_duties"],
            "zh_requirements": parsed_body["zh_requirements"],
            "zh_perks": parsed_body["zh_perks"],
            "degree_code": degree_code,
            "stated_evidence_de": sal_info["stated_evidence_de"],
            "full_description_de": desc_de
            or f"{cand['title_de']} ({cand['beruf']}) bei {emp_info['employer_de']} in {loc_info['location_de']}. Ausbildungsbeginn: {cand['start_date']}.",
        }

        active_jobs.append(job_index_record)
        if refnr not in existing_by_refnr:
            brand_new_jobs.append(job_index_record)

    # 可选 Gemini 增量润色
    brand_new_jobs.sort(key=lambda j: float(j.get("bme_match_score", 0)), reverse=True)
    gemini_polished = maybe_polish_new_jobs_with_gemini(brand_new_jobs, details_by_id, gemini=gemini)

    # 处理过期下架标记（排除双元制大学与主动过滤的非医械岗，且重新清洗历史地址以确保 100% 规范双语）
    expired_jobs: list[dict[str, Any]] = []
    if failed_queries == 0 and max_per_keyword is None:
        for old_ref, old_job in existing_by_refnr.items():
            old_title_low = str(old_job.get("title_de", "")).lower()
            if (
                old_ref in active_refnrs
                or old_ref in rejected_non_target_refnrs
                or "duales studium" in old_title_low
                or "bachelor of " in old_title_low
                or "haushaltgerät" in old_title_low
            ):
                continue
            loc_fix = clean_and_translate_location(
                str(old_job.get("city", "")),
                str(old_job.get("state", "")),
                str(old_job.get("plz", "")),
            )
            exp_copy = {
                **old_job,
                "status": "expired",
                "city": loc_fix["city_de"],
                "city_zh": loc_fix["city_zh"],
                "state": loc_fix["state_de"],
                "state_zh": loc_fix["state_zh"],
                "location_de": loc_fix["location_de"],
                "location_zh": loc_fix["location_zh"],
            }
            expired_jobs.append(exp_copy)
        expired_jobs = expired_jobs[:60]

    active_jobs.sort(
        key=lambda x: (
            float(x.get("bme_match_score", 0)),
            1 if x.get("salary_source") == "stated" else 0,
            1 if x.get("has_dorm") else 0,
            str(x.get("published_at", "")),
        ),
        reverse=True,
    )

    all_stored_jobs = active_jobs + expired_jobs

    # 写入 16 个详情分片文件 `public/data/jobs_details/shard_0.json .. shard_f.json`
    JOBS_DETAILS_DIR.mkdir(parents=True, exist_ok=True)
    shards: dict[str, dict[str, Any]] = {f"shard_{h}": {} for h in "0123456789abcdef"}
    for job_id, det_payload in details_by_id.items():
        s_name = shard_key_for_refnr(det_payload["refnr"])
        shards.setdefault(s_name, {})[job_id] = det_payload

    # 同时保留近期下架岗位的既有分片详情（若存在）
    for s_name, s_dict in shards.items():
        shard_path = JOBS_DETAILS_DIR / f"{s_name}.json"
        if shard_path.exists() and expired_jobs:
            try:
                old_shard = json.loads(shard_path.read_text(encoding="utf-8"))
                expired_ids = {j["id"] for j in expired_jobs}
                for eid in expired_ids:
                    if eid in old_shard and eid not in s_dict:
                        s_dict[eid] = old_shard[eid]
            except Exception:
                pass
        shard_path.write_text(json.dumps(s_dict, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    new_7d_count = sum(1 for j in active_jobs if j.get("is_new_7d"))
    stated_salary_count = sum(1 for j in active_jobs if j.get("salary_source") == "stated")
    tariff_salary_count = sum(1 for j in active_jobs if j.get("salary_source") == "tariff_reference")
    dorm_count = sum(1 for j in active_jobs if j.get("has_dorm"))

    category_counts: dict[str, int] = {}
    for j in active_jobs:
        c = str(j.get("category", "其他"))
        category_counts[c] = category_counts.get(c, 0) + 1

    output_payload = {
        "meta": {
            "version": "2.0.0",
            "updated_at": now_iso,
            "data_mode": "live_verified_only",
            "data_mode_label": f"德国联邦就业局（BA）全德实抓权威数据（有效 {len(active_jobs)} 条 · 近 7 日新增 {new_7d_count} 条 · 0 假数据）",
            "source_api": BA_JOBSUCHE_SEARCH_URL,
            "detail_api": "https://rest.arbeitsagentur.de/jobboerse/jobsuche-service/pc/v4/jobdetails",
            "ai_engine": (
                f"{get_gemini_model()} + domain_bilingual_v2"
                if gemini.is_available
                else f"domain_bilingual_v2 ({gemini.unavailable_reason})"
            ),
            "total_count": len(all_stored_jobs),
            "active_count": len(active_jobs),
            "live_count": len(active_jobs),
            "expired_count": len(expired_jobs),
            "sample_count": 0,
            "new_last_7d_count": new_7d_count,
            "stated_salary_count": stated_salary_count,
            "tariff_salary_count": tariff_salary_count,
            "dorm_count": dorm_count,
            "category_counts": category_counts,
            "redline_brutto_eur": REDLINE_BRUTTO_EUR,
            "redline_netto_eur": REDLINE_NETTO_EUR,
        },
        "jobs": all_stored_jobs,
    }

    JOBS_JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
    JOBS_JSON_PATH.write_text(json.dumps(output_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(
        f"[fetch_jobs] 全量构建完成：有效对口岗位 {len(active_jobs)} 条（剔除非医械泛工业杂音 {filtered_out_non_medtech} 条），"
        f"近 7 日新增 {new_7d_count} 条，原文实标薪资 {stated_salary_count} 条，协议参考 {tariff_salary_count} 条，提供宿舍 {dorm_count} 条。"
    )

    new_high_match = [j for j in brand_new_jobs if float(j.get("bme_match_score", 0)) >= 8.5]
    return {
        "fetched_candidates": len(candidates),
        "filtered_non_medtech": filtered_out_non_medtech,
        "detail_cache_hits": cache_hits,
        "newly_fetched_details": newly_fetched_details,
        "gemini_polished": gemini_polished,
        "active_count": len(active_jobs),
        "expired_count": len(expired_jobs),
        "new_last_7d_count": new_7d_count,
        "stated_salary_count": stated_salary_count,
        "tariff_salary_count": tariff_salary_count,
        "dorm_count": dorm_count,
        "sample_count": 0,
        "new_high_match_jobs": new_high_match,
        "gemini_status": gemini.status_summary(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="v2.0 德国联邦就业局全德双元制 BME 岗位全分页采集与单岗全文双语解析")
    parser.add_argument("--dry-run", action="store_true", help="本地干跑断言校验模式")
    parser.add_argument("--skip-ai", action="store_true", help="跳过 Gemini API，仅使用全字段德中领域解析器")
    parser.add_argument(
        "--max-per-keyword",
        type=int,
        default=None,
        help="可选：限制单关键词抓取条数（默认 None 即启用多页全量拉取）",
    )
    args = parser.parse_args()
    res = run_job_fetcher(dry_run=args.dry_run, skip_ai=args.skip_ai, max_per_keyword=args.max_per_keyword)
    print(f"[fetch_jobs] 结果摘要: {json.dumps({k: v for k, v in res.items() if k != 'new_high_match_jobs'}, ensure_ascii=False)}")


if __name__ == "__main__":
    main()
