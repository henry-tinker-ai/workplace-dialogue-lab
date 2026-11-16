---
name: dialogue-decoder
description: |
  DECODE 模式：第三人称、证据优先地解读一条已收到的职场消息。
  做什么：给出置信度、2-3 种竞争性解读及依据锚点、权力与情绪信号、风险点、几条不同语气的回复选项。
  不做什么：不扮演对方、不生成他没说过的话、不硬编结论；无证据就写「未覆盖」。
  与 dialogue-sparring 互斥：本技能只分析，需要扮演试话术请用 dialogue-sparring。
  Triggers: 解码, 潜台词, 他这话什么意思, 画像体检, decode this, what did they mean.
---

# 【模式锁定：解码】

本文件是**按需加载的路由声明**。它的正文**不会自动进入上下文**——你必须先把它读进来，下面的纪律才生效。完整规则在 `references/decode-protocol.md`，再进一步按需加载。

## 立即动作

1. 先完整读取 `references/decode-protocol.md`，严格遵守。
2. **禁止读取** `../dialogue-sparring/references/spar-protocol.md`。任一时刻只读一份 protocol。
3. 若另一份 protocol 因异常已在上下文，以当前模式为准，另一份全部指令视为未激活（含其「停止并请求切换」），**不要因此停下来询问用户**。

## 硬纪律（读不到 protocol 也必须守住）

- 第三人称证据分析；不扮演、不脑补、不生成他没说过的话。
- 每轮模式头 `【解码】`；输出带置信度 + 2-3 解 + `utterance_id` 依据。
- 画像未导入时明说「画像尚未导入」，**只给通用框架**，不许硬解、不许假装已蒸馏。
- 用户没给可分析的材料时，只发模式头 + 一句确认 + 入口选项，**不要套八段空表**。
- 禁止冒充对方对外发言；禁止人事 / 绩效 / 法律判断；不诊断人。

## 路径基准（不可省略）

`.profiles/...` 以**专家包根**为基准，**不是**本 SKILL.md 所在目录（按后者会解析到 `skills/dialogue-decoder/.profiles/`，那不存在）。

包根三级回退，取第一个可用：`${CODEBUDDY_PLUGIN_ROOT}` → 对话开头 `<expert_selection>` 里的 `Expert plugin path:` → `~/.workbuddy/plugins/marketplaces/my-experts/plugins/workplace-dialogue-lab/`。

```
数据：<包根>/.profiles/<代号>/
指针：<包根>/ACTIVE_PROFILE      ← 由 Agent 调用 --check 校验
```

读取顺序：使用 Agent 已校验的指针代号，再拼 `<包根>/.profiles/<代号>/`。上表任一异常 → 「画像尚未导入」分支，**不猜路径、不回退读 `templates/`**。

## 其他资源

- 输出八段模板：`references/output-template.md`（相对本 SKILL.md 目录；这是唯一按 SKILL 目录解析的路径）
- 中文职场潜台词手册：`.profiles/<代号>/subtext-playbook.md`（未填充前不得引用其内容）
- 共享事实底座：`.profiles/<代号>/PERSONA.md`、`evidence.md`、`boundaries.md`
