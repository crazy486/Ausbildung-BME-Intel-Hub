from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from export_agent_files import run_export_agent_files  # noqa: E402
from fetch_jobs import run_job_fetcher  # noqa: E402
from notify import send_notifications  # noqa: E402
from watch_policies import run_policy_watcher  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Ausbildung-BME-Hub 统一自动化情报流水线（政策监控 -> BA 岗位抓取清洗 -> Agent 简报导出 -> 可选推送）"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="本地干跑测试模式：校验配置、数据结构、规则引擎与 Markdown/llms.txt 模板渲染，不发起外部请求也不改写数据文件",
    )
    parser.add_argument(
        "--skip-ai",
        action="store_true",
        help="无 GEMINI_API_KEY 测试模式：跳过 Gemini API 调用，全程使用本地德语领域规则引擎清洗",
    )
    parser.add_argument(
        "--max-per-keyword",
        type=int,
        default=12,
        help="每个 BME 德语关键词从联邦就业局拉取的最大职位数（默认 12）",
    )
    args = parser.parse_args()

    print("=" * 72)
    print("🚀 启动 Ausbildung-BME-Hub 自动化情报流水线")
    print(f"   模式: dry_run={args.dry_run} | skip_ai={args.skip_ai} | max_per_keyword={args.max_per_keyword}")
    print("=" * 72)

    # Step 1: 政策与集体薪资页面变动监控
    policy_summary = run_policy_watcher(dry_run=args.dry_run, skip_ai=args.skip_ai)

    # Step 2: 联邦就业局 BME 专属双元制岗位抓取与 Gemini / 规则双模清洗
    jobs_summary = run_job_fetcher(
        dry_run=args.dry_run,
        skip_ai=args.skip_ai,
        max_per_keyword=args.max_per_keyword,
    )

    # Step 3: 自动生成 latest_briefing.md 与 llms.txt
    export_summary = run_export_agent_files(dry_run=args.dry_run)

    # Step 4: 可选飞书 / Telegram 消息推送（未配置 Secrets 时自动静默跳过）
    notify_summary = send_notifications(
        new_policy_updates=policy_summary.get("new_updates", []),
        new_high_match_jobs=jobs_summary.get("new_high_match_jobs", []),
        dry_run=args.dry_run,
    )

    report = {
        "policy_watcher": {k: v for k, v in policy_summary.items() if k != "new_updates"},
        "job_fetcher": {k: v for k, v in jobs_summary.items() if k != "new_high_match_jobs"},
        "agent_exporter": export_summary,
        "notifier": notify_summary,
    }
    print("-" * 72)
    print("✅ 流水线执行完毕，汇总报告：")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print("=" * 72)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
