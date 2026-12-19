from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from config import (  # noqa: E402
    ARCHIVE_INDEX_JSON_PATH,
    BRIEFING_MD_PATH,
    BUDGET_ALLOCATION_RMB,
    BUDGET_RMB_RANGE,
    DOCS_INDEX_JSON_PATH,
    JOBS_JSON_PATH,
    LLMS_TXT_PATH,
    POLICY_JSON_PATH,
    REDLINE_BRUTTO_EUR,
    REDLINE_NETTO_EUR,
    REDLINE_NETTO_UPPER_EUR,
    RESOURCES_JSON_PATH,
)


def _read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


DEFAULT_SITE_URL = "https://crazy486.github.io/Ausbildung-BME-Intel-Hub"


def resolve_public_base_url() -> str:
    explicit = os.getenv("PUBLIC_SITE_URL", "").strip().rstrip("/")
    if explicit:
        return explicit

    repo_slug = os.getenv("GITHUB_REPOSITORY", "").strip()
    if "/" in repo_slug:
        owner, repo = repo_slug.split("/", 1)
        if repo.lower() == f"{owner.lower()}.github.io":
            return f"https://{owner}.github.io"
        return f"https://{owner}.github.io/{repo}"
    return DEFAULT_SITE_URL


def build_briefing_markdown(
    policy_data: dict[str, Any],
    jobs_data: dict[str, Any],
    docs_index: dict[str, Any],
) -> str:
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    jobs_meta = jobs_data.get("meta", {})
    policy_meta = policy_data.get("meta", {})
    all_jobs: list[dict[str, Any]] = [
        j for j in jobs_data.get("jobs", []) if j.get("status", "active") == "active"
    ]
    updates: list[dict[str, Any]] = list(policy_data.get("updates", []))
    docs_list: list[dict[str, Any]] = list(docs_index.get("documents", []))

    active_count = int(jobs_meta.get("active_count", len(all_jobs)))
    new_7d = int(jobs_meta.get("new_last_7d_count", 0))
    stated_count = int(jobs_meta.get("stated_salary_count", 0))
    dorm_count = int(jobs_meta.get("dorm_count", 0))

    top_jobs = [j for j in all_jobs if j.get("redline_status") != "below_redline"][:12]

    lines: list[str] = [
        "# Ausbildung-BME-Hub v2.0 · 留德双元制（BME）一手情报周报",
        "",
        f"> **编译时间**：{now_str}",
        f"> **岗位池规模**：全德有效实抓岗位 **{active_count} 条**（近 7 日新增 **{new_7d} 条** · 原文实标津贴 **{stated_count} 条** · 提供员工宿舍 **{dorm_count} 条** · 0 假数据）",
        f"> **元文件库状态**：已站内归档 **{len(docs_list)} 份**官方一手源文件（含存档 PDF 与双语红绿 Diff）",
        "> **申请人画像**：国内生物医学工程（BME）本科在读 · 18 个月毕业倒计时 · 零中介纯 DIY 申请企业/公立医院双元制（Ausbildung）",
        "",
        "---",
        "",
        "## 一、 核心风控红线与极限现金流底仓核查",
        "",
        f"- **§16a 免自保金月薪红线**：首年税前 **≥ {REDLINE_BRUTTO_EUR:,} € / 月**（参考净收入 **≥ {REDLINE_NETTO_EUR}–{REDLINE_NETTO_UPPER_EUR} € / 月**），达标免开冻结自保金账户（Sperrkonto）。",
        "- **公立集体薪资最新实盘**：市政医院 `TVAöD-BBiG` 首年 **1,368.26 €**（护理 **1,490.69 €**）；州立大学医院 `TVA-L Gesundheit` 首年 **1,340.74 €**（2027 年 3 月起自动升至 **1,400.74 €**）。",
        f"- **DIY 启动总预算封顶（{BUDGET_RMB_RANGE}）**：",
    ]

    for b in BUDGET_ALLOCATION_RMB:
        lines.append(f"  - **{b['label']}**：`{b['range_rmb']}`（{b['note']}）")

    lines.extend(
        [
            "- **18 个月节奏与实习纪律**：第 10 月末考出 **B1** 抢跑秋招网申 → 第 14 月末拿下 **B2** 换正式合同；寒暑假仅安排 2–4 周短期见习（`Schnupperpraktikum`），绝不因长实习打断每日 3 小时德语投入。",
            f"- **政策监控状态**：{policy_meta.get('overall_status_label', '监控正常')}",
            "",
            "---",
            "",
            "## 二、 官方文件库与政策历史重点修订归档",
            "",
        ]
    )

    if not updates:
        lines.append("- 各官方监控信源保持稳定，无新增异常变动。")
        lines.append("")
    else:
        for idx, upd in enumerate(updates[:5], start=1):
            risk = str(upd.get("risk_level", "low")).upper()
            lines.extend(
                [
                    f"### {idx}. [{risk}] {upd.get('zh_title', '')}",
                    f"- **监控源**：{upd.get('source_name', '')}（归档节点：`{upd.get('date', str(upd.get('detected_at', ''))[:10])}`）",
                    f"- **核心变动**：{upd.get('zh_change_summary', '')}",
                    f"- **对 BME 申请人的影响**：{upd.get('bme_impact_assessment', '')}",
                    "",
                ]
            )

    lines.extend(
        [
            "---",
            "",
            "## 三、 本期高梯度 BME 双元制真实岗位精选（Top 12）",
            "",
            "| 评分 | 赛道 | 岗位（德 / 中） | 雇主（德 / 中） & 区位 | 首年税前 & 来源区分 | §16a 安全垫 & 福利 |",
            "| :--- | :--- | :--- | :--- | :--- | :--- |",
        ]
    )

    for job in top_jobs:
        score = f"**{job.get('bme_match_score', '-')}/10**"
        cat = f"`{job.get('category', '')}`"
        title_cell = f"[{job.get('title_de', '')}]({job.get('url', '#')})<br/>{job.get('title_zh', '')}"
        emp_cell = (
            f"**{job.get('employer', '')}**<br/>{job.get('employer_zh', '')}<br/>"
            f"📍 {job.get('location_de', '')}（{job.get('location_zh', '')}）"
        )
        y1 = job.get("y1_brutto_eur")
        src_lbl = job.get("salary_source_label", "")
        sal_cell = f"**{y1:,} €**<br/>`{src_lbl}`" if isinstance(y1, int) else f"待核实<br/>`{src_lbl}`"
        margin = job.get("redline_margin_eur")
        margin_str = f"🟢 +{margin} €" if isinstance(margin, int) and margin >= 0 else ("🔴 低于红线" if isinstance(margin, int) else "🟡 需确认")
        perks = " · ".join(job.get("perk_tags", [])[:2])
        perk_cell = f"{margin_str}" + (f"<br/>{perks}" if perks else "")
        lines.append(f"| {score} | {cat} | {title_cell} | {emp_cell} | {sal_cell} | {perk_cell} |")

    lines.extend(
        [
            "",
            "---",
            "",
            "## 四、 中长期留德与跨国衔接备忘",
            "",
            "1. **永居与入籍**：3 年极速入籍已于 2025.10 废除，现行统一为 **5 年常规入籍**（`3 年 §16a 学徒 + 2 年 §18a 全职工作 = 5 年`），且毕业持 `§18a` 满 **2 年**即可先拿 `§18c` 德国永居（注意中国不承认双重国籍）。",
            "2. **伴侣团聚**：学徒期伴侣建议走独立签证；毕业换发 `§18a` 后配偶团聚**免德语 A1、零等待期、享无限制工作权与免费公立家庭医保**。",
            "3. **新西兰备选**：赴德期间保持英语不退化，27–28 岁若持德国护照可免配额申请新西兰 WHV，MTR/MTL/ATA/护理均位列新西兰 Green List Tier 1。",
            "",
        ]
    )
    return "\n".join(lines)


def build_llms_txt(
    base_url: str,
    resources_data: dict[str, Any],
    jobs_data: dict[str, Any],
    docs_index: dict[str, Any],
    archive_index: dict[str, Any],
) -> str:
    prefix = "." if base_url == "." else base_url
    res_count = resources_data.get("meta", {}).get("total_resources", 29)
    jobs_active = jobs_data.get("meta", {}).get("active_count", jobs_data.get("meta", {}).get("total_count", 0))
    docs_list = docs_index.get("documents", [])
    snap_total = archive_index.get("meta", {}).get("total_snapshots", 0)

    doc_lines = "\n".join(
        f"  - [{d['zh_title']}]({prefix}/docs/parsed/{d['id']}.json) | [存档原件 PDF]({prefix}/{d['archived_pdf_path']})"
        for d in docs_list
    )

    return f"""# Ausbildung-BME-Hub v2.0 (德国双元制生医工一手元文件与岗位情报中枢)

> 面向国内生物医学工程（Biomedical Engineering, BME）本科在读生的德国双元制职业培训（Ausbildung，免 APS 审核）纯 DIY 一手官方元文件站内阅读与 Diff 系统、多版本政策历史档案馆、全德双语岗位雷达与 AI Agent 联动工作台。

## 核心业务约束与风控红线 (Domain Rules)

- 目标路径：德国公立/大学医院医疗技术岗（MTR / MTL / OTA / ATA）、医械工业制造岗（Mechatroniker / Elektroniker für Geräte und Systeme）、临床护理保底岗（Pflegefachmann/-frau）；拒绝收费中介与低薪作坊。
- §16a 免自保金薪资红线：首年税前月薪 >= {REDLINE_BRUTTO_EUR} EUR（参考净收入 >= {REDLINE_NETTO_EUR}–{REDLINE_NETTO_UPPER_EUR} EUR），达标免开冻结自保金账户（Sperrkonto）。
- 极限启动资金锁死：{BUDGET_RMB_RANGE}（德语考证 8k-11k / 公证签证机票 6k-8k / 落地首月生存底仓 16k-21k RMB）。
- 18 个月备战节点：M10 考出德语 B1 抢秋招网申 -> M14 考出德语 B2 换正式合同 -> M15-18 办妥 BA 预批与 Auslandsportal 电子递签。

## Agent 可读静态情报接口 (Static Intelligence Endpoints)

- [最新结构化情报周报 (Markdown)]({prefix}/exports/latest_briefing.md): 汇总最新红线核查、政策修订要点与 Top 12 高梯度双语岗位，可直接导入 NotebookLM 或喂给 Gemini 订阅。
- [官方一手元文件库总索引 (JSON, 共 {len(docs_list)} 份核心文件)]({prefix}/docs/index.json):
{doc_lines}
- [多版本政策历史档案馆索引 (JSON, 共 {snap_total} 份历史快照)]({prefix}/archive/policies/index.json): 按 `archive/policies/<source_id>/<YYYY-MM-DD>.json` 存储每次政策/薪资变动的完整历史快照与逐行 Diff。
- [全德 BME 双元制真实岗位索引库 (JSON, 当前有效 {jobs_active} 条, 0 假数据)]({prefix}/data/jobs.json): 包含全字段德中双语职位/雇主/城市州邮编、实标薪资 vs 协议参考薪资、§16a 红线安全差额与四维梯度评分；完整岗位职责/要求/福利与德语招工全文按 `detail_shard` 存于 `{prefix}/data/jobs_details/shard_0.json` 至 `shard_f.json`。
- [六大官方一手 DIY 渠道门户目录 (JSON, 共 {res_count} 个权威入口)]({prefix}/data/resources.json): 与站内官方文件库双向关联。
"""


def run_export_agent_files(dry_run: bool = False) -> dict[str, Any]:
    policy_data = _read_json(POLICY_JSON_PATH)
    jobs_data = _read_json(JOBS_JSON_PATH)
    resources_data = _read_json(RESOURCES_JSON_PATH)
    docs_index = _read_json(DOCS_INDEX_JSON_PATH)
    archive_index = _read_json(ARCHIVE_INDEX_JSON_PATH)
    base_url = resolve_public_base_url()

    briefing_md = build_briefing_markdown(policy_data=policy_data, jobs_data=jobs_data, docs_index=docs_index)
    llms_txt = build_llms_txt(
        base_url=base_url,
        resources_data=resources_data,
        jobs_data=jobs_data,
        docs_index=docs_index,
        archive_index=archive_index,
    )

    if dry_run:
        print(
            f"[export_agent_files] --dry-run 模式：成功渲染 latest_briefing.md ({len(briefing_md)} chars) "
            f"与 llms.txt ({len(llms_txt)} chars)。"
        )
        return {"briefing_chars": len(briefing_md), "llms_chars": len(llms_txt), "written": False}

    BRIEFING_MD_PATH.parent.mkdir(parents=True, exist_ok=True)
    BRIEFING_MD_PATH.write_text(briefing_md, encoding="utf-8")
    LLMS_TXT_PATH.parent.mkdir(parents=True, exist_ok=True)
    LLMS_TXT_PATH.write_text(llms_txt, encoding="utf-8")
    print("[export_agent_files] 已生成最新 public/exports/latest_briefing.md 与 public/llms.txt")
    return {"briefing_chars": len(briefing_md), "llms_chars": len(llms_txt), "written": True}


def main() -> None:
    parser = argparse.ArgumentParser(description="生成 v2.0 latest_briefing.md 与 llms.txt Agent 协作索引")
    parser.add_argument("--dry-run", action="store_true", help="干跑校验模式")
    args = parser.parse_args()
    run_export_agent_files(dry_run=args.dry_run)


if __name__ == "__main__":
    main()
