#!/usr/bin/env python3
"""Initialize, inspect, or select a local dialogue profile."""

import argparse
import os
import shutil
import sys
import tempfile
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

sys.dont_write_bytecode = True
from package_checks import (PROFILE_FILES, ROOT, plain_kind, profile_issues,
                            read_pointer, safe_path, valid_code)

BLANK_MARKS = ("（待填）", "未填充", "(待填)", "TODO")


@contextmanager
def profile_writer(root):
    """Serialize CLI writers so rollback cannot undo a different operation."""
    lock = root / ".profile-write.lock"
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        os.close(fd)
    except FileExistsError:
        raise ValueError("画像正在更新。若上次进程异常退出，确认已停止后移除 .profile-write.lock。") from None
    try:
        yield
    finally:
        lock.unlink()


def set_pointer(root, code):
    pointer = root / "ACTIVE_PROFILE"
    if os.path.lexists(pointer) and not plain_kind(pointer, False):
        raise ValueError("ACTIVE_PROFILE 不是普通文件")
    with tempfile.NamedTemporaryFile(dir=root, prefix=".active-profile-", delete=False) as temp:
        temporary = Path(temp.name)
    try:
        temporary.write_text(f"{code}\n# 用 scripts/init_profile.py 管理画像指针。\n", encoding="utf-8")
        os.replace(temporary, pointer)
    finally:
        temporary.unlink(missing_ok=True)


def switch_profile(root, raw_code):
    code = raw_code.strip().lower()
    if not valid_code(code):
        raise ValueError("代号须为 1–32 位小写字母、数字、下划线或连字符，且不能是设备保留名")
    issues = profile_issues(root, code)
    if issues:
        raise ValueError("无法切换画像：" + "、".join(issues))
    with profile_writer(root):
        issues = profile_issues(root, code)
        if issues:
            raise ValueError("无法切换画像：" + "、".join(issues))
        set_pointer(root, code)
    print(f"已切换到 {code}。请新建会话后继续。")


def initialize_profile(root, code, force):
    if not valid_code(code):
        raise ValueError("代号须为 1–32 位小写字母、数字、下划线或连字符，且不能是设备保留名")
    missing = [name for name in PROFILE_FILES if not safe_path(root, f"templates/profile/{name}")]
    if missing:
        raise ValueError("缺少普通模板文件：" + "、".join(missing))

    with profile_writer(root):
        data_root = root / ".profiles"
        data_root.mkdir(exist_ok=True)
        if not plain_kind(data_root, True):
            raise ValueError(".profiles 不是普通目录")
        destination = data_root / code
        exists = os.path.lexists(destination)
        if exists and not plain_kind(destination, True):
            raise ValueError("目标画像不是普通目录")
        if exists and not force:
            raise ValueError("画像已存在。可使用 --switch 切换，或用 --force 备份后重建。")

        backup = None
        with tempfile.TemporaryDirectory(dir=data_root, prefix=".profile-stage-") as work:
            staged = Path(work) / "new"
            staged.mkdir()
            for name in PROFILE_FILES:
                shutil.copyfile(root / "templates" / "profile" / name, staged / name)
            if exists:
                stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
                backup = destination.with_name(f"{code}.bak-{stamp}")
                destination.rename(backup)
            installed = False
            try:
                staged.rename(destination)
                installed = True
                set_pointer(root, code)
            except (OSError, ValueError):
                if installed:
                    destination.rename(staged)
                if backup is not None:
                    backup.rename(destination)
                raise

    if backup is not None:
        print("原画像已备份为：" + backup.name)
    print(f"已创建画像 {code}，复制了 {len(PROFILE_FILES)} 个空白模板并更新指针。")
    print("先阅读 SETUP-FOR-FRIEND.md 和 MATERIALS-GUIDE.md，再提供特征化材料。")


def usable_profiles(root):
    data_root = root / ".profiles"
    if not plain_kind(data_root, True):
        return []
    return [path for path in sorted(data_root.iterdir())
            if valid_code(path.name) and not profile_issues(root, path.name)]


def is_filled(path):
    try:
        if path.stat().st_size < 600:
            return False
        content = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return False
    return not any(mark in content for mark in BLANK_MARKS)


def list_profiles(root):
    code, _ = read_pointer(root / "ACTIVE_PROFILE")
    print("当前指针：" + (code or "未设置"))
    profiles = usable_profiles(root)
    if not profiles:
        print("画像列表为空。先用 init_profile.py <代号> 创建画像。")
    for profile in profiles:
        filled = sum(is_filled(profile / name) for name in PROFILE_FILES)
        print(f"{'*' if code == profile.name else ' '} {profile.name}  疑似已填 {filled}/9")
    if profiles:
        print("已填数量按模板残留粗估，仅供参考。")


def check_profile(root):
    code, state = read_pointer(root / "ACTIVE_PROFILE")
    print("指针文件：" + str(root / "ACTIVE_PROFILE"))
    if code is None:
        detail = {"missing": "文件不存在", "unset": "UNSET", "invalid": "内容非法或不可读"}
        print(f"{detail[state]} → 画像尚未导入")
        return
    issues = profile_issues(root, code)
    if issues:
        print(f"指针 → {code}，画像尚未导入：" + "、".join(issues))
        return
    persona = root / ".profiles" / code / "PERSONA.md"
    try:
        content = persona.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        print(f"指针 → {code}，画像尚未导入：PERSONA.md 不可读。")
        return
    if not content.strip() or "状态：未填充（模板）" in content:
        print(f"指针 → {code}，画像尚未导入：PERSONA.md 仍为空白模板。")
    else:
        print(f"指针 → {code}，9 个文件齐全，PERSONA.md 有内容。")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("code", nargs="?", help="新建画像代号")
    parser.add_argument("--force", action="store_true", help="备份原画像后重建")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--list", action="store_true", help="列出可切换的画像")
    mode.add_argument("--check", action="store_true", help="只检查当前指针")
    mode.add_argument("--switch", metavar="代号", help="切换到已有且完整的画像")
    args = parser.parse_args()
    if args.code and (args.list or args.check or args.switch is not None):
        parser.error("新建画像不能与 --list、--check 或 --switch 同时使用")
    if args.force and not args.code:
        parser.error("--force 仅用于重建指定画像")
    try:
        if args.list:
            list_profiles(ROOT)
        elif args.check:
            check_profile(ROOT)
        elif args.switch is not None:
            switch_profile(ROOT, args.switch)
        elif args.code:
            initialize_profile(ROOT, args.code, args.force)
        else:
            parser.print_help()
            return 2
    except (OSError, ValueError) as error:
        print("错误：" + str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
