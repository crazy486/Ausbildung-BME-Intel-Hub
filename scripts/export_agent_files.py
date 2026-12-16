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
    BRIEFING_MD_PATH,
    BUDGET_RMB_RANGE,
    JOBS_JSON_PATH,
    LLMS_TXT_PATH,
    POLICY_JSON_PATH,
    REDLINE_BRUTTO_EUR,
    REDLINE_NETTO_EUR,
    RESOURCES_JSON_PATH,
)


def _read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def resolve_public_base_url() -> str:
    """
    若在 GitHub Actions 中运行（存在 GITHUB_REPOSITORY = owner/repo），
    自动推导 GitHub Pages 公开访问根路径，方便 NotebookLM / 外部 Agent 直接引用绝对链接。
    """
    explicit = os.getenv("PUBLIC_SITE_URL", "").strip().rstrip("/")
    if explicit:
        return explicit

    repo_slug = os.getenv("GITHUB_REPOSITORY", "").strip()
    if "/" in repo_slug:
        owner, repo = repo_slug.split("/", 1)
        if repo.lower() == f"{owner.lower()}.github.io":
            return f"https://{owner}.github.io"
        return f"https://{owner}.github.io/{repo}"
    return "."


def build_briefing_markdown(
    policy_data: dict[str, Any],
    jobs_data: dict[str, Any],
) -> str:
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    jobs_meta = jobs_data.get("meta", {})
    policy_meta = policy_data.get("meta", {})
    all_jobs: list[dict[str, Any]] = list(jobs_data.get("jobs", []))
    updates: list[dict[str, Any]] = list(policy_data.get("updates", []))

    data_mode = jobs_meta.get("data_mode", "sample_baseline")
    live_count = int(jobs_meta.get("live_count", 0))
    sample_count = int(jobs_meta.get("sample_count", 0))

    # 优先选实抓高分岗位，不足则补充基准高分岗位
    sorted_jobs = sorted(
        [j for j in all_jobs if j.get("stipend_status") != "risk"],
        key=lambda j: (
            1 if j.get("data_origin") == "live" else 0,
            int(j.get("bme_match_score", 0)),
            1 if j.get("is_public_or_major") else 0,
        ),
        reverse=True,
    )
    top_jobs = sorted_jobs[:10]

    lines: list[str] = [
        "# Ausbildung-BME-Hub · 留德双元制（BME）最新情报周报",
        "",
        f"> **生成时间**：{now_str}",
        f"> **数据状态**：`{data_mode}`（BA 实抓岗位：{live_count} 条 · 基准示例岗位：{sample_count} 条）",
        "> **目标画像**：国内生物医学工程（BME）本科在读 · 18 个月毕业倒计时 · 纯 DIY 申请企业/公立大学医院双元制（Ausbildung）",
        "",
        "---",
        "",
        "## 一、 核心风控红线核查（§16a 免自保金 & 预算底线）",
        "",
        f"- **§16a 免自保金月薪红线**：首年税前 **≥ {REDLINE_BRUTTO_EUR:,} € / 月**（或税后净收入 **≥ {REDLINE_NETTO_EUR:,} € / 月**）。达标可凭培训合同免开立高额冻结自保金账户（Sperrkonto）。",
        f"- **DIY 启动总预算底线**：**{BUDGET_RMB_RANGE}**（覆盖德语考位、公证签证机票、首月合租房押金与生活备用金，拒绝付费中介）。",
        "- **18 个月备战关键节点**：**第 10 个月末**考出德语 B1（赶秋招网申窗口） → **第 14 个月末**考出德语 B2（换正式合同并走 Auslandsportal 线上递签）。",
        f"- **政策监控总状态**：**{policy_meta.get('overall_status_label', '正常')}**（最近检查：`{policy_meta.get('last_checked_at', now_str)}`）。",
        "",
        "---",
        "",
        "## 二、 最新政策与集体薪资动态",
        "",
    ]

    if not updates:
        lines.append("- 暂无新增政策异常变动，各监控源快照哈希保持稳定。")
        lines.append("")
    else:
        for idx, upd in enumerate(updates[:5], start=1):
            risk = str(upd.get("risk_level", "low")).upper()
            origin_tag = "实抓Diff" if upd.get("data_origin") == "live_diff" else "基线核验"
            lines.extend(
                [
                    f"### {idx}. [{risk} · {origin_tag}] {upd.get('zh_title', '')}",
                    f"- **来源**：{upd.get('source_name', '')} (`{str(upd.get('detected_at', ''))[:10]}`)",
                    f"- **变更摘要**：{upd.get('zh_change_summary', '')}",
                    f"- **对 BME 申请者的影响**：{upd.get('bme_impact_assessment', '')}",
                    f"- **建议行动**：{upd.get('action_required', '')}",
                    "",
                ]
            )

    lines.extend(
        [
            "---",
            "",
            "## 三、 本期高匹配 BME 双元制精选岗位（Top 10）",
            "",
            "| 来源 | 评分 | 类别 | 德语岗位 / 中文释义 | 雇主 & 城市 | 预估首年税前 | §16a 免自保金评估 |",
            "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
        ]
    )

    for job in top_jobs:
        origin_badge = "🟢实抓" if job.get("data_origin") == "live" else "📘示例"
        score = f"**{job.get('bme_match_score', '-')}/10**"
        cat = f"`{job.get('category', '其他')}`"
        title_cell = f"[{job.get('title_de', '')}]({job.get('url', '#')})<br/>{job.get('title_zh', '')}"
        emp_cell = f"**{job.get('employer', '')}** ({job.get('city', '')}, {job.get('state', '')})"
        est = job.get("estimated_brutto_eur")
        est_cell = f"~{est:,} €" if isinstance(est, (int, float)) else "待核实"
        status_icon = (
            "🟢 达标安全"
            if job.get("stipend_status") == "safe"
            else ("🟡 需面试确认" if job.get("stipend_status") == "verify" else "🔴 低于红线")
        )
        lines.append(f"| {origin_badge} | {score} | {cat} | {title_cell} | {emp_cell} | {est_cell} | {status_icon} |")

    lines.extend(
        [
            "",
            "---",
            "",
            "## 四、 本周行动与 Gemini 参谋协作建议",
            "",
            "1. **语言节奏**：使用 `DW Learn German` + `vhs-Lernportal (B1/B2 Beruf)` 推进每日德语输入，提前锁定歌德/telc/ÖSD 考位。",
            "2. **高胜率直投**：除联邦就业局新增岗位外，定期遍历 `VUD 37 家大学医院` 与 `BVMed / SPECTARIS` 医械企业官网 Karriere 通道。",
            "3. **Gemini 深度参谋**：可将本周报全文粘贴至 Gemini 订阅网页版或挂载至 NotebookLM，针对上方高分岗位生成定制化德语动机信（`Anschreiben`）与技术面试问答。",
            "",
        ]
    )

    return "\n".join(lines)


def build_llms_txt(base_url: str, resources_data: dict[str, Any], jobs_data: dict[str, Any]) -> str:
    prefix = "." if base_url == "." else base_url
    res_count = resources_data.get("meta", {}).get("total_resources", 29)
    jobs_total = jobs_data.get("meta", {}).get("total_count", 0)

    return f"""# Ausbildung-BME-Hub (德国双元制生医工个人情报中枢)

> 面向国内生物医学工程（Biomedical Engineering, BME）本科在读生的德国双元制职业培训（Ausbildung）零成本纯 DIY 申请情报导航、§16a 免自保金政策变动监控、联邦就业局对口岗位雷达与外部 AI Agent（Gemini / NotebookLM）协作中枢。

## 核心业务约束与风控基线 (Domain Rules)

- 目标路径：德国企业/公立大学医院双元制职业培训（Ausbildung），非 Duales Studium，零中介费纯 DIY。
- §16a 免自保金薪资红线：培训首年税前月薪 >= {REDLINE_BRUTTO_EUR} EUR（或净收入 >= {REDLINE_NETTO_EUR} EUR），免冻结 Sperrkonto 自保金。
- 启动资金底线：总预算控制在 {BUDGET_RMB_RANGE}。
- 18 个月时间轴：第 10 个月末达标德语 B1（秋招网申），第 14 个月末达标德语 B2（正式合同与签证）。
- 核心对口方向：公立/大学医院医疗技术岗（MTR / MTL / OTA / ATA，TVAöD 高津贴）、医械工业企业岗（Mechatroniker / Elektroniker für Geräte und Systeme / Industriemechaniker / Feinwerkmechaniker，限定 Medizintechnik 领域）、高津贴保底方向（Pflegefachmann/-frau）。

## Agent 可读静态情报接口 (Static Intelligence Endpoints)

- [最新结构化情报周报 (Markdown)]({prefix}/exports/latest_briefing.md): 汇总最新 §16a 签证与 TVAöD 薪资监控结论、本期高匹配 BME 双元制岗位清单及阶段行动建议，适合直接导入 NotebookLM 或喂给 Gemini Gem 做参谋复盘。
- [BME 双元制岗位雷达数据库 (JSON, 当前 {jobs_total} 条)]({prefix}/data/jobs.json): 对接德国联邦就业局 Jobsuche API (angebotsart=4) 并经 Gemini 清洗的结构化岗位列表，包含 `category`、`is_public_or_major`、`bme_match_score` (1-10)、`stipend_safety_note`、`zh_summary` 及 `data_origin` (`sample` / `live`)。
- [政策与集体薪资变动监控日志 (JSON)]({prefix}/data/policy_updates.json): 针对德国驻华使馆 §16a 页面、Make it in Germany、Öffentlicher-Dienst.Info (TVAöD) 及 BIBB 的网页快照哈希状态与中文影响评估时间线。
- [六大官方一手 DIY 渠道门户库 (JSON, 共 {res_count} 个入口)]({prefix}/data/resources.json): 权威官方签证/认证门户、薪资条例库、免费职位平台、VUD/BVMed/SPECTARIS 医械直投名录、免费德语课程及工会维权入口。
"""


def run_export_agent_files(dry_run: bool = False) -> dict[str, Any]:
    policy_data = _read_json(POLICY_JSON_PATH)
    jobs_data = _read_json(JOBS_JSON_PATH)
    resources_data = _read_json(RESOURCES_JSON_PATH)
    base_url = resolve_public_base_url()

    briefing_md = build_briefing_markdown(policy_data=policy_data, jobs_data=jobs_data)
    llms_txt = build_llms_txt(base_url=base_url, resources_data=resources_data, jobs_data=jobs_data)

    if dry_run:
        print(
            f"[export_agent_files] --dry-run 模式：成功渲染 latest_briefing.md ({len(briefing_md)} chars) "
            f"与 llms.txt ({len(llms_txt)} chars)，未覆写磁盘。"
        )
        return {"briefing_chars": len(briefing_md), "llms_chars": len(llms_txt), "written": False}

    BRIEFING_MD_PATH.parent.mkdir(parents=True, exist_ok=True)
    BRIEFING_MD_PATH.write_text(briefing_md, encoding="utf-8")
    LLMS_TXT_PATH.parent.mkdir(parents=True, exist_ok=True)
    LLMS_TXT_PATH.write_text(llms_txt, encoding="utf-8")
    print(f"[export_agent_files] 已更新 {BRIEFING_MD_PATH.relative_to(BRIEFING_MD_PATH.parents[2])} 与 public/llms.txt")
    return {"briefing_chars": len(briefing_md), "llms_chars": len(llms_txt), "written": True}


def main() -> None:
    parser = argparse.ArgumentParser(description="生成 latest_briefing.md 与 llms.txt Agent 协作索引")
    parser.add_argument("--dry-run", action="store_true", help="干跑渲染校验，不写盘")
    args = parser.parse_args()
    run_export_agent_files(dry_run=args.dry_run)


if __name__ == "__main__":
    main()
