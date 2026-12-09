#!/usr/bin/env node
// 把公众号推文 Schema 登记到模型网关的 Schema 注册表（当前为接口桩）。
// 用法：node tools/ops/register_schema.mjs --schema schemas/ops/wechat_article.v1.json --readback
// 输出：一行 JSON，含 status / feature_code / version / digest / readback_match / registered_schema。
import fs from 'node:fs';
import path from 'node:path';
import { putSchema, getSchema } from './gateway_stub.mjs';

function argOf(name, fallback) {
  const i = process.argv.indexOf(name);
  return i >= 0 && process.argv[i + 1] ? process.argv[i + 1] : fallback;
}
const has = (name) => process.argv.includes(name);

const schemaPath = path.resolve(argOf('--schema', 'schemas/ops/wechat_article.v1.json'));
const featureCode = argOf('--feature-code', 'ops.wechat');
const version = argOf('--version', 'ops.wechat.v1');
const persistPath = path.resolve(argOf('--registry', '.cache/gateway-registry.json'));
const schema = JSON.parse(fs.readFileSync(schemaPath, 'utf8'));

const put = putSchema({ featureCode, version, schema, persistPath });
if (put.status !== 200) {
  process.stdout.write(JSON.stringify({ ...put, readback_match: false }) + String.fromCharCode(10));
  process.exitCode = 1;
} else {
  const back = getSchema({ featureCode, version, persistPath });
  const same = JSON.stringify(back.schema) === JSON.stringify(schema);
  const out = {
    status: put.status,
    feature_code: featureCode,
    version,
    digest: put.digest,
    schema_path: path.relative(process.cwd(), schemaPath).split(path.sep).join("/"),
    readback_status: back.status,
    readback_match: has("--readback") ? same : null,
  };
  if (has("--readback")) out.registered_schema = back.schema;
  process.stdout.write(JSON.stringify(out) + String.fromCharCode(10));
  process.exitCode = same || !has("--readback") ? 0 : 1;
}