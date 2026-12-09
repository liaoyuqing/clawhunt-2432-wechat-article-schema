"""生成逐条 AC 的机器可读实测日志 evidence/ac-states.log。

固定字段：AC | 状态项 | 期望值 | 实测值 | 结论 | 证据文件。
用法：python tools/ops/ac_report.py
"""

import copy
import json
import subprocess
import sys
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = ROOT / "schemas" / "ops" / "wechat_article.v1.json"
FIXTURES = ROOT / "fixtures" / "ops" / "wechat"
SCHEMA = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
V = Draft202012Validator(SCHEMA)
EXPECT = {
    "invalid-1": ("titles", "minItems"),
    "invalid-2": ("titles", "maxItems"),
    "invalid-3": ("signup_block.link_placeholder", "const"),
    "invalid-4": ("sections[2].kind", "enum"),
    "invalid-5": ("sections[1].body", "maxLength"),
}


def load(name):
    return json.loads((FIXTURES / (name + ".json")).read_text(encoding="utf-8"))


def path_of(err):
    parts = []
    for part in err.absolute_path:
        if isinstance(part, int):
            parts.append("[" + str(part) + "]")
        elif parts:
            parts.append("." + str(part))
        else:
            parts.append(str(part))
    return "".join(parts)


def verdict(doc):
    errs = list(V.iter_errors(doc))
    if not errs:
        return "pass", ""
    return "fail", path_of(errs[0]) + " " + errs[0].validator


def main():
    rows = []

    def add(ac, item, expect, actual, evidence):
        ok = "OK" if expect == actual else "MISMATCH"
        rows.append([ac, item, expect, actual, ok, evidence])

    two = load("invalid-1")
    four = load("invalid-2")
    add("AC1", "titles=2 校验结论", "fail titles minItems", " ".join(verdict(two)), "fixtures/ops/wechat/invalid-1.json")
    add("AC1", "titles=4 校验结论", "fail titles maxItems", " ".join(verdict(four)), "fixtures/ops/wechat/invalid-2.json")
    add("AC1", "titles=3 校验结论", "pass", verdict(load("valid-1"))[0], "fixtures/ops/wechat/valid-1.json")

    for bad in ("{{link}}", "{{signup_url}}", ""):
        doc = load("valid-1")
        doc["signup_block"]["link_placeholder"] = bad
        shown = bad if bad else "(空串)"
        add("AC2", "link_placeholder=" + shown, "fail signup_block.link_placeholder const",
            " ".join(verdict(doc)), "tests/test_wechat_schema.py::test_link_placeholder_const")
    add("AC2", "link_placeholder={{signup_link}}", "pass", verdict(load("valid-1"))[0],
        "fixtures/ops/wechat/valid-1.json")

    valid_ok = 0
    for i in range(1, 6):
        name = "valid-" + str(i)
        got = verdict(load(name))[0]
        valid_ok += 1 if got == "pass" else 0
        add("AC3", name, "pass", got, "fixtures/ops/wechat/" + name + ".json")
    invalid_ok = 0
    for i in range(1, 6):
        name = "invalid-" + str(i)
        got = " ".join(verdict(load(name)))
        want = "fail " + EXPECT[name][0] + " " + EXPECT[name][1]
        invalid_ok += 1 if got == want else 0
        add("AC3", name + " 失败路径", want, got, "fixtures/ops/wechat/" + name + ".json")
    add("AC3", "合法通过计数", "5", str(valid_ok), "evidence/pytest-q.log")
    add("AC3", "非法失败且路径命中计数", "5", str(invalid_ok), "evidence/pytest-q.log")

    try:
        Draft202012Validator.check_schema(SCHEMA)
        meta = "check_schema 无异常"
    except Exception as exc:  # pragma: no cover
        meta = "check_schema 抛异常: " + str(exc)
    add("AC4", "draft 2020-12 元模式校验", "check_schema 无异常", meta, "schemas/ops/wechat_article.v1.json")
    add("AC4", "$schema 声明", "https://json-schema.org/draft/2020-12/schema", SCHEMA["$schema"],
        "schemas/ops/wechat_article.v1.json")

    proc = subprocess.run(
        ["node", str(ROOT / "tools" / "ops" / "register_schema.mjs"),
         "--schema", str(SCHEMA_PATH), "--readback"],
        capture_output=True, text=True, encoding="utf-8", cwd=str(ROOT), timeout=120,
    )
    payload = json.loads(proc.stdout) if proc.returncode == 0 else {}
    add("注册", "网关登记返回码", "200", str(payload.get("status")), "evidence/gateway-register.log")
    add("注册", "回读内容一致", "True", str(payload.get("readback_match")), "evidence/gateway-register.log")

    header = ["AC", "状态项", "期望值", "实测值", "结论", "证据文件"]
    print("\t".join(header))
    for row in rows:
        print("\t".join(row))
    bad = [r for r in rows if r[4] != "OK"]
    print("ROWS=" + str(len(rows)) + " MISMATCH=" + str(len(bad)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())