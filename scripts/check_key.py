"""Quick API-key connectivity test. Never prints the key itself."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from openai import OpenAI

from config import load_config


def main() -> None:
    api_key, base_url, model = load_config()
    print(f"Base URL: {base_url}")
    print(f"Model:    {model}")
    if not api_key:
        print("\n[FAILED] 没有检测到有效 API Key。")
        print("请打开项目根目录的 .env，把 LLM_API_KEY 改成你的真实 Key。")
        print(f"文件路径：{ROOT / '.env'}")
        raise SystemExit(1)

    print(f"API Key:  已检测到（长度 {len(api_key)}，不显示内容）")
    print("\n正在发起一次最小请求...")
    try:
        client = OpenAI(api_key=api_key, base_url=base_url)
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": "Reply with OK only."}],
            max_tokens=5,
        )
        content = (response.choices[0].message.content or "").strip()
        print(f"[OK] API 可用，模型返回：{content!r}")
    except Exception as exc:  # noqa: BLE001
        print(f"[FAILED] {exc}")
        print("\n常见原因：")
        print("1. Key 复制不完整，或前后有空格/引号。")
        print("2. LLM_BASE_URL 填错：DeepSeek 用 https://api.deepseek.com")
        print("3. LLM_MODEL 填错：DeepSeek 常用 deepseek-chat")
        print("4. 网络无法访问该 API，或账户余额不足。")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
