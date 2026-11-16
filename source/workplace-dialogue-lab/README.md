# 职场对话透镜（workplace-dialogue-lab）

## 快速开始

**从专家中心装，不用命令行。** WorkBuddy → 专家·技能·连接器 → 专家 → 搜「职场对话透镜」→ 打开卡片 → 召唤。装完是空模板，发「打开菜单」即可查看入口。通用解码与陪练无需另外安装软件。画像功能依赖 WorkBuddy 能定位当前专家、取得当前任务标识，并调用带 SQLite 的 Python 3.9 或更新版本；运行工具不可用时会标注「画像：未使用｜通用」。

装好之后：

- **先试用**　选择「日常使用」，再选「合成示例」或「通用」，开始解码或陪练。
- **训练画像**　单独开一个训练会话，选定画像后提供去标识化特征。预览草稿并确认发布，再开日常会话选中它。
- **日常使用**　每个会话固定一个画像版本。需要切换时从统一入口新建任务。反馈先进入该画像的待审队列。
- **用完整提示重跑**　对解码或陪练结果不满意时，直接说「用完整提示重跑」。这次会加载对应模式的完整参考。
- **分享**　选择已发布的协作建议，核对指定受众与全文，确认授权后导出本地 Markdown。

画像与会话数据保存在本机 `.dialogue-runtime/`，导出的协作建议保存在本机 `.share-exports/`，两者都不进包。下文第四节讲安装与分层；第五、六节是数据治理与验收口径；第七节起是技术备注、维护与出处。


## 旧版操作参考

以下流程适用于 v0.3.x，供回退版本或维护脚本排错时参考。

做两件**互斥**的事：解读职场消息的潜台词（第三人称），以及模拟对方陪练话术（第一人称、强制标注模拟）。

**当前状态：空模板。不含任何真实聊天记录、真人姓名、公司名或逐字原文。** 9 个数据文件全是「未填充」骨架，`ACTIVE_PROFILE` 为 `# UNSET`。数据治理权威口径见 `DATA-GOVERNANCE.md`。

**先读哪份**：安装看第四节（商店版 / 定制版 / 维护者三条路径）；**准备素材看 `MATERIALS-GUIDE.md`**（要喂什么、怎么脱敏、什么不要给）；数据治理看 `DATA-GOVERNANCE.md`；旧版手动流程与报错对照看 `SETUP-FOR-FRIEND.md`。

## 用途声明

职场对话透镜仅用于向上管理、推进项目、提升工作效率和改善职场关系。请用它练习澄清目标、对齐进度、提出风险和协商下一步。禁止用于拍马屁、窥探隐私、冒充他人或私下给人贴标签。

## 一、这不是什么

- 不是本人，不声称克隆或代表本人，不声称知道本人真实想法。
- 不是读心术。语用推理有已知上限（DiPlomat benchmark 上最好的模型 PIR 仍 < 0.70）。输出强制带 `utterance_id` 依据锚点 + 置信度 + 2-3 种可能解读 + 人工纠错回路。
- 不是人事 / 绩效 / 法律判断工具，输出不得当作事实证据。
- 不产出任何冒充对方向第三方发言的内容。完整边界见 `DISCLAIMER.md`。

## 二、两个模式

| 说这句 | 进入 | 你会拿到 |
|---|---|---|
| `解码：` + 粘一条他发来的消息 | DECODE（第三人称分析） | 置信度、2-3 解及锚点、权力/情绪信号、风险点、2-3 条不同语气的推荐回复（标代价）、需补的上下文 |
| `陪练：我想跟他说……` | SPARRING（第一人称模拟） | 每轮显著标注「模拟 · 非本人原话」的台词，用于私下试话术 |
| `画像体检` | DECODE 审计分支 | 证据不足的结论清单 + 该补哪类特征化语料 + 核不到清单 |
| `切换画像 <代号>` / `画像列表` / `当前画像` | 指针操作 | 由脚本校验并切换；切换后新建会话 |
| `出戏` / `退出` | 退回本体 | 一句话简报「刚才那段是模拟」 |

两个模式规则互斥：解码禁止脑补，陪练必须合理生成。Agent MD 只做路由；两份极简 SKILL.md 常驻，完整规则在各自 `references/*-protocol.md`，**任一时刻只读一份**。每轮输出带 `【解码】` 或 `【陪练 · 模拟】` 模式头。

**画像未导入时**，两个模式都会明说「画像尚未导入」，只给通用框架，不假装已蒸馏。

## 三、目录

```
.codebuddy-plugin/plugin.json        专家元数据
agents/workplace-dialogue-lab.md     路由 + 共享纪律（不含人格设定）
ACTIVE_PROFILE                       画像指针，单行只存代号，模板态为 # UNSET
skills/dialogue-decoder/             极简 SKILL.md + decode-protocol.md + output-template.md
skills/dialogue-sparring/            极简 SKILL.md + spar-protocol.md
templates/profile/                   9 个空白数据模板 + README（只作复制源）
scripts/                             init_profile / export_template / install / install_release / session_runtime / package_checks
.profiles/<代号>/                    ← 你的画像数据（点号开头，打包自动跳过）
.dialogue-runtime/                   ← 会话状态库 sessions.sqlite3（点号开头，不进包）
.export-denylist                     敏感词黑名单，导出时阻断（不进包）
.export-target                       本机导出目录偏好（不进包）
CHANGELOG.md                         版本记录
DATA-GOVERNANCE.md                   数据治理单一真源（12 节）
DISCLAIMER.md                        免责声明与禁止用途（含知情同意必写条款）
ERASE-LIST.md                        right-to-erase 九类删除清单
```

### 三个关键机制

1. **点号目录是隔离边界**。`.profiles/`、`.dialogue-runtime/`、`.export-denylist`、`.export-target` 全部以点号开头，`export_template.py` 与平台打包都会跳过。你的画像与分析状态**天然不进导出 zip**。这是隔离机制，不是巧合——不要为了"方便"把它们改成不带点号的名字。
2. **`templates/profile/` 只作复制源**。Agent 永不读取它。直接改 templates 会让下次初始化带上上次的残留。
3. **路径基准是包根**，不是 SKILL.md 所在目录。`.profiles/<代号>/` 若按 SKILL 目录解析，会落到 `skills/dialogue-decoder/.profiles/` 这个不存在的路径。两份 SKILL.md 与 Agent MD 都写死了这条。

## 四、安装与分层

分三层，按身份选，不要混。

### 4.1 商店版（普通使用者，默认路径）

从专家中心装，零命令。装完是空模板：`ACTIVE_PROFILE` 为 `# UNSET`，无画像、无会话库、无任何真实材料。

验证：新开会话，发 `当前画像`。返回画像代号即正常；返回「画像尚未导入」也正常（还没建画像）。

建画像有两条路：让专家自己在训练会话里引导你，或跑 `python3 scripts/init_profile.py <代号>`。代号只能是小写字母、数字、下划线、连字符，1-32 位，**不要用真名拼音首字母**。

### 4.2 定制版（叠加层，zip 或交接词）

定制层建立在商店版之上，只提供**口吻与偏好**，不改动数据层。两种交付形态：

| 形态 | 适用 | 做法 |
|---|---|---|
| **交接词** | 目标机已装商店版，只需一段指令 | 把定制指令粘给目标机上的 WorkBuddy 会话，由它写入定制层 |
| **zip** | 目标机未装、或需要可回滚 | 解压后打开 `install-macos.command` / `install-windows.cmd`，或 `python3 scripts/install_release.py --zip <路径>` |

**定制层不许碰这五样**，碰了就会破坏底座的不变量：

1. `.profiles/` —— 画像数据。定制层只读不写，否则一台机器的画像会被带到另一台。
2. `ACTIVE_PROFILE` —— 指针。`install_release.py` 在「已有安装」时会主动跳过它，定制包若强行覆盖，会把人指向不存在的画像。
3. `.dialogue-runtime/` —— 会话状态库（`sessions.sqlite3`）。跨机复制会造成画像版本错配。
4. `.export-denylist` —— 敏感词黑名单。定制层可以**追加**，不可以删减。
5. `RELEASE_FILES` 清单外的文件 —— `package_checks.py` 定义了发行清单，多加文件会让导出自检失败。

正确的叠加位置：`skills/*/references/` 下新增只读参考文件，或 `agents/` 里的措辞层。**加文件，不改骨架。**

### 4.3 维护者（本机开发）

```bash
cd ~/.workbuddy/plugins/marketplaces/my-experts/plugins/workplace-dialogue-lab
python3 scripts/install.py            # 自检
python3 scripts/package_checks.py     # 发行清单校验
python3 scripts/export_template.py    # 出 zip（导出前自动跑断言）
```

`export_template.py` 是唯一的出包入口，它会在写 zip 前跑阻断级断言：无 `.profiles/`、无 `.dialogue-runtime/`、指针为 `# UNSET`、无本机绝对路径、无 `.export-denylist` 命中词。任一失败即不出包。

> 旧版（v0.3.x）的手动解压 + `init_profile.py` + `install.py --register` 流程仍在 `SETUP-FOR-FRIEND.md` 保留，供回退排错。**新装不要走那条路径。**


## 五、数据治理（v0.5.1 口径）

**会话不是临时的。** 即使一个字的聊天原文都没贴，`~/.workbuddy/projects/` 下仍会落会话记录与工具结果（本机实测到 MB 级），可被 `conversation_search` 长期检索；团队 inbox 亦持久化；若本机装有 agent-hub 类自动同步，产物还可能每小时 commit+push 出机；企业纳管设备另有 DLP 审计副本。这些 host 自动写入的运行时文件与备份链使**事后彻底擦除几乎不可完整实现**。

因此**主防线前移到喂入前**：

1. 用户在自己侧（**最好非纳管设备**）完成去标识化，喂进来的已是占位符化 / 风格特征化文本；逐字原话不进会话。
2. 只有一台机器时，降级为「只贴特征化文本，一个原话片段都不贴」。
3. WorkBuddy 侧不做批量脱敏；pandas + 自写正则只做格式兜底。
4. 默认 `features-only`：包内包外都不建原话库；A 级不重定义，如实标 `人工确认` / `agent 摘要 · 待核实`。风格特征挂 `utterance_id` 锚点，用户可拿 ID 回自己侧核对。
5. 保真度等价替代：量化特征库、特征覆盖率 / 锚点可核验率、用户确认过的脱敏成对示例、锚点化 A/B 盲测。
6. right-to-erase 九类是**补充防线**，不承诺「一键彻底删除」。
7. 不上传资料库、不启用任何自动归集通道（`knowledge_search` / space-library / `library_upload` / agent-mail / `im_*` 全部排除）。依据是授权 + 第三人隐私 + 纳管设备 + 交叉污染，**不是 L2 自动判违规**（L2 硬停仅由 secrets 触发）。

## 六、阶段与验收

| 阶段 | 动作 | 验收点 |
|---|---|---|
| S0 | **前置确认**：知情同意条款、材料是否适合在这台设备处理、**避开 agent-hub 自动同步/备份目录且不按惯例为本任务建任务目录**、代号与关系职级（抽象描述）、20-30 条**特征化**语料、2-3 个带已知后续结果的标注锚点、敏感内容黑名单、删除是否覆盖 versions/corrections | 书面确认后才进入 S1 |
| S1 | 用户侧去标识化；WorkBuddy 侧仅做格式兜底；群聊第三人收紧为「只用于统计量」 | 抽样 20 条说话人归属 100% 正确；无姓名/公司/手机号/金额残留；无逐字原话入会话 |
| S2 | 画像蒸馏（结构化字段、三重验证、矛盾保留、`utterance_id` 锚点） | 每条结论可溯源；用户做 10 条「像不像」盲评，不像的落 `corrections.md` |
| S3 | 建包 + validate + register | 校验零 error；专家中心打开确认可见（不凭脚本成功断言 UI 可见） |
| S4 | 特征化题面 A/B 盲测 10-15 题 + 陪练 5 轮盲评 + 反事实测试 | `FIDELITY.md` 记录特征覆盖率 / 锚点可核验率；**不承诺准确读出潜台词** |
| S5 | 增量演化 | delta 合并不覆盖；版本快照可回滚 |

截图入口**默认不用**：手工导出 CSV/TXT/Markdown + 粘贴文本。截图需人工转写，或依赖多模态读图（可用性需按机器实测）。纳管环境下上传含聊天内容的截图本身即触发 DLP 审计风险。

## 七、技术实现备注

- 无模型微调、无 GPU、无外部 API。纯 Prompt + 结构化语料工程。
- 无第三方脱敏 / OCR 依赖。若机器缺 pandas / Pillow，`scripts/` 只用标准库实现，不阻塞安装。
- `agent` frontmatter **不声明 `skills: []`**：官方 `agent-md-spec.md` 将其列为可选的「启动时预加载」。不预加载避免两份互斥 SKILL.md 同时常驻。`plugin.json` 的 `skills[]` 已声明两个目录供平台发现。
- 加载分层已落地（不是降级方案）：两份 SKILL.md 是极简路由声明，完整互斥规则在 `references/decode-protocol.md` 与 `references/spar-protocol.md`，由当前模式按需读取其中一份。若两份 SKILL.md 仍同时注入，以 Agent 路由判定的当前模式为准，另一份全部指令视为未激活，不触发死锁。
- 包目录名是 `.codebuddy-plugin/`，不是官方 `SKILL.md` 里写的 `.workbuddy-plugin/`。以 `validate_expert.py:290` 与全部已安装包的实际落盘为准，官方文档该处陈旧。
- `quickPrompts` 固定 3 个：`validate_expert.py:179-182` 强制为 error；`displayDescription.zh` 40-50 字为 warn；`defaultInitPrompt` 须等于 `quickPrompts[0]`。
- 验收按**官方**口径：`expert-manager/SKILL.md` 构建铁律 + `validate_expert.py`。铸镜包内 `plugin_check.py` 是原作者自用自检（≤100 字、不查 quickPrompts 数量），**不是官方规则**；内置铸镜包自身 quickPrompts 为 5 个、描述超 50 字，只作方法论参照，不作格式样板。
- `package_expert.py` 会先跑 `validate_expert`。因此**维护者**出包时包必须先在 `my-experts/plugins/` 下，解压到别处再校验一定报错——这是设计，不是 bug。商店版由平台装到 `experts/plugins/`，不受此限；用户也不需要跑这两个脚本。

## 八、维护

- 用户说「他不会这么说」→ 追加到 `.profiles/<代号>/corrections.md`，同步到 Layer 0 / voice.md / 潜台词手册，走 delta 合并不覆盖。纠错层最高优先级。
- 每次变更前把 `.profiles/<代号>/` 快照到其 `.profiles/<代号>/versions/`，`CHANGELOG.md` 记一行。
- 画像带调研时间与事实截止日；复用前扫岗位、汇报关系、组织变动。重蒸判据见 `corrections.md`。
- `name` 是唯一标识，改标识需删包重建并重新注册，不支持原地改名。

## 九、方法论出处

借鉴 WorkBuddy 内置专家包 `perspective-smith`（铸镜）的表达 DNA 量化、三重验证、矛盾分类、漂移自检、诚实边界与防幻觉闸门；其内核源自 [女娲 · Skill 造人术](https://github.com/alchaincyf/nuwa-skill)（花叔 Huashu，MIT 许可）。中文职场意图映射、双模式互斥协议、喂入前去标识化口径、`utterance_id` 锚点体系、纳管设备边界、保真度等价替代、`.profiles/` 多画像隔离为本包定制。

## 十、许可

个人非商用。可通过 WorkBuddy 官方专家商店安装使用，可自行修改；**第三方应用商店上架、公开镜像、二次分发与商用须另行授权**。不提供担保，不对分析结论的准确性负责。详见 `LICENSE.md`。
