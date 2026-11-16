# templates/profile/ —— 数据层模板（不含任何真实内容）

这里是 9 个**空白骨架**文件。它们本身不被 Agent 读取，只在初始化画像时作为复制源。

## 用法

```bash
python3 scripts/init_profile.py <代号>
```

脚本会把这 9 个文件复制到 `.profiles/<代号>/`，然后你只改 `.profiles/<代号>/` 里的副本。
**不要直接改 templates/**，否则下次初始化会带着上次的残留。

## 为什么是 9 个

| 文件 | 作用 |
|---|---|
| `PERSONA.md` | 画像主干：身份、汇报关系、关注点、决策偏好、行为模式 |
| `evidence.md` | 证据库：`utterance_id` 锚点 + 4 级来源标注 + 置信度 |
| `conflicts.md` | 矛盾与不一致：同一议题前后不同的表态，保留不洗白 |
| `corrections.md` | 纠错层：用户说「他不会这么说」时追加，优先级高于画像正文 |
| `FIDELITY.md` | 保真度自评：哪几块证据够、哪几块是空的、哪些结论不能信 |
| `boundaries.md` | 能力边界与盲区地图 + 禁止用途 |
| `voice.md` | 表达 DNA：句长、口头禅、标点习惯、称呼方式（供陪练模式） |
| `subtext-playbook.md` | 潜台词手册：他这类表达的实际含义（供解码模式） |
| `hard-rules.md` | Layer 0 硬规则：绝不能说的话、绝不能碰的话题 |

## 三条约束

1. **只存特征，不存原话。** 默认 `features-only`：不落任何逐字引用，用 `utterance_id` 锚点代替。
2. **每条结论挂证据等级。** 没有 evidence 支撑的写进 `FIDELITY.md` 的空白清单，不要伪装成结论。
3. **`.profiles/` 以点号开头**，`package_expert.py` 打包时自动跳过，不会进导出 zip。这是隔离机制，不是巧合。

## 引用同级文件时直接写文件名

模板里的互相引用**只写文件名**（`voice.md`、`hard-rules.md`、`subtext-playbook.md`），不加任何目录前缀。

原因：这 9 个文件被复制到 `.profiles/<代号>/` 之后是**同一个目录下的兄弟文件**。写路径反而会指错——曾经有一版把这些同级文件写成挂在两个 skill 目录下的路径，而模板迁走之后那个位置就不存在了，Agent 每次读画像都会撞死路径。

快照目录也按同目录相对写法：`versions/<时间戳>/`。

详见包根 `DATA-GOVERNANCE.md`。
