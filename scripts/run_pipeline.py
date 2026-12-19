from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from build_docs_and_archive import build_all_documents_and_archives  # noqa: E402
from export_agent_files import run_export_agent_files  # noqa: E402
from fetch_jobs import run_job_fetcher  # noqa: E402
from notify import send_notifications  # noqa: E402
from watch_policies import run_policy_watcher  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Ausbildung-BME-Hub v2.0 统一自动化情报流水线（元文件归档 -> 政策监控 -> 全分页双语岗位采集 -> Agent 简报导出）"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="本地干跑测试模式：校验配置、断言与模板渲染，不发起外部请求也不改写数据文件",
    )
    parser.add_argument(
        "--skip-ai",
        action="store_true",
        help="跳过 Gemini API 调用，全程使用全字段德中领域解析器",
    )
    parser.add_argument(
        "--rebuild-docs",
        action="store_true",
        help="重新生成官方一手文件库 PDF/JSON 与历史档案基线",
    )
    parser.add_argument(
        "--max-per-keyword",
        type=int,
        default=0,
        help="每个 BME 关键词最大拉取数（默认 0 表示不设单页截断、执行全德多页全量拉取）",
    )
    args = parser.parse_args()
    max_kw = args.max_per_keyword if args.max_per_keyword and args.max_per_keyword > 0 else None

    print("=" * 76)
    print("🚀 启动 Ausbildung-BME-Hub v2.0 自动化情报流水线")
    print(f"   模式: dry_run={args.dry_run} | skip_ai={args.skip_ai} | max_per_keyword={max_kw or 'ALL_PAGES'}")
    print("=" * 76)

    if args.rebuild_docs:
        build_all_documents_and_archives(dry_run=args.dry_run)

    # Step 1: 官方文件库校验与多版本政策监控
    policy_summary = run_policy_watcher(dry_run=args.dry_run, skip_ai=args.skip_ai)

    # Step 2: 德国联邦就业局全分页双语岗位与单岗详情抓取解析
    jobs_summary = run_job_fetcher(
        dry_run=args.dry_run,
        skip_ai=args.skip_ai,
        max_per_keyword=max_kw,
    )

    # Step 3: 编译 latest_briefing.md 与 llms.txt
    export_summary = run_export_agent_files(dry_run=args.dry_run)

    # Step 4: 可选飞书 / Telegram 消息推送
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
    print("-" * 76)
    print("✅ v2.0 流水线执行完毕，汇总报告：")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print("=" * 76)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
