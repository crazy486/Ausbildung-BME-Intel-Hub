from __future__ import annotations

import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Any

# 确保无论从何处调用均能正确导入同目录模块
SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from config import get_gemini_model  # noqa: E402


class GeminiService:
    """
    基于官方新版 `google-genai` SDK 的轻量封装，内置：
    1. `GEMINI_MODEL` 环境变量配置（默认 `gemini-2.5-flash`）
    2. 结构化 JSON 提取与容错清洗
    3. 未配置 `GEMINI_API_KEY`、SDK 未安装、429 速率限制或网络波动时的优雅降级
    """

    def __init__(self, skip_ai: bool = False) -> None:
        self.skip_ai = skip_ai
        self.model_name = get_gemini_model()
        self.api_key = os.getenv("GEMINI_API_KEY", "").strip()
        self._client: Any = None
        self.unavailable_reason: str | None = None

        if self.skip_ai:
            self.unavailable_reason = "skip_ai_flag"
            return

        if not self.api_key:
            self.unavailable_reason = "no_api_key"
            return

        try:
            # 严格使用官方新版 google-genai SDK
            from google import genai  # type: ignore

            self._client = genai.Client(api_key=self.api_key)
        except ImportError:
            self.unavailable_reason = "sdk_not_installed"
        except Exception as exc:  # pragma: no cover - 防御性兜底
            self.unavailable_reason = f"client_init_error:{type(exc).__name__}"

    @property
    def is_available(self) -> bool:
        return self._client is not None and self.unavailable_reason is None

    def status_summary(self) -> str:
        if self.is_available:
            return f"enabled ({self.model_name})"
        return f"fallback_mode ({self.unavailable_reason})"

    def generate_json(
        self,
        prompt: str,
        system_instruction: str | None = None,
        temperature: float = 0.2,
        max_retries: int = 2,
    ) -> tuple[Any | None, str]:
        """
        调用 Gemini 生成 JSON 数据。
        返回 `(parsed_json_or_none, status_tag)`。
        若失败或限流，绝不抛出未捕获异常导致流水线中断。
        """
        if not self.is_available:
            return None, f"rule_fallback:{self.unavailable_reason}"

        try:
            from google.genai import types  # type: ignore
        except ImportError:
            return None, "rule_fallback:sdk_not_installed"

        config_kwargs: dict[str, Any] = {
            "temperature": temperature,
            "response_mime_type": "application/json",
        }
        if system_instruction:
            config_kwargs["system_instruction"] = system_instruction

        gen_config = types.GenerateContentConfig(**config_kwargs)

        last_err_tag = "unknown_error"
        for attempt in range(max_retries + 1):
            try:
                response = self._client.models.generate_content(
                    model=self.model_name,
                    contents=prompt,
                    config=gen_config,
                )
                raw_text = (getattr(response, "text", None) or "").strip()
                if not raw_text:
                    return None, "rule_fallback:empty_response"
                parsed = _parse_json_lenient(raw_text)
                if parsed is not None:
                    return parsed, "gemini_enriched"
                return None, "rule_fallback:invalid_json"
            except Exception as exc:
                err_str = str(exc).lower()
                if "429" in err_str or "quota" in err_str or "rate" in err_str or "resource_exhausted" in err_str:
                    last_err_tag = "rate_limited"
                    if attempt < max_retries:
                        wait_s = 3 * (attempt + 1)
                        print(f"[gemini] 触发免费层速率限制，等待 {wait_s}s 后重试 ({attempt + 1}/{max_retries})...")
                        time.sleep(wait_s)
                        continue
                else:
                    last_err_tag = type(exc).__name__
                print(f"[gemini] 调用异常 ({last_err_tag}): {exc} -> 自动降级为基础规则处理")
                break

        return None, f"rule_fallback:{last_err_tag}"


def _parse_json_lenient(raw_text: str) -> Any | None:
    """容错解析模型返回的 JSON（自动剥离可能包裹的 ```json 代码块）。"""
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        # 尝试截取最外层 JSON 对象或数组
        match = re.search(r"(\{[\s\S]*\}|\[[\s\S]*\])", cleaned)
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                return None
        return None
