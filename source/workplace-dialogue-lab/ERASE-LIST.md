# right-to-erase · 删除清单（九类）

新版运行数据还包括专家目录下的 `.dialogue-runtime/` 和 `.share-exports/`。核对会话绑定、画像版本、草稿、待审纠错和已生成分享稿。已复制给其他人的分享稿需单独撤回。


> 路径约定：`<包>` = 本专家包目录（`~/.workbuddy/plugins/marketplaces/my-experts/plugins/workplace-dialogue-lab/`）；`<代号>` = 当前画像代号。

# ⚠️ 这是补充防线，不是主防线。
# 本机会话记录、工具结果、团队 inbox、conversation_search 索引、企业 DLP 审计均会持久化，
# host 自动写入的运行时文件（projects/*.jsonl、tool-results、teams/inboxes）、
# conversation_search 记忆索引、agent-hub 每小时 commit+push 与每日备份、DLP 审计副本，
# 使事后彻底擦除几乎不可完整实现。不要把语料写进 agent-hub：
#   ~/Documents/GitHub/agent-hub/          Git 私有仓库，每小时自动 commit+push
#   ~/Documents/AgentHub-Backups/          每日本地备份
# 行为层例外（install.py 生成的 SETUP-FOR-FRIEND.md 中有同样声明）：
# 用户既有的「长会话中途把产物沉淀进 agent-hub」习惯会主动带走文件。本任务显式禁止：
# 画像 / 语料 / 派生产物 / 专家包一律不进该库，也不按惯例为本任务建任务目录。
# 即使路径选对，仍需单独声明此例外，否则默认流程会把产物带走并触发自动 push。
# sync（每小时 commit+push，出机）与 backup（每日本地备份，不出机、仅副本扩散）分列。
# 若曾误写，需同时清理本地仓库、远端历史与全部备份副本。
# 注意：自动同步任务执行的是 commit+push（推远端），不只本地备份。
# 因此专家包本体、`<包>/.profiles/<代号>/` 派生产物、任何含可识别信息的派生文件同样不得放进 agent-hub 库，
# 否则会被自动出机，且 Git history 使事后擦除更不可能。
# 风险模型：产品运行时文件 + conversation_search 记忆索引 + 自动备份/同步 + 企业 DLP
# 四方（+ 系统级副本）都不在方案控制范围 ⇒ right-to-erase 只能是补充防线。
# 主防线见 DATA-GOVERNANCE.md 第二节：喂入前完成去标识化。
# 若本机启用安全删除（备份 + JSONL 审计日志），删除主文件不等于删除数据，见第 8 类。

## 1. 用户侧原始文件（不在 WorkBuddy 范围内，由用户自行管理）
# 用户自己侧导出的聊天记录、脱敏中间文件、备份；若曾启用 verbatim-authorized，
# 包外 evidence 原话文件及其副本也在此类。默认不建，无需删。
# 删除须在用户侧设备上执行，并自行核对回收站。

## 2. 会话记录与工具结果（实证：未贴原文时已有约 9MB 量级）
~/.workbuddy/projects/*/                                      # 主会话 *.jsonl
~/.workbuddy/projects/*/subagents/*.jsonl
~/.workbuddy/projects/*/tool-results/*.txt
# 注意：会话记录是产品运行时文件，删除可能影响其它会话；按本机管理工具单独清理，
# 或明确接受残留。不要为擦除而破坏无关会话数据。

## 3. 团队 inbox / 消息
~/.workbuddy/teams/*/inboxes/                                 # 团队消息持久化
# 若有子代理输出包含语料片段，一并核对。

## 4. conversation_search 索引与云端记忆 / 长期记忆写入
# 历史会话检索索引、用户级 MEMORY.md、工作区 .workbuddy/memory/YYYY-MM-DD.md
# 中与本任务相关的记录。云端索引按产品能力处理，本地无法保证清除。

## 5. 包内提炼产物（含所有可回溯到真人的归纳）
<包>/.profiles/<代号>/
# 该目录含 PERSONA / evidence / conflicts / corrections / FIDELITY / boundaries /
# voice / subtext-playbook / hard-rules 共 9 个数据文件与 versions/ 快照子目录。
# 换代号可隔离不同对象；整目录删除即抹掉该画像的全部提炼产物。
# 注：`.profiles/` 以点号开头，package_expert.py 打包时自动跳过，不含在导出 zip 内。

## 6. 版本快照与日志
<包>/.profiles/<代号>/versions/                               # 快照（随第 5 类一并删除）
<包>/v0.2.0-template/                                         # 若曾导出模板 zip 并解包
<包>/.created-by-session

## 7. 注册与打包产物
~/.workbuddy/plugins/marketplaces/my-experts/.codebuddy-plugin/marketplace.json   # 移除本包条目，不删整份索引
# 本包日常自用不必执行 package_expert.py；若曾打包，删除所有 *.zip 及解包副本

## 8. 整机残留（最容易漏）
~/.Trash/                                                     # macOS 回收站副本
# WorkBuddy 安全删除备份目录与 JSONL 审计日志（按本机实际配置定位）
# 任何编辑器 / 同步工具产生的副本、临时文件、剪贴板历史
# 企业纳管设备的 DLP 审计日志：本地无权清除，需明确接受残留

## 9. 彻底停用（可选）
<包>/                                                          # 整个专家包

## 核对顺序
1 -> 2 -> 3 -> 4 -> 5 -> 6 -> 7 -> 8 -> 9。
每删一类后复查一遍，确认无残留文件、无备份副本、无审计日志中的原文片段。
诚实结论：第 2/3/4/8 类无法保证完整擦除，勿向用户承诺「一键彻底删除」。
