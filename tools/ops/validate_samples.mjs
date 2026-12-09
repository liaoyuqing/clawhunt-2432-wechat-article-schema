#!/usr/bin/env node
// 用 Node 侧再跑一遍十份样例，给出每份的通过/失败与失败路径（与 pytest 结论互为交叉验证）。
// 这里只做 Schema 结构与逐字段约束的等价判定，不引入第三方依赖。
// 用法：node tools/ops/validate_samples.mjs
import fs from 'node:fs';
import path from 'node:path';

const root = process.cwd();
const schema = JSON.parse(fs.readFileSync(path.join(root, 'schemas/ops/wechat_article.v1.json'), 'utf8'));
const dir = path.join(root, 'fixtures/ops/wechat');
const len = (s) => Array.from(s).length;

function walk(value, node, at, out) {
  if (Object.prototype.hasOwnProperty.call(node, 'const') && JSON.stringify(value) !== JSON.stringify(node.const)) {
    out.push({ path: at, keyword: 'const' });
  }
  if (node.enum && !node.enum.some((v) => JSON.stringify(v) === JSON.stringify(value))) {
    out.push({ path: at, keyword: 'enum' });
  }
  if (node.type === 'string') {
    if (typeof value !== 'string') { out.push({ path: at, keyword: 'type' }); return; }
    if (node.minLength !== undefined && len(value) < node.minLength) out.push({ path: at, keyword: "minLength" });
    if (node.maxLength !== undefined && len(value) > node.maxLength) out.push({ path: at, keyword: "maxLength" });
    return;
  }
  if (node.type === 'array') {
    if (!Array.isArray(value)) { out.push({ path: at, keyword: "type" }); return; }
    if (node.minItems !== undefined && value.length < node.minItems) out.push({ path: at, keyword: "minItems" });
    if (node.maxItems !== undefined && value.length > node.maxItems) out.push({ path: at, keyword: "maxItems" });
    value.forEach((item, i) => walk(item, node.items, at + "[" + i + "]", out));
    return;
  }
  if (node.type === 'object') {
    if (value === null || typeof value !== 'object' || Array.isArray(value)) { out.push({ path: at, keyword: 'type' }); return; }
    for (const req of node.required || []) {
      if (!Object.prototype.hasOwnProperty.call(value, req)) out.push({ path: at, keyword: "required", missing: req });
    }
    for (const [k, v] of Object.entries(value)) {
      const child = (node.properties || {})[k];
      if (!child) {
        if (node.additionalProperties === false) out.push({ path: at, keyword: "additionalProperties", property: k });
        continue;
      }
      walk(v, child, at ? at + "." + k : k, out);
    }
  }
}

const rows = [];
for (const name of fs.readdirSync(dir).filter((f) => f.endsWith(".json")).sort()) {
  const doc = JSON.parse(fs.readFileSync(path.join(dir, name), 'utf8'));
  const out = [];
  walk(doc, schema, '', out);
  rows.push({
    fixture: name,
    expected: name.startsWith("valid-") ? "pass" : "fail",
    result: out.length ? "fail" : "pass",
    errors: out.map((e) => e.path + " " + e.keyword),
  });
}
const ok = rows.every((r) => r.expected === r.result);
for (const r of rows) {
  process.stdout.write([r.fixture, r.expected, r.result, r.errors.join(" | ")].join(String.fromCharCode(9)) + String.fromCharCode(10));
}
process.stdout.write("MATCH_EXPECTATION=" + ok + String.fromCharCode(10));
process.exitCode = ok ? 0 : 1;