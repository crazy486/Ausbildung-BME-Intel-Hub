from __future__ import annotations

import argparse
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

from build_docs_and_archive import (  # noqa: E402
    build_all_documents_and_archives,
    build_structured_line_diff,
)
from config import (  # noqa: E402
    ARCHIVE_INDEX_JSON_PATH,
    ARCHIVE_POLICIES_DIR,
    BUDGET_RMB_RANGE,
    DOCS_INDEX_JSON_PATH,
    POLICY_JSON_PATH,
    POLICY_WATCH_SOURCES,
    REDLINE_BRUTTO_EUR,
    REDLINE_NETTO_EUR,
    REDLINE_NETTO_UPPER_EUR,
    SNAPSHOT_MANIFEST_PATH,
    SNAPSHOTS_DIR,
)
from gemini_client import GeminiService  # noqa: E402
from pdf_utils import extract_clean_text, fetch_url_clean  # noqa: E402


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def compute_sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def build_unified_diff(old_text: str, new_text: str, max_lines: int = 80) -> tuple[str, int]:
    old_lines = old_text.splitlines()
    new_lines = new_text.splitlines()
    diff_lines = list(
        difflib.unified_diff(
            old_lines,
            new_lines,
            fromfile="previous_live_snapshot",
            tofile="current_live_snapshot",
            lineterm="",
            n=2,
        )
    )
    if not diff_lines:
        return "", 0

    changed_chars = sum(
        len(line) - 1
        for line in diff_lines
        if (line.startswith("+") or line.startswith("-"))
        and not line.startswith("+++")
        and not line.startswith("---")
    )
    preview = "\n".join(diff_lines[:max_lines])
    if len(diff_lines) > max_lines:
        preview += f"\n... (共 {len(diff_lines)} 行变更，已展示前 {max_lines} 行)"
    return preview, changed_chars


def evaluate_diff_with_ai_or_rules(
    source: dict[str, Any],
    diff_preview: str,
    gemini: GeminiService,
) -> tuple[dict[str, str], str]:
    system_instruction = (
        "你是一名精通德国居留法 §16a 职业培训签证、TVAöD/TVA-L 医院集体薪资协议及生物医学工程（BME）留德 DIY 规划的资深政策分析师。"
        "请阅读网页文本的 unified diff，仅输出合法 JSON。"
    )
    prompt = f"""
监控源：{source['zh_name']} ({source['url']})
核心关注指标：{source['focus_metric']}
申请者背景与红线：国内生物医学工程（BME）本科在读，18个月后毕业申请德国企业/大学医院双元制（Ausbildung），
必须满足首年税前月薪 >= {REDLINE_BRUTTO_EUR} 欧元（或净收入 >= {REDLINE_NETTO_EUR}–{REDLINE_NETTO_UPPER_EUR} 欧元）以免冻结自保金，总启动预算 3-4 万人民币。

检测到的网页文本 Diff 如下：
```diff
{diff_preview[:3500]}
```

请严格按以下 JSON Schema 输出（所有说明字段使用简体中文）：
{{
  "risk_level": "high 或 medium 或 low",
  "zh_title": "28字以内的中文变更标题",
  "zh_change_summary": "90字以内的实质变更内容中文翻译与关键数值提炼",
  "bme_impact_assessment": "100字以内：评估该变动对 BME 本科生 DIY 申请双元制及 1,048€ 免自保金红线的具体影响",
  "action_required": "50字以内的具体应对行动建议"
}}
""".strip()

    parsed, ai_status = gemini.generate_json(prompt=prompt, system_instruction=system_instruction)
    if isinstance(parsed, dict) and parsed.get("zh_title"):
        risk = str(parsed.get("risk_level", "medium")).lower()
        if risk not in {"high", "medium", "low"}:
            risk = "medium"
        return (
            {
                "risk_level": risk,
                "zh_title": str(parsed.get("zh_title", "")).strip(),
                "zh_change_summary": str(parsed.get("zh_change_summary", "")).strip(),
                "bme_impact_assessment": str(parsed.get("bme_impact_assessment", "")).strip(),
                "action_required": str(parsed.get("action_required", "")).strip(),
            },
            ai_status,
        )

    lower_diff = diff_preview.lower()
    high_risk_terms = ("sperrkonto", "lebensunterhalt", "1.048", "1048", "b2", "sprachnachweis", "16a")
    hit_high = any(term in lower_diff for term in high_risk_terms)
    risk_level = (
        "high"
        if ("sperrkonto" in lower_diff or "lebensunterhalt" in lower_diff)
        else ("medium" if hit_high else "low")
    )
    return (
        {
            "risk_level": risk_level,
            "zh_title": f"检测到「{source['zh_name']}」官方源实质内容更新",
            "zh_change_summary": "快照哈希与行级比对器捕获到官方条文或薪资数字发生实质变动，已自动存入多版本历史档案馆。",
            "bme_impact_assessment": f"请核对红绿 Diff 中是否涉及 §16a 免自保金线（≥ {REDLINE_BRUTTO_EUR} € 税前）、TVAöD/TVA-L 首年津贴或递签清单调整。",
            "action_required": "前往「政策历史档案」对比前后快照，或复制 Diff 交由 Gemini 参谋深度解读。",
        },
        ai_status,
    )


def _read_json(path: Path, default: dict[str, Any]) -> dict[str, Any]:
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    return default


def run_policy_watcher(dry_run: bool = False, skip_ai: bool = False) -> dict[str, Any]:
    """
    执行 v2.0 政策与薪资自动监控：
    1. 若官方文件库或历史档案馆尚未构建，先自动构建 8 大核心文件与历史档案基线；
    2. 对 `auto_live` 信源执行无损编码抓取与 WAF 反爬挑战页熔断；
    3. 对 `curated_waf_shielded` 信源保护其权威归档快照不被脏数据覆盖；
    4. 一旦检测到真实实质更新，自动写入 `public/archive/policies/<source_id>/<YYYY-MM-DD>.json` 并同步 `index.json` 与 `policy_updates.json`。
    """
    if not DOCS_INDEX_JSON_PATH.exists() or not ARCHIVE_INDEX_JSON_PATH.exists():
        build_all_documents_and_archives(dry_run=dry_run)

    gemini = GeminiService(skip_ai=skip_ai)
    archive_index = _read_json(ARCHIVE_INDEX_JSON_PATH, {"meta": {}, "sources": [], "events": []})
    existing_policy = _read_json(POLICY_JSON_PATH, {"meta": {}, "sources": [], "updates": []})

    archive_sources_map = {s["id"]: s for s in archive_index.get("sources", []) if isinstance(s, dict) and "id" in s}
    existing_events: list[dict[str, Any]] = list(archive_index.get("events", existing_policy.get("updates", [])))

    now_iso = utc_now_iso()
    today_ymd = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    if dry_run:
        print(f"[watch_policies] --dry-run 模式：共配置 {len(POLICY_WATCH_SOURCES)} 个监控源，跳过外部网络请求。")
        return {
            "checked": len(POLICY_WATCH_SOURCES),
            "changed": 0,
            "waf_shielded": sum(1 for s in POLICY_WATCH_SOURCES if s.get("fetch_mode") != "auto_live"),
            "unreachable": 0,
            "new_updates": [],
            "gemini_status": gemini.status_summary(),
        }

    SNAPSHOTS_DIR.mkdir(parents=True, exist_ok=True)
    manifest = _read_json(SNAPSHOT_MANIFEST_PATH, {"sources": {}})
    manifest.setdefault("sources", {})

    updated_sources: list[dict[str, Any]] = []
    new_updates: list[dict[str, Any]] = []
    unreachable_count = 0
    waf_shielded_count = 0

    for src in POLICY_WATCH_SOURCES:
        src_id = src["id"]
        fetch_mode = src.get("fetch_mode", "auto_live")
        arch_src = archive_sources_map.get(src_id, {})
        version_count = int(arch_src.get("version_count", 1))

        if fetch_mode != "auto_live":
            waf_shielded_count += 1
            updated_sources.append(
                {
                    "id": src_id,
                    "doc_id": src.get("doc_id", src_id),
                    "category": src.get("category", "visa_16a"),
                    "zh_name": src["zh_name"],
                    "de_name": src["de_name"],
                    "url": src.get("portal_url", src["url"]),
                    "watch_url": src["url"],
                    "focus_metric": src["focus_metric"],
                    "fetch_mode": fetch_mode,
                    "last_checked_at": now_iso,
                    "last_status": "curated_waf_shielded",
                    "content_hash": arch_src.get("latest_hash", "curated"),
                    "version_count": version_count,
                }
            )
            continue

        live_snap_file = SNAPSHOTS_DIR / f"{src_id}_live.txt"
        urls_to_fetch = [src["url"]]
        if src.get("secondary_watch_url"):
            urls_to_fetch.append(src["secondary_watch_url"])

        print(f"[watch_policies] 正在实时核查公开源: {src['zh_name']} ...")
        combined_chunks: list[str] = []
        fetch_failed = False
        hit_waf = False

        for target_u in urls_to_fetch:
            try:
                raw_html, status_flag = fetch_url_clean(target_u, timeout=20)
                if status_flag == "waf_blocked":
                    hit_waf = True
                    break
                cleaned = extract_clean_text(raw_html)
                if len(cleaned) < 80:
                    raise ValueError("提取正文过短")
                combined_chunks.append(cleaned)
            except Exception as exc:
                print(f"[watch_policies] 警告：{src_id} 请求异常 ({exc})，保留上次有效档案。")
                fetch_failed = True
                break

        if hit_waf:
            waf_shielded_count += 1
            print(f"[watch_policies] {src_id} 检测到门户反爬挑战页（WAF），已自动熔断拦截，保护历史快照不被污染。")
            updated_sources.append(
                {
                    "id": src_id,
                    "doc_id": src.get("doc_id", src_id),
                    "category": src.get("category", "visa_16a"),
                    "zh_name": src["zh_name"],
                    "de_name": src["de_name"],
                    "url": src.get("portal_url", src["url"]),
                    "watch_url": src["url"],
                    "focus_metric": src["focus_metric"],
                    "fetch_mode": fetch_mode,
                    "last_checked_at": now_iso,
                    "last_status": "waf_protected",
                    "content_hash": arch_src.get("latest_hash", "protected"),
                    "version_count": version_count,
                }
            )
            continue

        if fetch_failed or not combined_chunks:
            unreachable_count += 1
            updated_sources.append(
                {
                    "id": src_id,
                    "doc_id": src.get("doc_id", src_id),
                    "category": src.get("category", "visa_16a"),
                    "zh_name": src["zh_name"],
                    "de_name": src["de_name"],
                    "url": src.get("portal_url", src["url"]),
                    "watch_url": src["url"],
                    "focus_metric": src["focus_metric"],
                    "fetch_mode": fetch_mode,
                    "last_checked_at": now_iso,
                    "last_status": "unreachable",
                    "content_hash": arch_src.get("latest_hash", "cached"),
                    "version_count": version_count,
                }
            )
            continue

        clean_live_text = "\n\n---\n\n".join(combined_chunks)
        new_hash = compute_sha256(clean_live_text)

        if not live_snap_file.exists():
            live_snap_file.write_text(clean_live_text, encoding="utf-8")
            manifest["sources"][src_id] = {"hash": new_hash[:16], "updated_at": now_iso}
            updated_sources.append(
                {
                    "id": src_id,
                    "doc_id": src.get("doc_id", src_id),
                    "category": src.get("category", "visa_16a"),
                    "zh_name": src["zh_name"],
                    "de_name": src["de_name"],
                    "url": src.get("portal_url", src["url"]),
                    "watch_url": src["url"],
                    "focus_metric": src["focus_metric"],
                    "fetch_mode": fetch_mode,
                    "last_checked_at": now_iso,
                    "last_status": "verified_clean",
                    "content_hash": new_hash[:16],
                    "version_count": version_count,
                }
            )
            print(f"[watch_policies] {src_id}: 实时网页无损编码基线已锁定 (hash={new_hash[:12]})。")
            continue

        old_live_text = live_snap_file.read_text(encoding="utf-8")
        old_hash = compute_sha256(old_live_text)

        if new_hash == old_hash:
            updated_sources.append(
                {
                    "id": src_id,
                    "doc_id": src.get("doc_id", src_id),
                    "category": src.get("category", "visa_16a"),
                    "zh_name": src["zh_name"],
                    "de_name": src["de_name"],
                    "url": src.get("portal_url", src["url"]),
                    "watch_url": src["url"],
                    "focus_metric": src["focus_metric"],
                    "fetch_mode": fetch_mode,
                    "last_checked_at": now_iso,
                    "last_status": "unchanged",
                    "content_hash": new_hash[:16],
                    "version_count": version_count,
                }
            )
            print(f"[watch_policies] {src_id}: 哈希完全一致，无变动。")
            continue

        diff_preview, changed_chars = build_unified_diff(old_live_text, clean_live_text)
        min_chars = int(src.get("min_diff_chars", 50))
        if changed_chars < min_chars:
            live_snap_file.write_text(clean_live_text, encoding="utf-8")
            manifest["sources"][src_id] = {"hash": new_hash[:16], "updated_at": now_iso}
            updated_sources.append(
                {
                    "id": src_id,
                    "doc_id": src.get("doc_id", src_id),
                    "category": src.get("category", "visa_16a"),
                    "zh_name": src["zh_name"],
                    "de_name": src["de_name"],
                    "url": src.get("portal_url", src["url"]),
                    "watch_url": src["url"],
                    "focus_metric": src["focus_metric"],
                    "fetch_mode": fetch_mode,
                    "last_checked_at": now_iso,
                    "last_status": "unchanged",
                    "content_hash": new_hash[:16],
                    "version_count": version_count,
                }
            )
            print(f"[watch_policies] {src_id}: 仅 {changed_chars} 字符微小噪声 (<{min_chars})，已静默刷新基线。")
            continue

        print(f"[watch_policies] {src_id}: 捕获实质变更 ({changed_chars} 字符)，正在写入历史档案馆...")
        eval_result, ai_status = evaluate_diff_with_ai_or_rules(src, diff_preview, gemini)

        # 永久归档新快照至 `public/archive/policies/<src_id>/<YYYY-MM-DD>.json`
        src_arch_dir = ARCHIVE_POLICIES_DIR / src_id
        src_arch_dir.mkdir(parents=True, exist_ok=True)
        archive_date_key = today_ymd
        if (src_arch_dir / f"{archive_date_key}.json").exists():
            archive_date_key = datetime.now(timezone.utc).strftime("%Y-%m-%d-%H%M")

        prev_date = arch_src.get("latest_date")
        snapshot_record = {
            "source_id": src_id,
            "source_name": src["zh_name"],
            "source_de_name": src["de_name"],
            "official_url": src.get("portal_url", src["url"]),
            "statutory_url": src["url"],
            "date": archive_date_key,
            "version_label": f"{today_ymd} 自动巡检实质变更快照",
            "risk_level": eval_result["risk_level"],
            "content_hash": new_hash[:16],
            "previous_date": prev_date,
            "summary_zh": eval_result["zh_change_summary"],
            "bme_impact_zh": eval_result["bme_impact_assessment"],
            "raw_text": clean_live_text[:15000],
            "diff_from_previous": build_structured_line_diff(old_live_text[:15000], clean_live_text[:15000]),
            "unified_diff": diff_preview,
        }
        (src_arch_dir / f"{archive_date_key}.json").write_text(
            json.dumps(snapshot_record, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

        if arch_src:
            arch_src.setdefault("versions", []).append(
                {
                    "date": archive_date_key,
                    "version_label": snapshot_record["version_label"],
                    "risk_level": eval_result["risk_level"],
                    "content_hash": new_hash[:16],
                    "summary_zh": eval_result["zh_change_summary"],
                    "snapshot_path": f"archive/policies/{src_id}/{archive_date_key}.json",
                }
            )
            arch_src["version_count"] = len(arch_src["versions"])
            arch_src["latest_date"] = archive_date_key
            arch_src["latest_hash"] = new_hash[:16]
            version_count = arch_src["version_count"]

        update_entry = {
            "id": f"POL-DIFF-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}-{src_id}",
            "source_id": src_id,
            "doc_id": src.get("doc_id", src_id),
            "source_name": src["zh_name"],
            "source_url": src.get("portal_url", src["url"]),
            "detected_at": now_iso,
            "date": today_ymd,
            "previous_date": prev_date,
            "risk_level": eval_result["risk_level"],
            "data_origin": "live_diff",
            "ai_status": ai_status,
            "zh_title": eval_result["zh_title"],
            "zh_change_summary": eval_result["zh_change_summary"],
            "bme_impact_assessment": eval_result["bme_impact_assessment"],
            "action_required": eval_result["action_required"],
            "diff_preview": diff_preview,
        }
        new_updates.append(update_entry)
        live_snap_file.write_text(clean_live_text, encoding="utf-8")
        manifest["sources"][src_id] = {"hash": new_hash[:16], "updated_at": now_iso}
        updated_sources.append(
            {
                "id": src_id,
                "doc_id": src.get("doc_id", src_id),
                "category": src.get("category", "visa_16a"),
                "zh_name": src["zh_name"],
                "de_name": src["de_name"],
                "url": src.get("portal_url", src["url"]),
                "watch_url": src["url"],
                "focus_metric": src["focus_metric"],
                "fetch_mode": fetch_mode,
                "last_checked_at": now_iso,
                "last_status": "changed",
                "content_hash": new_hash[:16],
                "version_count": version_count,
            }
        )

    merged_events = new_updates + existing_events
    has_live_changes = len(new_updates) > 0

    archive_index["meta"] = {
        "version": "2.0.0",
        "updated_at": now_iso,
        "total_sources": len(archive_index.get("sources", [])),
        "total_snapshots": sum(int(s.get("version_count", 0)) for s in archive_index.get("sources", [])),
        "total_change_events": len(merged_events),
    }
    archive_index["events"] = merged_events[:100]
    ARCHIVE_INDEX_JSON_PATH.write_text(
        json.dumps(archive_index, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    policy_output = {
        "meta": {
            "last_checked_at": now_iso,
            "overall_status": "changed" if has_live_changes else "normal",
            "overall_status_label": (
                f"检测到 {len(new_updates)} 项官方政策/薪资新修订 · 已存入历史档案馆"
                if has_live_changes
                else "8 大核心官方信源监控正常 · §16a 免自保金红线 ≥ 1,048 € 税前"
            ),
            "redline_brutto_eur": REDLINE_BRUTTO_EUR,
            "redline_netto_eur": REDLINE_NETTO_EUR,
            "redline_netto_upper_eur": REDLINE_NETTO_UPPER_EUR,
            "budget_rmb_range": BUDGET_RMB_RANGE,
            "data_mode": "verified_multi_version_archive",
        },
        "sources": updated_sources,
        "updates": merged_events[:60],
    }
    POLICY_JSON_PATH.write_text(json.dumps(policy_output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    manifest["updated_at"] = now_iso
    SNAPSHOT_MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    return {
        "checked": len(POLICY_WATCH_SOURCES),
        "changed": len(new_updates),
        "waf_shielded": waf_shielded_count,
        "unreachable": unreachable_count,
        "new_updates": new_updates,
        "gemini_status": gemini.status_summary(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="v2.0 留德 §16a 政策与集体薪资监控及多版本归档引擎")
    parser.add_argument("--dry-run", action="store_true", help="本地干跑校验模式")
    parser.add_argument("--skip-ai", action="store_true", help="跳过 Gemini API 调用，使用规则引擎")
    parser.add_argument("--rebuild-docs", action="store_true", help="强制重新编译 8 大官方文件库与历史基线")
    args = parser.parse_args()
    if args.rebuild_docs:
        build_all_documents_and_archives(dry_run=args.dry_run)
    res = run_policy_watcher(dry_run=args.dry_run, skip_ai=args.skip_ai)
    print(f"[watch_policies] 完成: {json.dumps(res, ensure_ascii=False, default=str)}")


if __name__ == "__main__":
    main()
