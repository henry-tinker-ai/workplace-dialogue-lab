# 证据索引

> **状态：未填充。** 数据治理口径以 `DATA-GOVERNANCE.md` 为准。
> **默认 `features-only`：本表不存放逐字原话。** 风格特征挂 `utterance_id` 锚点，不挂引语。

## 一、为什么不存原话

本机会话记录、工具结果、团队 inbox 均持久化且可被 `conversation_search` 检索；agent-hub 每小时 commit+push 且有每日备份；本机还是 iOA 纳管设备含 DLP 审计副本。这些 host 自动写入的运行时文件与备份链使**事后彻底擦除几乎不可完整实现**。因此**主防线前移到喂入前**：用户在自己侧（最好非纳管设备）完成去标识化，喂进来的已是占位符化 / 风格特征化文本。

不要写「会话内临时用、不落盘」——那是幻觉。会话内引用合法，但必须 DISCLAIMER 知情同意前置。

## 二、等级（A 级不重定义）

**来源标注定稿（AGENTS.md §5 四级）**：`原始对话` / `人工确认` / `agent 摘要` / `推测·待核实`。默认 `features-only` 下 `原始对话` 不入库，仅指用户拿 `utterance_id` 回自己侧语料核对。

| 优先级 | 对应来源标注 | 能否单独支撑解码结论 |
|---|---|---|
| A | `人工确认`（用户明确确认的高层画像） | 能 |
| B | `agent 摘要` + `推测·待核实`（特征化文本归纳） | 能，需标注 |
| C | `推测·待核实` + 「非语料证据」 | 不能，仅作备选解读 |

A/B/C 仅作置信度排序，**不是**铸镜 A/B/C 的「一手原文 / 权威二手 / 弱推断」（含 ISBN、出版社、中外双源，不贴合私人聊天语料）。不把「会话内已核」硬拔成 A。推测必须写「待确认」，不得写成事实。负面判断不得只有 C 级；数字核不到就不写。

AGENTS.md 与用户级 MEMORY.md 中「上传 / 发布 / 权利性动作前需同意」是**用户个人工作约定、同意前置的设计先例**，不是 WorkBuddy 平台规范，也不涉及第一人称形态。

## 三、一等字段

| 字段 | 含义 |
|---|---|
| `utterance_id` | 发言稳定序号锚点；用户可拿它回自己侧语料核对，WorkBuddy 侧不存原文 |
| `speaker_id` | 说话人代号，不用真名 |
| `speaker_role` | 身份 / 职级（显式字段，解 authority blindness） |
| `is_third_party` | 为 true 且 `consent_scope` 不含 third_party 时，连会话内引用也默认不做，只用于统计量 |
| `consent_scope` | 该条材料的授权范围 |
| `source_type` | chat / artifact（邮件、周报、纪要）/ screenshot |
| `context_turns` | 前后话轮数（用于上下文推理，不含逐字内容） |
| `redaction_log` | 已做的占位符化 / 泛化操作记录 |

`utterance` 字段**不存逐字**，只存占位符化 / 特征化文本。

## 四、索引表

| utterance_id | 等级 | speaker_id | speaker_role | is_third_party | consent_scope | source_type | context_turns | claim_abstract | redaction_log | confirmed_by | confirmed_at |
|---|---|---|---|---|---|---|---|---|---|---|---|
| （待填） |  |  |  |  |  |  |  |  |  |  |  |  |

- **统一锚点 ID 为 `utterance_id`**（格式 `U-<NNNN>`）。历史文档中的 `evidence_id` 一律视作同义别名，**不另建编号体系、不并存两套 ID**。编造 ID 视为不合格输出。
- `claim_abstract` 写归纳后的风格特征，不写原话、不写可识别的姓名/公司/金额。

## 五、可选高保真模式（默认关闭）

`verbatim-authorized`：仅用户**明确知情授权** + 在**非纳管设备**完成去标识化后，才在包外建原话文件。包内仍只有 `utterance_id` 指针，且该文件受 `ERASE-LIST.md` 第 1 类覆盖。**默认不建。**

## 六、写入纪律

- 每条结论必须可溯源到本表；无依据推断写进 `conflicts.md`，不写进 `PERSONA.md`。
- 新语料入库前把本画像目录快照到同目录 `versions/<时间戳>/`，保留可回滚点。
- 删除按 `ERASE-LIST.md` 九类逐项核对。本机启用安全删除（备份 + 审计日志），**删除主文件不等于删除数据**；且这是补充防线，不是主防线。
