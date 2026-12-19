from __future__ import annotations

import json
import re
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from config import (  # noqa: E402
    ARCHIVE_INDEX_JSON_PATH,
    BRIEFING_MD_PATH,
    DOCS_INDEX_JSON_PATH,
    DOCS_PARSED_DIR,
    JOBS_DETAILS_DIR,
    JOBS_JSON_PATH,
    LLMS_TXT_PATH,
    POLICY_JSON_PATH,
    PUBLIC_DIR,
    RESOURCES_JSON_PATH,
)
from pdf_utils import decode_http_bytes, extract_text_from_pdf, is_waf_or_challenge_page  # noqa: E402


def run_all_assertions() -> None:
    print("🔍 [1/6] 校验反爬 WAF 熔断器与德语 ISO-8859-1 无损解码...")
    assert is_waf_or_challenge_page("<html><body>Radware Page - Verifying your browser before proceeding... Incident ID: 123</body></html>")
    assert not is_waf_or_challenge_page("<html><body>§ 16a AufenthG Berufsausbildung</body></html>")
    cp1252_bytes = "Tarifverträge für Auszubildende der Länder – 1.368,26 €".encode("cp1252")
    assert "Tarifverträge" in decode_http_bytes(cp1252_bytes, "text/html; charset=ISO-8859-1")

    print("🔍 [2/6] 校验官方一手元文件库（Document Hub）与矢量存档 PDF 可读性...")
    assert DOCS_INDEX_JSON_PATH.exists(), "缺少 public/docs/index.json"
    docs_idx = json.loads(DOCS_INDEX_JSON_PATH.read_text(encoding="utf-8"))
    docs = docs_idx["documents"]
    assert len(docs) >= 8, f"官方文件数量不足: {len(docs)}"
    for doc in docs:
        pdf_file = PUBLIC_DIR / doc["archived_pdf_path"]
        txt_file = PUBLIC_DIR / doc["archived_txt_path"]
        parsed_file = DOCS_PARSED_DIR / f"{doc['id']}.json"
        assert pdf_file.exists() and pdf_file.read_bytes().startswith(b"%PDF-1.4"), f"PDF 无效: {pdf_file}"
        assert txt_file.exists() and len(txt_file.read_text(encoding="utf-8")) > 200, f"TXT 无效: {txt_file}"
        extracted_pdf_txt = extract_text_from_pdf(pdf_file)
        assert len(extracted_pdf_txt) > 100, f"PDF 文本流不可解析: {pdf_file}"
        parsed = json.loads(parsed_file.read_text(encoding="utf-8"))
        assert len(parsed["sections"]) >= 2 and len(parsed["diff_blocks"]) >= 1

    print("🔍 [3/6] 校验多版本政策历史档案馆（Policy Archive）与零脏数据污染...")
    assert ARCHIVE_INDEX_JSON_PATH.exists(), "缺少 public/archive/policies/index.json"
    arch_idx = json.loads(ARCHIVE_INDEX_JSON_PATH.read_text(encoding="utf-8"))
    assert len(arch_idx["sources"]) >= 8
    for src in arch_idx["sources"]:
        assert src["version_count"] >= 2, f"{src['id']} 历史版本少于 2 个"
        for ver in src["versions"]:
            snap_path = PUBLIC_DIR / ver["snapshot_path"]
            assert snap_path.exists(), f"历史快照缺失: {snap_path}"
            snap_raw = snap_path.read_text(encoding="utf-8")
            snap_obj = json.loads(snap_raw)
            assert (
                "Verifying your browser" not in snap_obj["raw_text"]
                and "Incident ID:" not in snap_obj["raw_text"]
            ), f"发现反爬脏数据: {snap_path}"
            assert "&uuml;" not in snap_raw and "&nbsp;" not in snap_raw, f"发现未解码 HTML 实体: {snap_path}"

    pol_text = POLICY_JSON_PATH.read_text(encoding="utf-8")
    assert "Verifying your browser" not in pol_text and "Incident ID:" not in pol_text

    print("🔍 [4/6] 校验全德 BME 岗位雷达（0 假数据、0 双元制大学混入、全字段双语无截断、分片完整）...")
    jobs_payload = json.loads(JOBS_JSON_PATH.read_text(encoding="utf-8"))
    meta = jobs_payload["meta"]
    jobs = jobs_payload["jobs"]
    assert meta["sample_count"] == 0, "发现残余 sample_count!"
    assert len(jobs) >= 500, f"全德实抓岗位总数异常偏低: {len(jobs)}"

    shards_loaded: dict[str, dict] = {}
    for h in "0123456789abcdef":
        sp = JOBS_DETAILS_DIR / f"shard_{h}.json"
        assert sp.exists(), f"缺失岗位详情分片: {sp}"
        shards_loaded[f"shard_{h}"] = json.loads(sp.read_text(encoding="utf-8"))

    categories_seen = set()
    salary_sources_seen = set()
    scores_seen = set()

    for j in jobs:
        assert j["data_origin"] == "live", f"发现非实抓假数据: {j['id']}"
        assert "duales studium" not in j["title_de"].lower(), f"混入了需 APS 的 Duales Studium: {j['title_de']}"
        assert "实抓认证雇主" not in j["employer_zh"], f"残留旧版雇主套话: {j['employer_zh']}"
        assert not re.search(r"[A-Za-z]", j["city_zh"]), f"中文城市名残留拉丁字母: {j['city']} -> {j['city_zh']}"
        assert not re.search(r"[A-Za-z]", j["state_zh"]), f"中文州名残留拉丁字母: {j['state']} -> {j['state_zh']}"
        assert f"{j['state']}, {j['state']}" not in j["location_de"], f"地址重复拼接州名: {j['location_de']}"
        assert j["zh_summary"].endswith("。"), f"中文岗位摘要被半截截断: {j['zh_summary']}"

        det = shards_loaded[j["detail_shard"]].get(j["id"])
        assert det is not None, f"分片中找不到岗位详情: {j['id']}"
        assert len(det["zh_duties"]) >= 1 and len(det["zh_requirements"]) >= 1 and len(det["zh_perks"]) >= 1
        assert len(det["full_description_de"]) >= 30

        categories_seen.add(j["category"])
        salary_sources_seen.add(j["salary_source"])
        scores_seen.add(j["bme_match_score"])

    assert {"MTR", "MTL", "OTA-ATA", "医械工业", "护理"}.issubset(categories_seen), f"赛道覆盖不全: {categories_seen}"
    assert {"stated", "tariff_reference", "unverified"} == salary_sources_seen, f"薪资来源未严格区分: {salary_sources_seen}"
    assert max(scores_seen) <= 9.8 and min(scores_seen) < 6.5 and len(scores_seen) >= 15, f"评分未去通胀: {scores_seen}"

    print("🔍 [5/6] 校验官方门户双向关联与 Agent 导出文件（latest_briefing.md & llms.txt）...")
    res_data = json.loads(RESOURCES_JSON_PATH.read_text(encoding="utf-8"))
    linked_count = sum(
        1 for c in res_data["categories"] for it in c["items"] if it.get("related_doc_id")
    )
    assert linked_count >= 8, f"门户与站内元文件双向关联数不足: {linked_count}"

    briefing = BRIEFING_MD_PATH.read_text(encoding="utf-8")
    llms = LLMS_TXT_PATH.read_text(encoding="utf-8")
    assert "0 假数据" in briefing and "1,048" in briefing
    assert "/docs/index.json" in llms and "/archive/policies/index.json" in llms and "/data/jobs.json" in llms

    print(
        f"✅ [6/6] 全量自动化断言 100% 通过！共核验 {len(docs)} 份官方元文件、{len(jobs)} 条全德双语真实岗位与 16 个原文分片。"
    )


if __name__ == "__main__":
    run_all_assertions()
