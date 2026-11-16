"""Install the unpacked expert with WorkBuddy's validator and registrar."""
import argparse
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

sys.dont_write_bytecode = True
from install import find_official
from package_checks import ROOT, RELEASE_FILES, plain_kind, release_snapshot, safe_path

NAME = "workplace-dialogue-lab"


def write_file(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temporary = Path(f.name)
    try:
        temporary.write_bytes(data)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def read_zip(path, destination):
    expected = {f"{NAME}/{name}" for name in RELEASE_FILES}
    with zipfile.ZipFile(path) as archive:
        members = archive.infolist()
        if len(members) != len(expected) or {m.filename for m in members} != expected:
            raise ValueError("ZIP 与本安装程序的发行清单不匹配")
        if any(m.file_size > 2_000_000 for m in members):
            raise ValueError("发行文件超过大小限制")
        for item in members:
            data = archive.read(item)
            target = destination / item.filename
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
    return destination / NAME


def install(source, marketplace, validate, register):
    entries, errors, warnings = release_snapshot(source)
    if errors:
        raise ValueError("\n".join(errors))
    for warning in warnings:
        print("警告：" + warning)
    plugins = marketplace / "plugins"
    registry_dir = marketplace / ".codebuddy-plugin"
    plugins.mkdir(parents=True, exist_ok=True)
    registry_dir.mkdir(exist_ok=True)
    if not all(plain_kind(path, True) for path in (marketplace, plugins, registry_dir)):
        raise ValueError("WorkBuddy 专家或注册目录不是普通目录")
    target = plugins / NAME
    registry = registry_dir / "marketplace.json"
    lock = marketplace / ".dialogue-install.lock"
    try:
        lock_fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        raise ValueError("已有安装任务；若上次安装意外终止，确认停止后移除安装锁") from None
    os.close(lock_fd)
    try:
        previous_registry = registry.read_bytes() if safe_path(registry_dir, registry.name) else None
        if previous_registry is None and os.path.lexists(registry):
            raise ValueError("专家注册文件不是普通文件")
        if os.path.lexists(target) and not plain_kind(target, True):
            raise ValueError("安装目标不是普通目录")
        fresh = not target.exists()
        backups = {}
        for name in entries:
            path = target / name
            if not fresh and name == "ACTIVE_PROFILE":
                continue
            for parent in path.relative_to(target).parents:
                if parent == Path("."):
                    continue
                location = target / parent
                if os.path.lexists(location) and not safe_path(target, parent, directory=True):
                    raise ValueError(f"安装目标包含无效目录：{parent}")
            if os.path.lexists(path):
                if not safe_path(target, name):
                    raise ValueError(f"安装目标包含无效文件：{name}")
                backups[name] = path.read_bytes()
        changed = []
        created_dirs = []
        registration_started = False
        try:
            for name, data in entries.items():
                if not fresh and name == "ACTIVE_PROFILE":
                    continue
                path = target / name
                for parent in reversed(path.parents):
                    if parent.is_relative_to(target) and not parent.exists():
                        parent.mkdir()
                        created_dirs.append(parent)
                write_file(path, data)
                changed.append(name)
            validate(target)
            registration_started = True
            register(target)
        except BaseException:
            for name in reversed(changed):
                path = target / name
                if name in backups:
                    write_file(path, backups[name])
                else:
                    path.unlink()
            for folder in reversed(created_dirs):
                folder.rmdir()
            if registration_started:
                if previous_registry is None:
                    registry.unlink(missing_ok=True)
                else:
                    write_file(registry, previous_registry)
            raise
    finally:
        lock.unlink()
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zip", type=Path, help="可选，同版本发行 ZIP；默认使用启动文件所在发行目录")
    args = parser.parse_args()
    if sys.version_info < (3, 9):
        print("安装需要 Python 3.9 或更新版本。", file=sys.stderr)
        return 1
    official = find_official()
    if not all(official.values()):
        print("未找到 WorkBuddy 官方专家安装组件。请安装并启动 WorkBuddy 后重试。", file=sys.stderr)
        return 1
    marketplace = Path.home() / ".workbuddy/plugins/marketplaces/my-experts"

    def run(script, target):
        subprocess.run([sys.executable, official[script][0], str(target)], check=True)

    try:
        with tempfile.TemporaryDirectory() as temporary:
            source = read_zip(args.zip, Path(temporary)) if args.zip else ROOT
            target = install(source, marketplace,
                             lambda path: run("validate_expert.py", path),
                             lambda path: run("register_expert.py", path))
    except (OSError, ValueError, subprocess.CalledProcessError, zipfile.BadZipFile) as error:
        print("安装失败：" + str(error), file=sys.stderr)
        return 1
    print("已安装：" + str(target))
    print("在 WorkBuddy → 专家·技能·连接器 → 我的专家打开「职场对话透镜」。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
