#!/usr/bin/env python3
"""Export the expert template without local profiles or configuration."""

import argparse
import json
import os
import sys
import tempfile
import time
import zipfile
from pathlib import Path

sys.dont_write_bytecode = True
from package_checks import ROOT, release_snapshot, safe_path


def _package_version():
    """ZIP 名带版本号，避免不同版本用同名文件互相覆盖。"""
    try:
        meta = json.loads((ROOT / ".codebuddy-plugin" / "plugin.json").read_text(encoding="utf-8"))
        version = str(meta.get("version", "")).strip()
        return version or "0"
    except (OSError, UnicodeError, ValueError):
        return "0"


def default_out():
    if safe_path(ROOT, ".export-target"):
        try:
            target = Path((ROOT / ".export-target").read_text(encoding="utf-8").strip()).expanduser()
            if target != Path(".") and target.is_dir():
                return target
        except (OSError, UnicodeError):
            pass
    return Path.home() / "Desktop"


def write_release(destination, entries):
    destination.parent.mkdir(parents=True, exist_ok=True)
    archived = {f"{ROOT.name}/{name}": data for name, data in entries.items()}
    with tempfile.NamedTemporaryFile(dir=destination.parent, prefix=".dialogue-export-",
                                     suffix=".tmp", delete=False) as temp:
        temporary = Path(temp.name)
    try:
        with zipfile.ZipFile(temporary, "w", zipfile.ZIP_DEFLATED) as archive:
            for name, data in archived.items():
                if name.endswith("/install-macos.command"):
                    launcher = zipfile.ZipInfo(name, time.localtime()[:6])
                    launcher.external_attr = 0o100755 << 16
                    archive.writestr(launcher, data, compress_type=zipfile.ZIP_DEFLATED)
                else:
                    archive.writestr(name, data)
        with zipfile.ZipFile(temporary) as archive:
            if archive.namelist() != list(archived) or any(
                archive.read(name) != data for name, data in archived.items()
            ):
                raise ValueError("ZIP 条目或内容校验失败")
        os.replace(temporary, destination)
    finally:
        temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description="导出不含本机画像的分发 ZIP")
    parser.add_argument("--out", type=Path, help="输出目录")
    parser.add_argument("--name", help="ZIP 文件名（不含 .zip）")
    parser.add_argument("--dry-run", action="store_true", help="执行完整预检，不写 ZIP")
    args = parser.parse_args()
    name = args.name or f"{ROOT.name}-v{_package_version()}-{time.strftime('%Y%m%d')}"
    if name in {".", ".."} or any(c in name for c in '/\\:'):
        parser.error("--name 必须是文件名，输出目录请用 --out 指定")

    try:
        entries, errors, warnings = release_snapshot(ROOT)
        for warning in warnings:
            print("警告：" + warning, file=sys.stderr)
        if errors:
            for error in errors:
                print("失败：" + error, file=sys.stderr)
            return 1
        print(f"发行清单（{len(entries)} 个文件）：")
        for entry in entries:
            print("  + " + entry)
        if args.dry_run:
            print("[dry-run] 预检通过，未写 ZIP。")
            return 0
        destination = (args.out or default_out()).expanduser() / (name + ".zip")
        write_release(destination, entries)
        print("已写入：" + str(destination))
        return 0
    except (OSError, ValueError, zipfile.BadZipFile) as error:
        print("导出失败：" + str(error), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
