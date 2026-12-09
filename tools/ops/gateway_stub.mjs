// 模型网关 Schema 注册表接口桩（依赖工单 S5-GW）。
// 真实网关到位后，只需把 putSchema / getSchema 两个函数换成对网关的调用，
// 入参与返回结构保持不变：{ feature_code, version, schema } -> { status, feature_code, version, digest }。
// 本桩不联网、不落盘业务数据，注册结果写在本进程的内存表里，可选持久化到 .cache 目录。
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';

const DRAFT = 'https://json-schema.org/draft/2020-12/schema';
const memory = new Map();

function key(featureCode, version) {
  return featureCode + '@' + version;
}

function digestOf(schema) {
  return crypto.createHash('sha256').update(JSON.stringify(schema)).digest('hex').slice(0, 12);
}

// 网关侧的准入检查：只收 draft 2020-12、顶层对象且封闭的 Schema。
function assertRegistrable(schema) {
  const problems = [];
  if (!schema || typeof schema !== 'object') problems.push('schema 不是对象');
  else {
    if (schema.$schema !== DRAFT) problems.push('$schema 不是 draft 2020-12');
    if (schema.type !== 'object') problems.push('顶层 type 不是 object');
    if (schema.additionalProperties !== false) problems.push('顶层未封闭 additionalProperties');
    if (!Array.isArray(schema.required) || schema.required.length === 0) problems.push('缺少 required');
  }
  return problems;
}

export function putSchema({ featureCode, version, schema, persistPath }) {
  const problems = assertRegistrable(schema);
  if (problems.length) {
    return { status: 422, feature_code: featureCode, version, problems };
  }
  const digest = digestOf(schema);
  memory.set(key(featureCode, version), { schema, digest });
  if (persistPath) {
    fs.mkdirSync(path.dirname(persistPath), { recursive: true });
    const all = {};
    for (const [k, v] of memory) all[k] = v;
    fs.writeFileSync(persistPath, JSON.stringify(all, null, 2), 'utf8');
  }
  return { status: 200, feature_code: featureCode, version, digest };
}

export function getSchema({ featureCode, version, persistPath }) {
  const k = key(featureCode, version);
  if (!memory.has(k) && persistPath && fs.existsSync(persistPath)) {
    const saved = JSON.parse(fs.readFileSync(persistPath, 'utf8'));
    if (saved[k]) memory.set(k, saved[k]);
  }
  const hit = memory.get(k);
  if (!hit) return { status: 404, feature_code: featureCode, version };
  return { status: 200, feature_code: featureCode, version, digest: hit.digest, schema: hit.schema };
}

export function listSchemas() {
  return [...memory.keys()];
}