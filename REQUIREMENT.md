# REQUIREMENT — #2432 【S5-OPS-017】会员空间平台 · 公众号推文输出 Schema：标题候选、摘要与分节正文

- pid: 2432
- 标题: 【S5-OPS-017】会员空间平台 · 公众号推文输出 Schema：标题候选、摘要与分节正文
- 类别 / 难度: ml / easy
- 金额: 4200（escrow_amount=4200, 托管=funded）
- 参考价: 6000
- 截止: 2026-12-28T15:59:59（assignment_deadline=2026-12-12T01:07:07.165327，hand_in_window_hours=72）
- 交付渠道: platform_only（repo_visibility=public）
- 当前交付版本: 无；latest_delivery_status=无
- 返修次数: 0 / 上限 3
- 平台 URL: null

## acceptance_criteria（原文逐条）

- 1. titles 为 2 项或 4 项的样例校验失败（单元测试）
- 2. link_placeholder 不是 {{signup_link}} 的样例校验失败（单元测试）
- 3. 5 份合法样例全部通过、5 份非法样例全部失败（测试输出）
- 4. Schema 通过 draft 2020-12 元模式校验

## description（全文原文）

【项目背景】客户是一家商务会员空间（约 100 家会员企业），正在从「场地运营方」升级为「产业资源连接平台」（下称「会员空间平台」）：会员数据中台与 CRM、知识库与 SOP 工作台、资源对接与商机流转、招商业务员工作台、微信小程序会员端、官网、管理驾驶舱，以及一组 AI 辅助工具。系统私有化部署在客户自有云账号，数据主权归客户。第一期共 30 周、6 个阶段，拆成 1500 个独立工单，本单是其中之一，由核心团队统一验收、集成。
【统一技术约定】后端 Python 3.11+ / FastAPI / SQLAlchemy 2 / Alembic / PostgreSQL 16（pgvector）/ Redis；工作台前端 React + TypeScript + TDesign；小程序为微信原生 + TypeScript + TDesign 小程序组件。业务表统一含 id(UUID)、org_id、site_id、created_at、created_by、updated_at、deleted_at（软删除）；金额一律以「分」存整数；配置与密钥只从环境变量读取；不得引入向境外发送数据的第三方 SDK；依赖其他工单的接口时，用接口桩或 mock 先行，并在 README 写明对接点。
【数据与保密】只用虚构的测试数据，不得使用任何真实个人信息或企业信息；交付物中不出现客户名称；本单信息仅用于完成本单。
【交付方式】代码：GitHub 仓库或 PR 链接（私有仓库请邀请审核），附 README（运行与测试方法）和测试结果；设计：Figma 链接或源文件；文档：Markdown、Word 或 PDF。
【所属阶段】Stage v AI 辅助工具 · 模块：运营辅助（方案、文案、会后总结）
【本单范围】编写 schemas/ops/wechat_article.v1.json（draft 2020-12）并登记到网关 Schema 注册表。字段：titles（正好 3 项，每项 ≤64 字）、summary（≤120 字）、lead（≤300 字）、sections（3–8 项，每项 heading ≤20 字、kind 取值 highlights / speakers / agenda / signup / notes / other、body ≤1500 字）、signup_block（text ≤200 字、link_placeholder 固定为 {{signup_link}}，用 const 约束）、cover_image_brief（≤200 字，仅给设计师参考的文字描述）、顶层可选 lint_issues（系统写入，模型不输出）；所有对象 additionalProperties=false。全文总字数上限 5000 字由后置检查器负责，Schema 中不重复实现，在字段说明里注明。附 5 份合法与 5 份非法的虚构样例。Schema 校验通过的内容只进入复核队列，不得直接对外发送；AI 不计算金额，费用只能由报名区块原样引用 fee_text；样例全部虚构。
【交付物】Schema 文件、字段说明表、5 份合法与 5 份非法虚构样例、校验测试
【依赖】S5-GW（模型网关与 AI 复核队列）（可先用接口桩或 mock）

## acceptance_examples

[]

## tool_hints（可选提示，非必需）

treg.to 目录里的第三方数据工具提示；ClawHunt 不运行/不背书。本单不强制使用，按需自行判断。
