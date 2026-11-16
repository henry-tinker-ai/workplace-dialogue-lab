#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""install.py —— 装前自检 + 一键注册。给别人用之前，你自己先在本机跑一遍。

用法：
    python3 scripts/install.py                   # 只做自检，不写任何东西（默认）
    python3 scripts/install.py --check           # 同上，显式
    python3 scripts/install.py --register        # 自检通过后调用官方 register_expert.py
    python3 scripts/install.py --init <代号>      # 自检通过后初始化画像
    python3 scripts/install.py --check --strict   # 找不到官方脚本也算失败（CI/预检用）

设计原则：**默认只读**。除 --register / --init 外不改任何文件；不改注册表；不联网。
只依赖标准库。
"""

import argparse
import json
import os
import re
import subprocess
import sys

sys.dont_write_bytecode = True
from package_checks import ROOT, profile_issues, read_pointer, release_snapshot

PKG = str(ROOT)
HOME = os.path.expanduser("~")
ME = os.path.join(HOME, ".workbuddy", "plugins", "marketplaces", "my-experts", "plugins")

SEARCH_ROOTS = [
    os.path.join(HOME, ".workbuddy", "plugins"),
    os.path.join(HOME, ".workbuddy", "skills"),
]
if sys.platform == "darwin":
    SEARCH_ROOTS.append("/Applications/WorkBuddy.app/Contents/Resources")
else:
    # Windows / 其它平台：WorkBuddy 的安装位置不做硬编码猜测，
    # 只扫几个常见根，找不到就按「未安装 expert-manager」处理（仅告警，不阻断）。
    for _env in ("LOCALAPPDATA", "PROGRAMFILES", "PROGRAMFILES(X86)", "APPDATA"):
        _base = os.environ.get(_env)
        if not _base:
            continue
        SEARCH_ROOTS.append(os.path.join(_base, "WorkBuddy"))
        SEARCH_ROOTS.append(os.path.join(_base, "Programs", "WorkBuddy"))

TARGET_SCRIPTS = {"validate_expert.py", "register_expert.py"}

OK, WARN, BAD = "[ OK ]", "[WARN]", "[FAIL]"
state = {"fail": 0, "warn": 0}


def say(tag, msg, detail=""):
    print("%s %s" % (tag, msg))
    if detail:
        for line in str(detail).splitlines():
            print("       " + line)
    if tag == BAD:
        state["fail"] += 1
    elif tag == WARN:
        state["warn"] += 1


def find_official():
    """在若干根目录下找 validate_expert.py / register_expert.py，返回 {name: [paths]}。"""
    found = {k: [] for k in TARGET_SCRIPTS}
    for root in SEARCH_ROOTS:
        if not os.path.isdir(root):
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            # 限制深度与噪声目录
            depth = dirpath[len(root):].count(os.sep)
            if depth > 8:
                dirnames[:] = []
                continue
            dirnames[:] = [d for d in dirnames
                           if d not in {"node_modules", "__pycache__", ".git", "cache"}]
            for name in TARGET_SCRIPTS:
                if name in filenames:
                    p = os.path.join(dirpath, name)
                    if p not in found[name]:
                        found[name].append(p)
    return found


def check_structure():
    print("\n== 1. 结构完整性与分发预检 ==")
    try:
        entries, errors, warnings = release_snapshot(ROOT)
    except ValueError as error:
        say(BAD, str(error))
    else:
        for error in errors:
            say(BAD, error)
        for warning in warnings:
            say(WARN, warning)
        if not errors:
            say(OK, f"发行清单 {len(entries)} 项齐全，分发预检通过")

    for legacy in ("profile", "corpus", "versions"):
        p = os.path.join(PKG, legacy)
        if os.path.exists(p):
            say(BAD, "存在旧架构目录：%s/" % legacy, "应已移除；数据应放 .profiles/<代号>/")
    if not os.path.isdir(os.path.join(PKG, ".profiles")):
        say(OK, ".profiles/ 尚未创建（模板态正常）")
    else:
        say(OK, ".profiles/ 存在")


def check_meta():
    print("\n== 2. plugin.json 官方硬约束 ==")
    p = os.path.join(PKG, ".codebuddy-plugin", "plugin.json")
    try:
        d = json.load(open(p, encoding="utf-8"))
    except Exception as e:
        say(BAD, "plugin.json 无法解析：" + str(e))
        return

    if len(d.get("tags") or []) == 3:
        say(OK, "tags = 3")
    else:
        say(BAD, "tags 必须恰好 3 个，当前 %d 个（validate_expert.py 判 error）"
            % len(d.get("tags") or []))

    qp = d.get("quickPrompts") or []
    if len(qp) == 3:
        say(OK, "quickPrompts = 3")
    else:
        say(BAD, "quickPrompts 必须恰好 3 个，当前 %d 个（error）" % len(qp))

    if qp and d.get("defaultInitPrompt") == qp[0]:
        say(OK, "defaultInitPrompt == quickPrompts[0]")
    else:
        say(WARN, "defaultInitPrompt 与 quickPrompts[0] 不一致（warn）")

    zh = ((d.get("displayDescription") or {}).get("zh") or "")
    n = len(zh)
    if 40 <= n <= 50:
        say(OK, "displayDescription.zh = %d 字（区间 40-50）" % n)
    else:
        say(WARN, "displayDescription.zh = %d 字，超出 40-50（warn）" % n)

    for key in ("name", "agentName", "plugin"):
        if d.get(key) != "workplace-dialogue-lab":
            say(WARN, "%s = %r，与包目录名不一致" % (key, d.get(key)))
    av = d.get("avatar")
    if av and os.path.isfile(os.path.join(PKG, av)):
        say(OK, "avatar 存在：" + av)
    if d.get("version"):
        say(OK, "version = " + str(d["version"]))


def check_pointer():
    print("\n== 3. 画像指针 ==")
    code, status = read_pointer(ROOT / "ACTIVE_PROFILE")
    if status == "unset":
        say(OK, "指针为 UNSET → 画像尚未导入")
    elif code is None:
        say(BAD, "指针缺失、非法或不可读")
    else:
        issues = profile_issues(ROOT, code)
        if issues:
            say(WARN, f"指针 → {code}，画像尚未导入：" + "、".join(issues))
        else:
            say(OK, f"指针 → {code}（9 个画像文件齐全）")


def check_location(strict):
    print("\n== 5. 安装位置 ==")
    real = os.path.realpath(PKG)
    if real.startswith(os.path.realpath(ME) + os.sep):
        say(OK, "位于官方要求路径：my-experts/plugins/")
    else:
        say(BAD if strict else WARN,
            "不在 my-experts/plugins/ 下，validate_expert.py:329-339 会直接判 error",
            "当前：" + real + "\n要求：" + ME + "/<包名>/")


def check_official(strict):
    print("\n== 6. 官方校验脚本 ==")
    found = find_official()
    v = found.get("validate_expert.py") or []
    if not v:
        say(BAD if strict else WARN, "未找到 validate_expert.py")
        return
    script = v[0]
    say(OK, "找到：" + script + ("  （另有 %d 处副本）" % (len(v) - 1) if len(v) > 1 else ""))
    r = subprocess.run([sys.executable, script, PKG], capture_output=True, text=True)
    out = (r.stdout or "") + (r.stderr or "")
    errs = [l for l in out.splitlines() if re.search(r"\berror\b", l, re.I)]
    print("       exit=%d, error 行=%d" % (r.returncode, len(errs)))
    tail = out.strip().splitlines()[-6:]
    for l in tail:
        print("       | " + l)
    if r.returncode == 0 and not errs:
        say(OK, "官方校验零 error")
    else:
        say(BAD, "官方校验未通过（详见上面的输出）")


def do_register():
    print("\n== 7. 注册到专家中心 ==")
    found = find_official()
    r = found.get("register_expert.py") or []
    if not r:
        say(BAD, "未找到 register_expert.py，请手工注册或安装 expert-manager")
        return
    print("       使用：" + r[0])
    p = subprocess.run([sys.executable, r[0], PKG], capture_output=True, text=True)
    print((p.stdout or "").strip())
    if p.returncode != 0:
        say(BAD, "注册失败（exit=%d）" % p.returncode, (p.stderr or "").strip()[-600:])
        return
    say(OK, "注册脚本返回成功")
    print("       注意：脚本成功 ≠ 专家中心一定能看到。请实际打开 WorkBuddy 确认一次。")
    mj = os.path.join(ME, "..", ".codebuddy-plugin", "marketplace.json")
    mj = os.path.normpath(mj)
    if os.path.isfile(mj):
        try:
            md = json.load(open(mj, encoding="utf-8"))
            names = [x.get("name") for x in (md.get("plugins") or [])]
            if "workplace-dialogue-lab" in names:
                say(OK, "marketplace.json 已含本包条目")
            else:
                say(WARN, "marketplace.json 未含本包条目")
        except Exception as e:
            say(WARN, "marketplace.json 读取失败：" + str(e))


def do_init(code):
    print("\n== 7. 初始化画像 ==")
    s = os.path.join(PKG, "scripts", "init_profile.py")
    p = subprocess.run([sys.executable, s, code], capture_output=True, text=True)
    print((p.stdout or "").strip())
    if p.returncode != 0:
        say(BAD, "初始化失败", (p.stderr or "").strip())


def main():
    ap = argparse.ArgumentParser(description="职场对话透镜 · 装前自检")
    ap.add_argument("--check", action="store_true", help="只自检（默认）")
    ap.add_argument("--register", action="store_true", help="自检后注册到专家中心")
    ap.add_argument("--init", metavar="代号", help="自检后初始化画像")
    ap.add_argument("--strict", action="store_true", help="位置/脚本缺失也算失败")
    a = ap.parse_args()

    print("包根：" + PKG)
    check_structure()
    check_meta()
    check_pointer()
    check_location(a.strict)
    check_official(a.strict)

    print("\n== 汇总 ==")
    print("失败 %d 项，警告 %d 项" % (state["fail"], state["warn"]))

    if state["fail"]:
        print("结论：未通过，先修再装。")
        return 1

    if a.register:
        do_register()
    if a.init:
        do_init(a.init)
    if not a.register and not a.init:
        print("结论：自检通过。下一步：")
        print("  python3 scripts/install.py --init <代号>       # 初始化画像")
        print("  python3 scripts/install.py --register          # 注册到专家中心")
        print("  python3 scripts/export_template.py --dry-run   # 确认哪些文件会被分发")
    return 0 if not state["fail"] else 1


if __name__ == "__main__":
    sys.exit(main())
