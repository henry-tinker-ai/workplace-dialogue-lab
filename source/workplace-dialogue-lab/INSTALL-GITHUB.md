# 用 zip 安装（定制版 / 受邀分发）

**普通使用者不要走这里。** 商店能装就用商店，见 [README 快速开始](README.md#快速开始)。

这份说明针对三种情况：目标机装不了商店版、要叠加定制层、或需要可回滚的版本化安装。

## 一、前置

WorkBuddy 已装好；Python 3.9 或更新（脚本只用标准库，不联网）。

## 二、三种安装方式

**A. 交接词**（目标机已有商店版，最简单）

把定制指示文本粘进目标机的 WorkBuddy 会话，由它写入定制层。不需要解压、不需要命令。

**B. 启动文件**

解压 zip，打开 `install-macos.command`（Mac）或 `install-windows.cmd`（Windows，双击）。启动文件用自身所在目录定位发行包。

**C. 维护者命令**

```bash
python3 scripts/install_release.py --zip <发行包路径>
```

从 GitHub Release 装同版本也可以，先核对 `SHA-256`。仓库为仅受邀用户可访问的私有仓库；公开镜像或重新上传需先取得权利人授权并更新分发许可（见 `LICENSE.md`）。

一段可直接发给目标机会话的交接提示词：

> 帮我安装这个 WorkBuddy 专家：〈GitHub 仓库或 Release 链接〉。若给出仓库主页，请先查找该仓库的 Releases 并确认安装版本。请从该版本的发行页下载职场对话透镜 ZIP 和 SHA-256 校验值，校验一致后解压到临时目录，运行包内的 `scripts/install_release.py`。使用 WorkBuddy 的官方校验和注册脚本，**保留我已有的画像与设置**。安装后告诉我怎么在「我的专家」打开它。如果校验失败、组件缺失或需要本机权限，请说明具体原因。

## 三、安装器会做什么，不会做什么

`install_release.py` 按**逐文件发行清单**写入（清单定义在 `scripts/package_checks.py` 的 `RELEASE_FILES`），写入后跑官方 `validate` 与 `register`，任一步失败就回滚到安装前状态。

三个关键保护：

1. **已有安装时不覆盖 `ACTIVE_PROFILE`** —— 你的画像指针不会被冲掉。
2. **清单外文件不碰** —— `.profiles/`、`.dialogue-runtime/` 不在清单里，安装既不写也不删。
3. **安装锁** —— `.dialogue-install.lock` 防止两个安装同时跑；意外中断后确认无进程残留再手工移除。

## 四、定制层的边界

定制层只提供口吻与偏好，**不许碰这五样**：`.profiles/`、`ACTIVE_PROFILE`、`.dialogue-runtime/`、`.export-denylist`（只能追加，不能删减）、`RELEASE_FILES` 清单外的文件。

正确做法是**加文件、不改骨架**：在 `skills/*/references/` 下新增只读参考，或改 `agents/` 里的措辞层。

## 五、发布纪律

只上传三样：发行清单生成的**空模板 ZIP**、对应的 `SHA-256` 文件、安装说明。

**不上传**：训练记录、画像数据库（`.dialogue-runtime/`）、来源材料、内部证据、分享草稿。这些留在本机。

出包只走 `scripts/export_template.py`，它在写 zip 前跑阻断级断言：无 `.profiles/`、无 `.dialogue-runtime/`、指针为 `# UNSET`、无本机绝对路径、无 `.export-denylist` 命中词。任一失败即不出包。
