from __future__ import annotations

import os
from typing import Any


def build_notification_text(
    new_policy_updates: list[dict[str, Any]],
    new_high_match_jobs: list[dict[str, Any]],
) -> str | None:
    """
    仅当检测到中/高风险政策变动或新增高匹配（>=8分）BME 岗位时构建精简推送正文；
    否则返回 None 避免打扰用户。
    """
    important_policies = [
        u for u in new_policy_updates if str(u.get("risk_level", "")).lower() in {"high", "medium"}
    ]
    if not important_policies and not new_high_match_jobs:
        return None

    lines: list[str] = ["📡 【Ausbildung-BME-Hub 情报雷达更新】"]

    if important_policies:
        lines.append(f"\n⚠️ 检测到 {len(important_policies)} 项重要政策/薪资变动：")
        for pol in important_policies[:3]:
            risk = str(pol.get("risk_level", "medium")).upper()
            lines.append(f"• [{risk}] {pol.get('zh_title', '')}")
            lines.append(f"  影响：{pol.get('bme_impact_assessment', '')}")

    if new_high_match_jobs:
        lines.append(f"\n🎯 新增 {len(new_high_match_jobs)} 个高匹配 BME 双元制岗位（≥8/10分）：")
        for job in new_high_match_jobs[:5]:
            lines.append(
                f"• [{job.get('bme_match_score')}/10 · {job.get('category')}] "
                f"{job.get('title_de')} @ {job.get('employer')} ({job.get('city')})"
            )

    lines.append("\n👉 打开你的 GitHub Pages 情报面板或导入 latest_briefing.md 至 Gemini 查看详情。")
    return "\n".join(lines)


def send_notifications(
    new_policy_updates: list[dict[str, Any]],
    new_high_match_jobs: list[dict[str, Any]],
    dry_run: bool = False,
) -> dict[str, Any]:
    """
    可选消息推送（飞书机器人 `FEISHU_WEBHOOK_URL` / Telegram `TG_BOT_TOKEN` + `TG_CHAT_ID`）。
    未配置 Secrets 时自动静默跳过，绝不报错。
    """
    feishu_url = os.getenv("FEISHU_WEBHOOK_URL", "").strip()
    tg_token = os.getenv("TG_BOT_TOKEN", "").strip()
    tg_chat_id = os.getenv("TG_CHAT_ID", "").strip()

    if not feishu_url and not (tg_token and tg_chat_id):
        print("[notify] 未配置 FEISHU_WEBHOOK_URL 或 TG_BOT_TOKEN/TG_CHAT_ID，自动静默跳过消息推送。")
        return {"skipped": True, "reason": "no_webhook_configured"}

    message_text = build_notification_text(new_policy_updates, new_high_match_jobs)
    if not message_text:
        print("[notify] 本次运行无中高风险政策变动或新增 ≥8 分岗位，无需推送。")
        return {"skipped": True, "reason": "no_major_updates"}

    if dry_run:
        print("[notify] --dry-run 模式，拟推送文本如下：\n" + message_text)
        return {"skipped": False, "dry_run": True}

    try:
        import requests  # type: ignore
    except ImportError:
        print("[notify] 未安装 requests 库，跳过 Webhook 推送。")
        return {"skipped": True, "reason": "requests_missing"}

    results: dict[str, str] = {}

    if feishu_url:
        try:
            resp = requests.post(
                feishu_url,
                json={"msg_type": "text", "content": {"text": message_text}},
                timeout=15,
            )
            resp.raise_for_status()
            results["feishu"] = "sent"
            print("[notify] 飞书机器人推送成功。")
        except Exception as exc:
            results["feishu"] = f"failed:{exc}"
            print(f"[notify] 飞书推送失败（已忽略，不影响主流程）: {exc}")

    if tg_token and tg_chat_id:
        try:
            tg_api = f"https://api.telegram.org/bot{tg_token}/sendMessage"
            resp = requests.post(
                tg_api,
                json={
                    "chat_id": tg_chat_id,
                    "text": message_text,
                    "disable_web_page_preview": True,
                },
                timeout=15,
            )
            resp.raise_for_status()
            results["telegram"] = "sent"
            print("[notify] Telegram Bot 推送成功。")
        except Exception as exc:
            results["telegram"] = f"failed:{exc}"
            print(f"[notify] Telegram 推送失败（已忽略，不影响主流程）: {exc}")

    return {"skipped": False, "results": results}
