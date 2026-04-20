"""用法: python save_json.py <输出路径>
从 stdin 读取文本，提取并保存合法 JSON。
处理 LLM 输出中常见问题：markdown 代码块、尾部逗号、中文引号、行注释。"""
import json
import re
import sys


def extract_json(text):
    m = re.search(r"```(?:json)?\s*\n?(.*?)\n?```", text, re.DOTALL)
    if m:
        text = m.group(1)
    return text.strip()


def fix_common_issues(text):
    # 中文引号 → ASCII
    text = text.replace("\u201c", '"').replace("\u201d", '"')
    text = text.replace("\u2018", "'").replace("\u2019", "'")
    # 去行注释
    text = re.sub(r'(?m)^\s*//.*$', '', text)
    # 去尾部逗号
    text = re.sub(r",\s*([}\]])", r"\1", text)
    return text


def main():
    if len(sys.argv) < 2:
        print("用法: python save_json.py <输出路径>", file=sys.stderr)
        sys.exit(1)

    raw = sys.stdin.read()
    text = fix_common_issues(extract_json(raw))

    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        preview = text[:300] if len(text) > 300 else text
        print(f"JSON 解析失败: {e}", file=sys.stderr)
        print(f"原始文本前 300 字符:\n{preview}", file=sys.stderr)
        sys.exit(1)

    with open(sys.argv[1], "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"已保存: {sys.argv[1]}")


if __name__ == "__main__":
    main()
