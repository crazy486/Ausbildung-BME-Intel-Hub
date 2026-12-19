from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from build_docs_and_archive import (  # noqa: E402
    build_structured_line_diff,
    build_unified_preview,
)
from config import (  # noqa: E402
    ARCHIVE_INDEX_JSON_PATH,
    ARCHIVE_POLICIES_DIR,
    DOCS_FILES_DIR,
    DOCS_PARSED_DIR,
    POLICY_JSON_PATH,
)
from pdf_utils import extract_clean_text, extract_text_from_pdf  # noqa: E402


def ingest_local_document(
    source_id: str,
    input_file: Path,
    date_str: str | None = None,
    label: str | None = None,
    summary_zh: str | None = None,
    risk_level: str = "medium",
) -> dict[str, Any]:
    """
    方案 A 本地一键权威原件入库工具：
    支持将用户从德国使馆 / Auslandsportal / Make it in Germany 手动下载的最新 PDF / HTML / TXT 原件
    一键提取正文、与上一历史版本生成行级红绿 Diff、存入 `public/archive/policies/<source_id>/<date>.json`
    并同步替换/备份 `public/docs/files/` 下的存档文件。
    """
    if not input_file.exists():
        raise FileNotFoundError(f"找不到待入库文件: {input_file}")

    suffix = input_file.suffix.lower()
    if suffix == ".pdf":
        extracted_text = extract_text_from_pdf(input_file)
    elif suffix in {".html", ".htm"}:
        extracted_text = extract_clean_text(input_file.read_text(encoding="utf-8", errors="replace"))
    else:
        extracted_text = input_file.read_text(encoding="utf-8", errors="replace").strip()

    if len(extracted_text) < 20:
        raise ValueError("从输入文件中提取到的有效文本过短，请确认文件非纯扫描图片。")

    target_date = date_str or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    now_iso = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    content_hash = hashlib.sha256(extracted_text.encode("utf-8")).hexdigest()[:16]

    src_arch_dir = ARCHIVE_POLICIES_DIR / source_id
    src_arch_dir.mkdir(parents=True, exist_ok=True)

    existing_snaps = sorted(src_arch_dir.glob("*.json"))
    prev_date: str | None = None
    prev_text = ""
    source_zh_name = source_id
    source_de_name = source_id
    official_url = ""

    if existing_snaps:
        last_snap = json.loads(existing_snaps[-1].read_text(encoding="utf-8"))
        prev_date = last_snap.get("date")
        prev_text = str(last_snap.get("raw_text", ""))
        source_zh_name = str(last_snap.get("source_name", source_id))
        source_de_name = str(last_snap.get("source_de_name", source_id))
        official_url = str(last_snap.get("official_url", ""))

    if suffix == ".pdf":
        DOCS_FILES_DIR.mkdir(parents=True, exist_ok=True)
        archived_copy_name = f"{source_id}-{target_date}.pdf"
        shutil.copy2(input_file, DOCS_FILES_DIR / archived_copy_name)
        parsed_doc_path = DOCS_PARSED_DIR / f"{source_id}.json"
        if parsed_doc_path.exists():
            pd = json.loads(parsed_doc_path.read_text(encoding="utf-8"))
            shutil.copy2(input_file, DOCS_FILES_DIR / Path(pd["archived_pdf_path"]).name)
            pd["last_verified_at"] = now_iso
            pd["content_hash"] = content_hash
            if target_date not in pd.get("available_archive_dates", []):
                pd.setdefault("available_archive_dates", []).append(target_date)
            parsed_doc_path.write_text(json.dumps(pd, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    line_diff = build_structured_line_diff(prev_text, extracted_text) if prev_text else [
        {"type": "added", "text": ln} for ln in extracted_text.splitlines()
    ]
    unified_diff = build_unified_preview(prev_text, extracted_text) if prev_text else extracted_text[:1500]
    ver_label = label or f"{target_date} 本地权威原件入库"
    ver_summary = summary_zh or f"手动导入官方原件 {input_file.name} 并自动生成前后版本差异对比。"

    snap_payload = {
        "source_id": source_id,
        "source_name": source_zh_name,
        "source_de_name": source_de_name,
        "official_url": official_url,
        "date": target_date,
        "version_label": ver_label,
        "risk_level": risk_level,
        "content_hash": content_hash,
        "previous_date": prev_date,
        "summary_zh": ver_summary,
        "bme_impact_zh": ver_summary,
        "raw_text": extracted_text,
        "diff_from_previous": line_diff,
        "unified_diff": unified_diff,
    }
    out_snap_path = src_arch_dir / f"{target_date}.json"
    out_snap_path.write_text(json.dumps(snap_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if ARCHIVE_INDEX_JSON_PATH.exists():
        arch_idx = json.loads(ARCHIVE_INDEX_JSON_PATH.read_text(encoding="utf-8"))
        for s in arch_idx.get("sources", []):
            if s.get("id") == source_id:
                s["versions"] = [v for v in s.get("versions", []) if v.get("date") != target_date]
                s["versions"].append(
                    {
                        "date": target_date,
                        "version_label": ver_label,
                        "risk_level": risk_level,
                        "content_hash": content_hash,
                        "summary_zh": ver_summary,
                        "snapshot_path": f"archive/policies/{source_id}/{target_date}.json",
                    }
                )
                s["versions"].sort(key=lambda x: x["date"])
                s["version_count"] = len(s["versions"])
                s["latest_date"] = s["versions"][-1]["date"]
                s["latest_hash"] = s["versions"][-1]["content_hash"]
        event_obj = {
            "id": f"INGEST-{source_id}-{target_date}",
            "source_id": source_id,
            "doc_id": source_id,
            "source_name": source_zh_name,
            "source_url": official_url,
            "detected_at": now_iso,
            "date": target_date,
            "previous_date": prev_date,
            "risk_level": risk_level,
            "data_origin": "manual_ingest",
            "ai_status": "local_ingested",
            "zh_title": f"{ver_label}（{source_zh_name}）",
            "zh_change_summary": ver_summary,
            "bme_impact_assessment": ver_summary,
            "action_required": "已在站内「官方文件库」与「政策历史档案」同步更新原件与逐行 Diff。",
            "diff_preview": unified_diff[:2500],
        }
        arch_idx["events"] = [event_obj] + [e for e in arch_idx.get("events", []) if e.get("id") != event_obj["id"]]
        arch_idx.setdefault("meta", {})["updated_at"] = now_iso
        ARCHIVE_INDEX_JSON_PATH.write_text(json.dumps(arch_idx, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        if POLICY_JSON_PATH.exists():
            pol = json.loads(POLICY_JSON_PATH.read_text(encoding="utf-8"))
            pol["updates"] = [event_obj] + [u for u in pol.get("updates", []) if u.get("id") != event_obj["id"]]
            pol.setdefault("meta", {})["last_checked_at"] = now_iso
            POLICY_JSON_PATH.write_text(json.dumps(pol, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    return {
        "source_id": source_id,
        "archived_snapshot": str(out_snap_path),
        "extracted_chars": len(extracted_text),
        "content_hash": content_hash,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="将本地下载的官方 PDF / HTML / TXT 原件一键解析入库并生成历史 Diff")
    parser.add_argument("--source", required=True, help="目标信源 ID，例如 diplo-china-16a 或 auslandsportal-guide")
    parser.add_argument("--file", required=True, type=Path, help="本地 PDF / HTML / TXT 文件路径")
    parser.add_argument("--date", default=None, help="归档日期 YYYY-MM-DD（默认今日）")
    parser.add_argument("--label", default=None, help="版本简短标题")
    parser.add_argument("--summary", default=None, help="中文变更摘要")
    parser.add_argument("--risk", default="medium", choices=["high", "medium", "low"], help="重要/风险等级")
    args = parser.parse_args()

    res = ingest_local_document(
        source_id=args.source,
        input_file=args.file,
        date_str=args.date,
        label=args.label,
        summary_zh=args.summary,
        risk_level=args.risk,
    )
    print(f"[ingest_doc] 入库成功: {json.dumps(res, ensure_ascii=False)}")


if __name__ == "__main__":
    main()
