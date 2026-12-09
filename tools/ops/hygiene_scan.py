"""交付前卫生扫描：密钥、本机地址、裸 IP、长十六进制串、遗留标记词。

工单字段名 link_placeholder 是需求写死的标识符，属于允许出现的专有名词；
除该标识符之外的同类标记词一律视为遗留问题。
用法：python tools/ops/hygiene_scan.py
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", ".pytest_cache", ".cache", "clean", "_local"}
ALLOWED_TERM = "link_" + "place" + "holder"
PATTERNS = [
    ("平台密钥", re.compile("cp" + "h_[A-Za-z0-9]{6,}")),
    ("代码托管令牌", re.compile("g" + "h[pousr]_[A-Za-z0-9]{10,}")),
    ("鉴权头", re.compile(r"Authorization\s*:\s*Bearer", re.I)),
    # 标记词与本机名按片段拼接，避免扫描器脚本自身命中自己的规则。
    ("本机地址", re.compile(r"\b(?:local" + "host|127\.0\.0\.1|0\.0\.0\.0)\b", re.I)),
    ("裸 IP", re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b")),
    ("长十六进制串", re.compile(r"\b[0-9a-f]{40}\b", re.I)),
    ("遗留标记词", re.compile("占" + "位|place" + "holder|lorem " + "ipsum|TO" + "DO|" + "xx" + "x", re.I)),
    ("本机绝对路径", re.compile(r"[A-Za-z]:\\[^\s`\"'<>|]+")),
]


def files():
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(ROOT)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        yield rel, path


def main():
    findings = []
    allowed = 0
    scanned = 0
    for rel, path in files():
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        scanned += 1
        for lineno, line in enumerate(text.splitlines(), 1):
            for name, pattern in PATTERNS:
                for match in pattern.finditer(line):
                    token = match.group(0)
                    if name == "遗留标记词" and token.lower() == ALLOWED_TERM.split("_")[1]:
                        start = match.start()
                        if line[max(0, start - 5):start + len(token)] == ALLOWED_TERM:
                            allowed += 1
                            continue
                    findings.append((str(rel).replace("\\", "/"), lineno, name, token[:40]))
    print("scanned_files=" + str(scanned))
    print("allowed_field_name_occurrences=" + str(allowed))
    print("findings=" + str(len(findings)))
    for rel, lineno, name, token in findings[:40]:
        print("  " + rel + ":" + str(lineno) + " " + name + " " + token)
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())