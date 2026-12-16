from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from config import (  # noqa: E402
    BUDGET_RMB_RANGE,
    POLICY_JSON_PATH,
    POLICY_WATCH_SOURCES,
    REDLINE_BRUTTO_EUR,
    REDLINE_NETTO_EUR,
    SNAPSHOT_MANIFEST_PATH,
    SNAPSHOTS_DIR,
)
from gemini_client import GeminiService  # noqa: E402

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Ausbildung-BME-Hub-PolicyWatcher/1.0"
)

# 过滤网页中频繁变动的无实质意义噪声（时间戳、请求 ID、在线人数等）
DYNAMIC_NOISE_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\b\d{1,2}:\d{2}(:\d{2})?\s*(Uhr|UTC|GMT|CET|CEST)?\b", re.IGNORECASE),
    re.compile(r"csrf[_-]?token[^\s]*", re.IGNORECASE),
    re.compile(r"session[_-]?id[^\s]*", re.IGNORECASE),
)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def extract_clean_text(html: str) -> str:
    """
    使用 BeautifulSoup 提取正文纯文本，剥离导航栏、页头页脚、脚本样式、Cookie 横幅与动态时间戳。
    若极简测试环境下未安装 bs4，提供标准正则安全兜底。
    """
    try:
        from bs4 import BeautifulSoup  # type: ignore

        soup = BeautifulSoup(html, "html.parser")
        for tag in soup(["script", "style", "noscript", "nav", "header", "footer", "aside", "svg", "form", "iframe"]):
            tag.decompose()

        for noisy_selector in [
            "[role='navigation']",
            "[role='banner']",
            "[role='contentinfo']",
            ".cookie",
            "#cookie",
            ".breadcrumb",
            ".pagination",
        ]:
            for elem in soup.select(noisy_selector):
                elem.decompose()

        main_container = soup.find("main") or soup.find("article") or soup.body or soup
        raw_lines = main_container.get_text(separator="\n").splitlines()
    except ImportError:
        stripped = re.sub(r"<(script|style|nav|header|footer)[^>]*>[\s\S]*?</\1>", " ", html, flags=re.IGNORECASE)
        stripped = re.sub(r"<[^>]+>", "\n", stripped)
        raw_lines = stripped.splitlines()

    cleaned_lines: list[str] = []
    for line in raw_lines:
        normalized = re.sub(r"\s+", " ", line).strip()
        if len(normalized) < 3:
            continue
        for pattern in DYNAMIC_NOISE_PATTERNS:
            normalized = pattern.sub("", normalized).strip()
        if normalized:
            cleaned_lines.append(normalized)

    return "\n".join(cleaned_lines)


def compute_sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def build_unified_diff(old_text: str, new_text: str, max_lines: int = 40) -> tuple[str, int]:
    """返回 `(diff_preview_text, changed_char_count)`。"""
    old_lines = old_text.splitlines()
    new_lines = new_text.splitlines()
    diff_lines = list(
        difflib.unified_diff(
            old_lines,
            new_lines,
            fromfile="previous_snapshot",
            tofile="current_snapshot",
            lineterm="",
            n=1,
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
        preview += f"\n... (共 {len(diff_lines)} 行变更，已截断展示前 {max_lines} 行)"
    return preview, changed_chars


def evaluate_diff_with_ai_or_rules(
    source: dict[str, Any],
    diff_preview: str,
    gemini: GeminiService,
) -> tuple[dict[str, str], str]:
    """
    仅当检测到实质内容变更时调用 Gemini API 翻译并生成 BME / §16a 免自保金影响评估；
    若未配置 Key 或限流，优雅降级为关键词规则风险分级。
    """
    system_instruction = (
        "你是一名精通德国居留法 §16a 职业培训签证、TVAöD 医院集体薪资协议及生物医学工程（BME）留德 DIY 规划的资深政策分析师。"
        "请阅读网页文本的 unified diff，仅输出合法 JSON。"
    )
    prompt = f"""
监控源：{source['zh_name']} ({source['url']})
核心关注指标：{source['focus_metric']}
申请者背景与红线：国内生物医学工程（BME）本科在读，18个月后毕业申请德国企业/大学医院双元制（Ausbildung），
必须满足首年税前月薪 >= {REDLINE_BRUTTO_EUR} 欧元（或净收入 >= {REDLINE_NETTO_EUR} 欧元）以免冻结自保金，总启动预算 3-4 万人民币。

检测到的网页文本 Diff 如下：
```diff
{diff_preview[:3500]}
```

请严格按以下 JSON Schema 输出（所有说明字段使用简体中文）：
{{
  "risk_level": "high 或 medium 或 low（若涉及免自保金金额上调、语言等级门槛提高或签证暂停则为 high；涉及递签流程/TVAöD调薪为 medium；普通措辞微调为 low）",
  "zh_title": "28字以内的中文变更标题",
  "zh_change_summary": "80字以内的实质变更内容中文翻译与摘要",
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

    # 规则引擎优雅降级
    lower_diff = diff_preview.lower()
    high_risk_terms = ("sperrkonto", "lebensunterhalt", "euro", "€", "1.0", "1.1", "b2", "sprachnachweis", "16a")
    hit_high = any(term in lower_diff for term in high_risk_terms)
    risk_level = "high" if ("sperrkonto" in lower_diff or "lebensunterhalt" in lower_diff) else (
        "medium" if hit_high else "low"
    )
    return (
        {
            "risk_level": risk_level,
            "zh_title": f"检测到「{source['zh_name']}」页面正文更新（规则引擎摘要）",
            "zh_change_summary": "系统通过快照哈希与 difflib 检测到官方页面正文发生实质文本变更（当前未启用 Gemini 或处于降级模式，请展开下方 Diff 原文核查关键数字）。",
            "bme_impact_assessment": f"请重点核查 Diff 中是否涉及 §16a 免自保金标准（当前基线 {REDLINE_BRUTTO_EUR} € 税前 / {REDLINE_NETTO_EUR} € 净收入）、B1/B2 语言证书要求或 TVAöD 学徒首年津贴金额。",
            "action_required": "点击来源直达链接比对官方原文，或将下方 Diff 片段复制至 Gemini 网页版进行深度解读。",
        },
        ai_status,
    )


def load_existing_policy_data() -> dict[str, Any]:
    if POLICY_JSON_PATH.exists():
        try:
            return json.loads(POLICY_JSON_PATH.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    return {"meta": {}, "sources": [], "updates": []}


def run_policy_watcher(dry_run: bool = False, skip_ai: bool = False) -> dict[str, Any]:
    """
    执行政策与薪资网页变动监控。
    返回摘要字典：`{"checked": int, "changed": int, "new_updates": list, "unreachable": int}`。
    """
    gemini = GeminiService(skip_ai=skip_ai)
    existing_data = load_existing_policy_data()
    existing_updates: list[dict[str, Any]] = list(existing_data.get("updates", []))
    existing_sources_map: dict[str, dict[str, Any]] = {
        s["id"]: s for s in existing_data.get("sources", []) if isinstance(s, dict) and "id" in s
    }

    SNAPSHOTS_DIR.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, Any] = {"sources": {}}
    if SNAPSHOT_MANIFEST_PATH.exists():
        try:
            manifest = json.loads(SNAPSHOT_MANIFEST_PATH.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            manifest = {"sources": {}}
    manifest.setdefault("sources", {})

    now_iso = utc_now_iso()
    updated_sources: list[dict[str, Any]] = []
    new_updates: list[dict[str, Any]] = []
    unreachable_count = 0

    if dry_run:
        print("[watch_policies] --dry-run 模式：跳过外部网页网络请求，验证本地快照与 JSON 结构完整性。")
        for src in POLICY_WATCH_SOURCES:
            prev = existing_sources_map.get(src["id"], {})
            updated_sources.append(
                {
                    "id": src["id"],
                    "zh_name": src["zh_name"],
                    "de_name": src["de_name"],
                    "url": src["url"],
                    "focus_metric": src["focus_metric"],
                    "last_checked_at": prev.get("last_checked_at", now_iso),
                    "last_status": prev.get("last_status", "dry_run_ok"),
                    "content_hash": prev.get("content_hash", "dry-run-baseline"),
                }
            )
        return {
            "checked": len(POLICY_WATCH_SOURCES),
            "changed": 0,
            "new_updates": [],
            "unreachable": 0,
            "gemini_status": gemini.status_summary(),
        }

    def _fetch_html_text(target_url: str) -> str:
        try:
            import requests  # type: ignore

            r = requests.get(target_url, headers={"User-Agent": USER_AGENT}, timeout=20)
            r.raise_for_status()
            return r.text
        except ImportError:
            import urllib.request

            req = urllib.request.Request(target_url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=20) as resp:
                return resp.read().decode("utf-8", errors="ignore")

    for src in POLICY_WATCH_SOURCES:
        src_id = src["id"]
        snapshot_file = SNAPSHOTS_DIR / f"{src_id}.txt"
        prev_source_entry = existing_sources_map.get(src_id, {})

        print(f"[watch_policies] 正在核查: {src['zh_name']} ({src['url']}) ...")
        try:
            html_body = _fetch_html_text(src["url"])
            clean_text = extract_clean_text(html_body)
            if len(clean_text) < 80:
                raise ValueError("提取到的正文长度过短，疑似动态拦截页")
            new_hash = compute_sha256(clean_text)
        except Exception as exc:
            unreachable_count += 1
            print(f"[watch_policies] 警告：{src_id} 暂时无法访问或超时 ({exc})，保留上次快照状态。")
            updated_sources.append(
                {
                    "id": src_id,
                    "zh_name": src["zh_name"],
                    "de_name": src["de_name"],
                    "url": src["url"],
                    "focus_metric": src["focus_metric"],
                    "last_checked_at": now_iso,
                    "last_status": "unreachable",
                    "content_hash": prev_source_entry.get("content_hash", "unknown"),
                }
            )
            continue

        if not snapshot_file.exists():
            # 首次建立本地真实网页快照基线（不消耗 Gemini Token，避免初始化假阳性）
            snapshot_file.write_text(clean_text, encoding="utf-8")
            manifest["sources"][src_id] = {"hash": new_hash, "updated_at": now_iso}
            updated_sources.append(
                {
                    "id": src_id,
                    "zh_name": src["zh_name"],
                    "de_name": src["de_name"],
                    "url": src["url"],
                    "focus_metric": src["focus_metric"],
                    "last_checked_at": now_iso,
                    "last_status": "baseline_created",
                    "content_hash": new_hash[:16],
                }
            )
            print(f"[watch_policies] {src_id}: 首次建立纯文本快照基线 (hash={new_hash[:12]})。")
            continue

        old_text = snapshot_file.read_text(encoding="utf-8")
        old_hash = compute_sha256(old_text)

        if new_hash == old_hash:
            updated_sources.append(
                {
                    "id": src_id,
                    "zh_name": src["zh_name"],
                    "de_name": src["de_name"],
                    "url": src["url"],
                    "focus_metric": src["focus_metric"],
                    "last_checked_at": now_iso,
                    "last_status": "unchanged",
                    "content_hash": new_hash[:16],
                }
            )
            print(f"[watch_policies] {src_id}: 哈希一致，无变动。")
            continue

        diff_preview, changed_chars = build_unified_diff(old_text, new_text=clean_text)
        min_chars = int(src.get("min_diff_chars", 50))
        if changed_chars < min_chars:
            # 微小噪声变动，更新快照但不触发 AI 告警
            snapshot_file.write_text(clean_text, encoding="utf-8")
            manifest["sources"][src_id] = {"hash": new_hash, "updated_at": now_iso}
            updated_sources.append(
                {
                    "id": src_id,
                    "zh_name": src["zh_name"],
                    "de_name": src["de_name"],
                    "url": src["url"],
                    "focus_metric": src["focus_metric"],
                    "last_checked_at": now_iso,
                    "last_status": "unchanged",
                    "content_hash": new_hash[:16],
                }
            )
            print(f"[watch_policies] {src_id}: 仅 {changed_chars} 字符微调 (<{min_chars})，作为轻微排版噪声忽略。")
            continue

        print(f"[watch_policies] {src_id}: 检测到实质内容变更 ({changed_chars} 字符)，正在生成影响评估...")
        eval_result, ai_status = evaluate_diff_with_ai_or_rules(src, diff_preview, gemini)
        update_entry = {
            "id": f"POL-DIFF-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}-{src_id}",
            "source_id": src_id,
            "source_name": src["zh_name"],
            "source_url": src["url"],
            "detected_at": now_iso,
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
        snapshot_file.write_text(clean_text, encoding="utf-8")
        manifest["sources"][src_id] = {"hash": new_hash, "updated_at": now_iso}
        updated_sources.append(
            {
                "id": src_id,
                "zh_name": src["zh_name"],
                "de_name": src["de_name"],
                "url": src["url"],
                "focus_metric": src["focus_metric"],
                "last_checked_at": now_iso,
                "last_status": "changed",
                "content_hash": new_hash[:16],
            }
        )

    merged_updates = new_updates + existing_updates
    has_live_changes = len(new_updates) > 0
    overall_status = "changed" if has_live_changes else "normal"
    overall_label = (
        f"检测到 {len(new_updates)} 项政策/薪资页面新变动 · 请核查"
        if has_live_changes
        else "正常 · §16a 免自保金基准未见突变"
    )

    has_any_live = any(u.get("data_origin") == "live_diff" for u in merged_updates) or any(
        s.get("last_status") in {"unchanged", "changed", "baseline_created"}
        and not str(s.get("content_hash", "")).startswith("baseline-")
        for s in updated_sources
    )

    output_payload = {
        "meta": {
            "last_checked_at": now_iso,
            "overall_status": overall_status,
            "overall_status_label": overall_label,
            "redline_brutto_eur": REDLINE_BRUTTO_EUR,
            "redline_netto_eur": REDLINE_NETTO_EUR,
            "budget_rmb_range": BUDGET_RMB_RANGE,
            "data_mode": "live_monitored" if has_any_live else "sample_baseline",
        },
        "sources": updated_sources,
        "updates": merged_updates[:50],
    }

    POLICY_JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
    POLICY_JSON_PATH.write_text(json.dumps(output_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    manifest["updated_at"] = now_iso
    SNAPSHOT_MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    return {
        "checked": len(POLICY_WATCH_SOURCES),
        "changed": len(new_updates),
        "new_updates": new_updates,
        "unreachable": unreachable_count,
        "gemini_status": gemini.status_summary(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="监控留德 §16a 签证政策与 TVAöD 薪资页面变动")
    parser.add_argument("--dry-run", action="store_true", help="本地干跑测试，不写入文件也不发起外部请求")
    parser.add_argument("--skip-ai", action="store_true", help="跳过 Gemini API 调用，使用本地规则降级")
    args = parser.parse_args()
    result = run_policy_watcher(dry_run=args.dry_run, skip_ai=args.skip_ai)
    print(f"[watch_policies] 完成: {json.dumps(result, ensure_ascii=False, default=str)}")


if __name__ == "__main__":
    main()
