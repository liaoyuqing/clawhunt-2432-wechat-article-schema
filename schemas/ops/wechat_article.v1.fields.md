# 字段说明表 · 公众号推文输出 v1

Schema 文件：`schemas/ops/wechat_article.v1.json`（draft 2020-12，`$id` 为 `urn:member-space:ops:wechat_article:v1`）。
注册版本：`ops.wechat.v1`，特征码 `ops.wechat`。

## 一、顶层字段

| 字段 | 类型 | 必填 | 约束 | 谁写入 | 校验责任方 |
| --- | --- | --- | --- | --- | --- |
| `titles` | array&lt;string&gt; | 是 | 正好 3 项（`minItems=3` 且 `maxItems=3`）；每项 1–64 字 | 模型 | Schema |
| `summary` | string | 是 | 1–120 字 | 模型 | Schema |
| `lead` | string | 是 | 1–300 字 | 模型 | Schema |
| `sections` | array&lt;object&gt; | 是 | 3–8 项（`minItems=3`、`maxItems=8`） | 模型 | Schema |
| `signup_block` | object | 是 | 见第三节 | 模型 + 运营配置 | Schema |
| `cover_image_brief` | string | 是 | 1–200 字，仅给设计师参考的文字描述 | 模型 | Schema |
| `lint_issues` | array&lt;object&gt; | 否 | 顶层可选，元素见第四节 | **系统写入，模型不输出** | Schema（结构）+ 后置检查器（内容） |

顶层 `additionalProperties: false`，未列出的字段一律拒绝。

## 二、sections 元素

| 字段 | 类型 | 必填 | 约束 | 谁写入 | 校验责任方 |
| --- | --- | --- | --- | --- | --- |
| `heading` | string | 是 | 1–20 字 | 模型 | Schema |
| `kind` | string | 是 | 枚举六值：`highlights` / `speakers` / `agenda` / `signup` / `notes` / `other` | 模型 | Schema |
| `body` | string | 是 | 1–1500 字 | 模型 | Schema |

section 对象 `additionalProperties: false`。

## 三、signup_block

| 字段 | 类型 | 必填 | 约束 | 谁写入 | 校验责任方 |
| --- | --- | --- | --- | --- | --- |
| `text` | string | 是 | 1–200 字 | 模型 | Schema |
| `link_placeholder` | string | 是 | `"const": "{{signup_link}}"`，严格等于该常量，不接受任何其他写法 | 模型（照抄常量） | Schema |
| `fee_text` | string | 否 | 1–120 字；存在时必须原样引用运营配置的费用文案 | 运营配置原样引用 | Schema（长度）+ 后置检查器（与配置逐字一致） |

`signup_block` 对象 `additionalProperties: false`。**费用字段只允许出现在报名区块**：
把 `fee_text` 写到顶层或 section 里会被封闭性拒绝（用例 `test_fee_text_only_in_signup_block`）。
AI 不计算金额，也不做币种、折扣、税费换算；金额的来源是运营配置，模型只能原样搬运文案。

## 四、lint_issues 元素

| 字段 | 类型 | 必填 | 约束 | 谁写入 | 校验责任方 |
| --- | --- | --- | --- | --- | --- |
| `code` | string | 是 | 非空字符串，检查项编码 | 后置检查器 | Schema |
| `message` | string | 是 | 非空字符串，检查项说明 | 后置检查器 | Schema |

元素对象 `additionalProperties: false`。该字段由系统在复核阶段写入，模型输出里不应包含；
Schema 只做结构校验，不判断内容是否由系统产生。

## 五、长度口径

- 所有长度一律按 **字符** 计（JSON Schema `maxLength` 统计 Unicode 码点），不是字节数。
  64 个中文字通过、65 个中文字失败，用例 `test_title_length_boundary_counts_characters` 给出对照。
- 边界值：`titles` 3 项；每项 64 字；`summary` 120；`lead` 300；`sections` 3–8 项；
  `heading` 20；`body` 1500；`signup_block.text` 200；`fee_text` 120；`cover_image_brief` 200。
- `minLength: 1` 是本 Schema 附加的非空约束，工单只规定上限；空标题、空正文对排版无意义，故一并拒绝。

## 六、由后置检查器负责、Schema 不实现的部分

| 事项 | 原因 | 责任方 |
| --- | --- | --- |
| **全文总字数上限 5000 字** | 跨字段求和，JSON Schema 无法表达；工单明确要求不在 Schema 内重复实现 | 后置检查器 |
| 费用文案与运营配置逐字一致 | 需要读取运营配置，Schema 拿不到外部数据 | 后置检查器 |
| 敏感词、真实企业与个人信息识别 | 需要词库与业务上下文 | 后置检查器 + 人工复核 |
| 标题候选之间的重复度、与正文的一致性 | 语义判断 | 后置检查器 + 人工复核 |

因此存在「Schema 通过但全文超 5000 字」的内容：这是预期分工，不是漏洞。
用例 `test_total_length_cap_not_in_schema` 构造了一份八小节各 1500 字、总字数远超上限的内容，断言它仍通过 Schema，
并断言 Schema 文本里不含总字数上限的实现。`tools/ops/length_report.py` 输出每份样例的总字数与是否越线。

## 七、下游约定

- Schema 校验通过的内容**只进入人工复核队列**，不得直接对外发送。
- 报名地址由渲染层按固定记号替换，Schema 只保证记号写法正确，不校验地址可达性。
- 网关注册表按 `feature_code=ops.wechat`、`version=ops.wechat.v1` 存放本 Schema，
  注册脚本 `tools/ops/register_schema.mjs`，接口桩 `tools/ops/gateway_stub.mjs`（依赖工单 S5-GW 到位后替换两个函数即可）。