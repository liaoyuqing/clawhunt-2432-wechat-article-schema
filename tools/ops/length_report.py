"""统计十份样例的字段字符数与全文字数，输出机器可读表格。

用途：证明长度按字符计（不是字节），并展示全文 5000 字上限由后置检查器负责。
用法：python tools/ops/length_report.py
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "fixtures" / "ops" / "wechat"


def total_chars(doc):
    n = sum(len(t) for t in doc["titles"])
    n += len(doc["summary"]) + len(doc["lead"])
    n += sum(len(s["heading"]) + len(s["body"]) for s in doc["sections"])
    n += len(doc["signup_block"]["text"]) + len(doc["signup_block"].get("fee_text", ""))
    n += len(doc["cover_image_brief"])
    return n


def main():
    header = ["fixture", "titles_len", "summary", "lead", "sections", "heading_max", "body_max", "signup_text", "cover", "total_chars", "over_5000"]
    print("\t".join(header))
    for path in sorted(FIXTURES.glob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        row = [
            path.stem,
            "/".join(str(len(t)) for t in doc["titles"]),
            str(len(doc["summary"])),
            str(len(doc["lead"])),
            str(len(doc["sections"])),
            str(max(len(s["heading"]) for s in doc["sections"])),
            str(max(len(s["body"]) for s in doc["sections"])),
            str(len(doc["signup_block"]["text"])),
            str(len(doc["cover_image_brief"])),
            str(total_chars(doc)),
            "yes" if total_chars(doc) > 5000 else "no",
        ]
        print("\t".join(row))


if __name__ == "__main__":
    main()