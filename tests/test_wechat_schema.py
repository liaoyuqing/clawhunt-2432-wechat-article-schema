"""公众号推文输出 Schema 的校验用例（pytest + jsonschema Draft202012Validator）。

工单四条验收标准：
  AC1 titles 为 2 项或 4 项时校验失败；
  AC2 link_placeholder 不是固定记号时校验失败；
  AC3 五份合法样例全过、五份非法样例全失败，且失败路径符合预设；
  AC4 Schema 通过 draft 2020-12 元模式校验。
其余用例覆盖长度边界、枚举、对象封闭性、费用字段位置与网关注册桩。
"""

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "schemas" / "ops" / "wechat_article.v1.json"
FIXTURES = ROOT / "fixtures" / "ops" / "wechat"
SCHEMA = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
VALIDATOR = Draft202012Validator(SCHEMA)
LINK_MARK = "{{signup_link}}"

# 五份非法样例的预设失败路径与触发关键字，防止样例因别的原因失败而掩盖真实约束。
INVALID_EXPECT = {
    "invalid-1": ("titles", "minItems"),
    "invalid-2": ("titles", "maxItems"),
    "invalid-3": ("signup_block.link_placeholder", "const"),
    "invalid-4": ("sections[2].kind", "enum"),
    "invalid-5": ("sections[1].body", "maxLength"),
}


def load(name):
    return json.loads((FIXTURES / (name + ".json")).read_text(encoding="utf-8"))


def base():
    return copy.deepcopy(load("valid-1"))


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


def errors_of(doc):
    return sorted((path_of(e), e.validator) for e in VALIDATOR.iter_errors(doc))


def only_error(doc):
    errs = list(VALIDATOR.iter_errors(doc))
    assert len(errs) == 1, "期望只触发一条约束，实测 " + str(len(errs)) + " 条: " + str(errors_of(doc))
    return errs[0]


# ---------- AC4：元模式 ----------


def test_meta_schema():
    """AC4：Schema 自身通过 draft 2020-12 元模式校验。"""
    Draft202012Validator.check_schema(SCHEMA)
    assert SCHEMA["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert Draft202012Validator.META_SCHEMA["$id"] == "https://json-schema.org/draft/2020-12/schema"


# ---------- AC1：titles 正好 3 项 ----------


@pytest.mark.parametrize("count,keyword", [(2, "minItems"), (4, "maxItems")])
def test_titles_exactly_three(count, keyword):
    """AC1：2 项与 4 项都必须失败，且失败关键字分别是 minItems / maxItems。"""
    doc = base()
    if count == 2:
        doc["titles"] = doc["titles"][:2]
    else:
        doc["titles"] = doc["titles"] + ["第四个候选标题：凑数一项"]
    err = only_error(doc)
    assert path_of(err) == "titles"
    assert err.validator == keyword
    doc3 = base()
    assert len(doc3["titles"]) == 3
    assert not list(VALIDATOR.iter_errors(doc3))


# ---------- AC2：link_placeholder 常量 ----------


@pytest.mark.parametrize("bad", ["{{link}}", "{{signup_url}}", "", "{{Signup_Link}}"])
def test_link_placeholder_const(bad):
    """AC2：报名地址记号必须严格等于固定常量，其他写法一律失败。"""
    doc = base()
    doc["signup_block"]["link_placeholder"] = bad
    err = only_error(doc)
    assert path_of(err) == "signup_block.link_placeholder"
    assert err.validator == "const"
    ok = base()
    assert ok["signup_block"]["link_placeholder"] == LINK_MARK
    assert not list(VALIDATOR.iter_errors(ok))


# ---------- AC3：十份样例 ----------


@pytest.mark.parametrize("index", [1, 2, 3, 4, 5])
def test_valid_samples(index):
    """AC3 上半：五份合法样例逐份通过，零错误。"""
    doc = load("valid-" + str(index))
    assert errors_of(doc) == []


@pytest.mark.parametrize("index", [1, 2, 3, 4, 5])
def test_invalid_samples(index):
    """AC3 下半：五份非法样例逐份失败，且唯一失败路径与预设一致。"""
    name = "invalid-" + str(index)
    doc = load(name)
    expect_path, expect_keyword = INVALID_EXPECT[name]
    err = only_error(doc)
    assert path_of(err) == expect_path
    assert err.validator == expect_keyword


def test_samples():
    """AC3 汇总口径：一次跑完十份样例，断言 5 通过 / 5 失败且失败路径全部命中预设。"""
    passed, failed = [], []
    for i in range(1, 6):
        name = "valid-" + str(i)
        assert not list(VALIDATOR.iter_errors(load(name))), name + " 应通过"
        passed.append(name)
    for i in range(1, 6):
        name = "invalid-" + str(i)
        errs = list(VALIDATOR.iter_errors(load(name)))
        assert errs, name + " 应失败"
        expect_path, expect_keyword = INVALID_EXPECT[name]
        assert (path_of(errs[0]), errs[0].validator) == (expect_path, expect_keyword), name
        failed.append(name + " -> " + path_of(errs[0]) + " " + errs[0].validator)
    assert len(passed) == 5 and len(failed) == 5


def test_fixture_counts_and_isolation():
    """样例目录正好五合法五非法；每份非法样例与合法母版只差一个受测字段。"""
    assert sorted(p.stem for p in FIXTURES.glob("valid-*.json")) == ["valid-" + str(i) for i in range(1, 6)]
    assert sorted(p.stem for p in FIXTURES.glob("invalid-*.json")) == ["invalid-" + str(i) for i in range(1, 6)]
    mother = load("valid-1")
    diffs = {
        "invalid-1": lambda d: d["titles"],
        "invalid-2": lambda d: d["titles"],
        "invalid-3": lambda d: d["signup_block"]["link_placeholder"],
        "invalid-4": lambda d: d["sections"][2]["kind"],
        "invalid-5": lambda d: d["sections"][1]["body"],
    }
    for name, pick in diffs.items():
        doc = load(name)
        assert pick(doc) != pick(mother), name + " 与母版无差异"
        patched = copy.deepcopy(doc)
        if name in ("invalid-1", "invalid-2"):
            patched["titles"] = copy.deepcopy(mother["titles"])
        elif name == "invalid-3":
            patched["signup_block"]["link_placeholder"] = mother["signup_block"]["link_placeholder"]
        elif name == "invalid-4":
            patched["sections"][2]["kind"] = mother["sections"][2]["kind"]
        else:
            patched["sections"][1]["body"] = mother["sections"][1]["body"]
        assert not list(VALIDATOR.iter_errors(patched)), name + " 还原受测字段后仍失败"


# ---------- 长度与数量边界 ----------


@pytest.mark.parametrize("field,limit", [("summary", 120), ("lead", 300), ("cover_image_brief", 200)])
def test_top_level_length_boundary(field, limit):
    """顶层文本字段：等于上限通过，超过一字失败。"""
    doc = base()
    doc[field] = "资" * limit
    assert not list(VALIDATOR.iter_errors(doc))
    doc[field] = "资" * (limit + 1)
    err = only_error(doc)
    assert path_of(err) == field
    assert err.validator == "maxLength"


def test_title_length_boundary_counts_characters():
    """标题按字符计：64 个中文字通过，65 个中文字失败（不是按字节）。"""
    doc = base()
    doc["titles"][0] = "产业资源对接夜话" * 8
    assert len(doc["titles"][0]) == 64
    assert not list(VALIDATOR.iter_errors(doc))
    doc["titles"][0] = doc["titles"][0] + "会"
    err = only_error(doc)
    assert path_of(err) == "titles[0]"
    assert err.validator == "maxLength"


@pytest.mark.parametrize("field,limit", [("heading", 20), ("body", 1500)])
def test_section_length_boundary(field, limit):
    doc = base()
    doc["sections"][0][field] = "录" * limit
    assert not list(VALIDATOR.iter_errors(doc))
    doc["sections"][0][field] = "录" * (limit + 1)
    err = only_error(doc)
    assert path_of(err) == "sections[0]." + field
    assert err.validator == "maxLength"


def test_signup_text_boundary():
    doc = base()
    doc["signup_block"]["text"] = "报" * 200
    assert not list(VALIDATOR.iter_errors(doc))
    doc["signup_block"]["text"] = "报" * 201
    err = only_error(doc)
    assert path_of(err) == "signup_block.text"
    assert err.validator == "maxLength"


@pytest.mark.parametrize("count,keyword", [(2, "minItems"), (9, "maxItems")])
def test_sections_count_boundary(count, keyword):
    doc = base()
    if count == 2:
        doc["sections"] = doc["sections"][:2]
    else:
        while len(doc["sections"]) < count:
            doc["sections"].append({"heading": "补充小节", "kind": "other", "body": "补充说明。"})
    err = only_error(doc)
    assert path_of(err) == "sections"
    assert err.validator == keyword
    for n in (3, 8):
        ok = load("valid-3") if n == 8 else base()
        assert len(ok["sections"]) == n
        assert not list(VALIDATOR.iter_errors(ok))


# ---------- 枚举、封闭性与字段归属 ----------


def test_kind_enum_all_values():
    kinds = ["highlights", "speakers", "agenda", "signup", "notes", "other"]
    assert SCHEMA["properties"]["sections"]["items"]["properties"]["kind"]["enum"] == kinds
    for kind in kinds:
        doc = base()
        doc["sections"][0]["kind"] = kind
        assert not list(VALIDATOR.iter_errors(doc))
    doc = base()
    doc["sections"][0]["kind"] = "registration"
    err = only_error(doc)
    assert path_of(err) == "sections[0].kind"
    assert err.validator == "enum"


def test_additional_properties_false_everywhere():
    assert SCHEMA["additionalProperties"] is False
    assert SCHEMA["properties"]["sections"]["items"]["additionalProperties"] is False
    assert SCHEMA["properties"]["signup_block"]["additionalProperties"] is False
    assert SCHEMA["properties"]["lint_issues"]["items"]["additionalProperties"] is False
    cases = [
        (lambda d: d.update({"extra_top": "多写的字段"}), ""),
        (lambda d: d["sections"][0].update({"extra": 1}), "sections[0]"),
        (lambda d: d["signup_block"].update({"fee_amount": 4200}), "signup_block"),
        (lambda d: d["lint_issues"][0].update({"level": "warn"}), "lint_issues[0]"),
    ]
    for mutate, path in cases:
        doc = load("valid-4")
        mutate(doc)
        err = only_error(doc)
        assert path_of(err) == path
        assert err.validator == "additionalProperties"


def test_required_fields_and_optional_lint_issues():
    assert SCHEMA["required"] == ["titles", "summary", "lead", "sections", "signup_block", "cover_image_brief"]
    assert "lint_issues" not in SCHEMA["required"]
    doc = base()
    assert "lint_issues" not in doc
    assert not list(VALIDATOR.iter_errors(doc))
    del doc["summary"]
    err = only_error(doc)
    assert err.validator == "required"
    assert path_of(err) == ""


def test_fee_text_only_in_signup_block():
    """费用文案只允许出现在报名区块，其他层级写费用字段一律被封闭性拦下。"""
    doc = base()
    doc["fee_text"] = doc["signup_block"].pop("fee_text")
    err = only_error(doc)
    assert path_of(err) == ""
    assert err.validator == "additionalProperties"
    doc2 = base()
    doc2["sections"][0]["fee_text"] = "费用另计"
    err2 = only_error(doc2)
    assert path_of(err2) == "sections[0]"
    assert err2.validator == "additionalProperties"
    doc3 = base()
    del doc3["signup_block"]["fee_text"]
    assert not list(VALIDATOR.iter_errors(doc3))


def test_total_length_cap_not_in_schema():
    """全文 5000 字上限属于后置检查器：Schema 不实现，超长内容仍通过 Schema。"""
    raw = SCHEMA_PATH.read_text(encoding="utf-8")
    assert "5000" not in raw
    assert "maxProperties" not in raw
    doc = load("valid-3")
    for sec in doc["sections"]:
        sec["body"] = "会" * 1500
    total = sum(len(t) for t in doc["titles"]) + len(doc["summary"]) + len(doc["lead"])
    total += sum(len(s["heading"]) + len(s["body"]) for s in doc["sections"])
    total += len(doc["signup_block"]["text"]) + len(doc["cover_image_brief"])
    assert total > 5000
    assert not list(VALIDATOR.iter_errors(doc))


# ---------- 反向对照：把约束改松，检查必须变红 ----------


def test_titles_upper_bound_is_effective():
    """反向对照：去掉 maxItems 后，4 项标题会被放行——证明 AC1 的红是 maxItems 挣来的。"""
    loose = copy.deepcopy(SCHEMA)
    del loose["properties"]["titles"]["maxItems"]
    Draft202012Validator.check_schema(loose)
    relaxed = Draft202012Validator(loose)
    four = load("invalid-2")
    assert list(VALIDATOR.iter_errors(four)), "原 Schema 必须拦下 4 项"
    assert not list(relaxed.iter_errors(four)), "去掉上界后应放行 4 项"


def test_link_const_is_effective():
    """反向对照：把 const 换成普通 string 后，错误记号会被放行。"""
    loose = copy.deepcopy(SCHEMA)
    loose["properties"]["signup_block"]["properties"]["link_placeholder"] = {"type": "string"}
    Draft202012Validator.check_schema(loose)
    relaxed = Draft202012Validator(loose)
    bad = load("invalid-3")
    assert list(VALIDATOR.iter_errors(bad)), "原 Schema 必须拦下错误记号"
    assert not list(relaxed.iter_errors(bad)), "去掉常量约束后应放行"


def test_closed_objects_are_effective():
    """反向对照：顶层允许额外字段后，多写的字段会被放行。"""
    loose = copy.deepcopy(SCHEMA)
    loose["additionalProperties"] = True
    Draft202012Validator.check_schema(loose)
    relaxed = Draft202012Validator(loose)
    doc = base()
    doc["extra_top"] = "多写的字段"
    assert list(VALIDATOR.iter_errors(doc))
    assert not list(relaxed.iter_errors(doc))


# ---------- 网关注册桩 ----------


def test_gateway_registration_stub():
    """把 Schema 登记到网关注册表桩，回读内容与本地文件逐字节一致。"""
    proc = subprocess.run(
        ["node", str(ROOT / "tools" / "ops" / "register_schema.mjs"),
         "--schema", str(SCHEMA_PATH), "--readback"],
        capture_output=True, text=True, encoding="utf-8", cwd=str(ROOT), timeout=120,
    )
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout)
    assert payload["status"] == 200
    assert payload["feature_code"] == "ops.wechat"
    assert payload["version"] == "ops.wechat.v1"
    assert payload["readback_match"] is True
    assert payload["registered_schema"] == SCHEMA


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))