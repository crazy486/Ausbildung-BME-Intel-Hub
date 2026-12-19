from __future__ import annotations

import html
import re
import textwrap
import unicodedata
from pathlib import Path
from typing import Iterable

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Ausbildung-BME-Hub/2.0"
)

# 反爬验证墙（WAF / Radware / Cloudflare / CAPTCHA）精准识别词组
# 合规红线：绝不尝试绕过挑战，一旦识别立即返回 WAF 状态并保护既有干净快照不被污染
WAF_CHALLENGE_SIGNATURES: tuple[str, ...] = (
    "verifying your browser before proceeding",
    "radware page",
    "incident id:",
    "cf-browser-verification",
    "cf-challenge",
    "just a moment...",
    "enable javascript and cookies to continue",
    "verify you are human",
    "bitte bestätigen sie, dass sie ein mensch sind",
    "access denied - GoDaddy",
    "attention required! | cloudflare",
)

DYNAMIC_NOISE_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\b\d{1,2}:\d{2}(:\d{2})?\s*(Uhr|UTC|GMT|CET|CEST)?\b", re.IGNORECASE),
    re.compile(r"csrf[_-]?token[^\s]*", re.IGNORECASE),
    re.compile(r"session[_-]?id[^\s]*", re.IGNORECASE),
)


def is_waf_or_challenge_page(raw_html_or_text: str) -> bool:
    lower = raw_html_or_text[:8000].lower()
    return any(sig.lower() in lower for sig in WAF_CHALLENGE_SIGNATURES)


def decode_http_bytes(raw_bytes: bytes, content_type_header: str | None = None) -> str:
    """
    智能解码德国政府与薪资站点的字节流：
    解决 oeffentlicher-dienst.info / gesetze-im-internet.de 采用 ISO-8859-1 / Windows-1252
    导致在 UTF-8 强解下丢失 ä/ö/ü/ß/€ 并产生数百行假 Diff 的顽疾。
    """
    declared_charset = ""
    if content_type_header:
        m = re.search(r"charset=([\w\-]+)", content_type_header, flags=re.IGNORECASE)
        if m:
            declared_charset = m.group(1).strip().lower()

    if not declared_charset:
        head_ascii = raw_bytes[:2048].decode("ascii", errors="ignore")
        m_meta = re.search(r"charset=[\"']?([\w\-]+)", head_ascii, flags=re.IGNORECASE)
        if m_meta:
            declared_charset = m_meta.group(1).strip().lower()

    if declared_charset in {"iso-8859-1", "latin-1", "latin1", "windows-1252", "cp1252"}:
        return raw_bytes.decode("cp1252", errors="replace")

    if declared_charset:
        try:
            return raw_bytes.decode(declared_charset)
        except (LookupError, UnicodeDecodeError):
            pass

    try:
        return raw_bytes.decode("utf-8")
    except UnicodeDecodeError:
        return raw_bytes.decode("cp1252", errors="replace")


def fetch_url_clean(target_url: str, timeout: int = 20) -> tuple[str, str]:
    """
    抓取网页并返回 `(decoded_html, status)`，status 为 `'ok'` 或 `'waf_blocked'`。
    """
    try:
        import requests  # type: ignore

        resp = requests.get(target_url, headers={"User-Agent": USER_AGENT}, timeout=timeout)
        if resp.status_code in {401, 403, 429, 503}:
            text_probe = decode_http_bytes(resp.content, resp.headers.get("Content-Type"))
            if is_waf_or_challenge_page(text_probe) or resp.status_code in {403, 429}:
                return "", "waf_blocked"
        resp.raise_for_status()
        decoded = decode_http_bytes(resp.content, resp.headers.get("Content-Type"))
    except ImportError:
        import urllib.error
        import urllib.request

        req = urllib.request.Request(target_url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw_bytes = resp.read()
                ct = resp.headers.get("Content-Type", "")
                decoded = decode_http_bytes(raw_bytes, ct)
        except urllib.error.HTTPError as http_err:
            if http_err.code in {401, 403, 429, 503}:
                return "", "waf_blocked"
            raise

    if is_waf_or_challenge_page(decoded):
        return "", "waf_blocked"
    return decoded, "ok"


def extract_clean_text(raw_html: str) -> str:
    """
    提取纯净且编码完全归一化的网页正文（确保 BeautifulSoup 与标准库兜底产出一致的实体解码与 Unicode NFC 文本）。
    """
    try:
        from bs4 import BeautifulSoup  # type: ignore

        soup = BeautifulSoup(raw_html, "html.parser")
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
            "#navigation",
            "#header",
            "#footer",
        ]:
            for elem in soup.select(noisy_selector):
                elem.decompose()
        main_container = (
            soup.find("div", id="container")
            or soup.find("main")
            or soup.find("article")
            or soup.body
            or soup
        )
        raw_lines = main_container.get_text(separator="\n").splitlines()
    except ImportError:
        stripped = re.sub(
            r"<(script|style|noscript|nav|header|footer|aside|svg|form|iframe)[^>]*>[\s\S]*?</\1>",
            " ",
            raw_html,
            flags=re.IGNORECASE,
        )
        stripped = re.sub(r"<[^>]+>", "\n", stripped)
        raw_lines = stripped.splitlines()

    cleaned_lines: list[str] = []
    skip_exact = {"zurück", "weiter", "nichtamtliches inhaltsverzeichnis", "startseite", "links", "info/kontakt", "datenschutzeinstellungen"}
    for line in raw_lines:
        unescaped = unicodedata.normalize("NFC", html.unescape(line)).replace("\xa0", " ")
        normalized = re.sub(r"\s+", " ", unescaped).strip()
        if len(normalized) < 2:
            continue
        if normalized.lower() in skip_exact:
            continue
        for pattern in DYNAMIC_NOISE_PATTERNS:
            normalized = pattern.sub("", normalized).strip()
        if normalized:
            cleaned_lines.append(normalized)

    return "\n".join(cleaned_lines)


def extract_text_from_pdf(pdf_path: Path) -> str:
    """
    解析本地官方 PDF 文本：优先使用 pypdf，若本地裸环境未安装则回退提取 PDF 流内可读文本。
    """
    try:
        from pypdf import PdfReader  # type: ignore

        reader = PdfReader(str(pdf_path))
        pages = [page.extract_text() or "" for page in reader.pages]
        combined = "\n\n".join(p.strip() for p in pages if p.strip())
        if combined:
            return unicodedata.normalize("NFC", combined)
    except Exception:
        pass

    raw = pdf_path.read_bytes()
    # 兼容提取 WinAnsi PDF 文本括号串 `( ... ) Tj`
    chunks: list[str] = []
    for match in re.finditer(rb"\(([^()\\]*(?:\\.[^()\\]*)*)\)\s*Tj", raw):
        s = match.group(1)
        s = (
            s.replace(rb"\(", b"(")
            .replace(rb"\)", b")")
            .replace(rb"\\", b"\\")
            .replace(rb"\n", b"\n")
        )
        chunks.append(s.decode("cp1252", errors="ignore"))
    return "\n".join(chunks).strip()


# WinAnsi (CP1252) 安全映射：完整支持德语 äöüßÄÖÜ§€–„“ 等全部字符
_WINANSI_REPLACEMENTS: dict[str, str] = {
    "„": '"',
    "“": '"',
    "”": '"',
    "’": "'",
    "‘": "'",
    "—": "-",
    "–": "-",
    "•": "*",
    "→": "->",
    "≥": ">=",
    "≤": "<=",
    "㎡": "m2",
}


def _to_winansi_bytes(text: str) -> bytes:
    cleaned = text
    for k, v in _WINANSI_REPLACEMENTS.items():
        cleaned = cleaned.replace(k, v)
    # 剔除超出 cp1252 的汉字（PDF 原件区展示纯粹的德语/英语官方原文与溯源元数据，中文精读由双语视图呈现）
    enc = cleaned.encode("cp1252", errors="ignore")
    # 转义 PDF 字符串定界符
    enc = enc.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")
    return enc


def write_official_archive_pdf(
    output_path: Path,
    doc_title_de: str,
    authority_de: str,
    source_url: str,
    verified_date: str,
    content_hash: str,
    body_lines_de: Iterable[str],
) -> None:
    """
    生成标准矢量 PDF 1.4 官方原文存档件（原生采用 Helvetica / Courier + WinAnsiEncoding，
    零第三方依赖即可在 Chrome / Safari / Edge 内置 PDF 阅读器中 100% 清晰渲染所有德语变音符与 § 法条）。
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)

    wrapped_lines: list[tuple[str, str]] = [
        ("H1", doc_title_de),
        ("META", f"Authority / Herausgeber: {authority_de}"),
        ("META", f"Official Source URL: {source_url}"),
        ("META", f"Archived & Verified Date: {verified_date}   |   SHA-256: {content_hash[:24]}"),
        ("RULE", "-" * 86),
        ("SPACE", ""),
    ]

    for raw_line in body_lines_de:
        line = raw_line.strip()
        if not line:
            wrapped_lines.append(("SPACE", ""))
            continue
        is_heading = (
            line.startswith("§")
            or line.startswith("Art.")
            or line.startswith("Teil ")
            or line.startswith("Abschnitt ")
            or line.startswith("TVA")
            or line.startswith("[")
            or (len(line) < 68 and line.endswith(":"))
        )
        font_kind = "H2" if is_heading else "BODY"
        width = 78 if is_heading else 88
        for seg in textwrap.wrap(line, width=width, break_long_words=False, break_on_hyphens=False) or [""]:
            wrapped_lines.append((font_kind, seg))

    # 分页（A4: 595 x 842 pt）
    pages: list[list[tuple[str, str]]] = []
    current_page: list[tuple[str, str]] = []
    y_cursor = 790
    for kind, txt in wrapped_lines:
        step = 20 if kind == "H1" else (16 if kind == "H2" else (10 if kind == "SPACE" else 13))
        if y_cursor - step < 52:
            pages.append(current_page)
            current_page = []
            y_cursor = 790
        current_page.append((kind, txt))
        y_cursor -= step
    if current_page or not pages:
        pages.append(current_page)

    objects: list[bytes] = []

    def add_obj(payload: bytes) -> int:
        objects.append(payload)
        return len(objects)

    font_regular_id = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    font_bold_id = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")
    font_mono_id = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >>")

    pages_tree_id = add_obj(b"")  # placeholder
    page_obj_ids: list[int] = []

    total_pages = len(pages)
    for page_idx, page_items in enumerate(pages, start=1):
        cmds: list[bytes] = [b"BT"]
        y = 792
        for kind, txt in page_items:
            if kind == "SPACE":
                y -= 9
                continue
            if kind == "H1":
                cmds.append(f"/F2 14 Tf 1 0 0 1 46 {y} Tm ({_to_winansi_bytes(txt).decode('latin1')}) Tj".encode("latin1"))
                y -= 21
            elif kind == "H2":
                y -= 3
                cmds.append(f"/F2 10.5 Tf 1 0 0 1 46 {y} Tm ({_to_winansi_bytes(txt).decode('latin1')}) Tj".encode("latin1"))
                y -= 15
            elif kind == "META":
                cmds.append(f"/F3 8.5 Tf 1 0 0 1 46 {y} Tm ({_to_winansi_bytes(txt).decode('latin1')}) Tj".encode("latin1"))
                y -= 12
            elif kind == "RULE":
                cmds.append(f"/F3 8.5 Tf 1 0 0 1 46 {y} Tm ({_to_winansi_bytes(txt).decode('latin1')}) Tj".encode("latin1"))
                y -= 12
            else:
                cmds.append(f"/F1 9.8 Tf 1 0 0 1 46 {y} Tm ({_to_winansi_bytes(txt).decode('latin1')}) Tj".encode("latin1"))
                y -= 13.2

        footer = f"Ausbildung-BME-Hub v2.0 Official Source Archive  |  Page {page_idx} of {total_pages}"
        cmds.append(f"/F3 8 Tf 1 0 0 1 46 30 Tm ({_to_winansi_bytes(footer).decode('latin1')}) Tj".encode("latin1"))
        cmds.append(b"ET")
        stream_bytes = b"\n".join(cmds)
        content_id = add_obj(
            f"<< /Length {len(stream_bytes)} >>\nstream\n".encode("latin1") + stream_bytes + b"\nendstream"
        )
        page_id = add_obj(
            (
                f"<< /Type /Page /Parent {pages_tree_id} 0 R /MediaBox [0 0 595 842] "
                f"/Resources << /Font << /F1 {font_regular_id} 0 R /F2 {font_bold_id} 0 R /F3 {font_mono_id} 0 R >> >> "
                f"/Contents {content_id} 0 R >>"
            ).encode("latin1")
        )
        page_obj_ids.append(page_id)

    kids_str = " ".join(f"{pid} 0 R" for pid in page_obj_ids)
    objects[pages_tree_id - 1] = f"<< /Type /Pages /Kids [{kids_str}] /Count {len(page_obj_ids)} >>".encode("latin1")
    catalog_id = add_obj(f"<< /Type /Catalog /Pages {pages_tree_id} 0 R >>".encode("latin1"))

    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets: list[int] = [0]
    for idx, obj_body in enumerate(objects, start=1):
        offsets.append(len(out))
        out.extend(f"{idx} 0 obj\n".encode("latin1"))
        out.extend(obj_body)
        out.extend(b"\nendobj\n")

    xref_pos = len(out)
    out.extend(f"xref\n0 {len(objects) + 1}\n".encode("latin1"))
    out.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode("latin1"))
    out.extend(
        (
            f"trailer\n<< /Size {len(objects) + 1} /Root {catalog_id} 0 R >>\n"
            f"startxref\n{xref_pos}\n%%EOF\n"
        ).encode("latin1")
    )
    output_path.write_bytes(bytes(out))
