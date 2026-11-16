"""Shared release manifest and profile validation (standard library only)."""

import re
import stat
from pathlib import Path

ROOT = Path(__file__).absolute().parents[1]
PROFILE_FILES = (
    "PERSONA.md", "evidence.md", "conflicts.md", "corrections.md", "FIDELITY.md",
    "boundaries.md", "voice.md", "subtext-playbook.md", "hard-rules.md",
)
RELEASE_FILES = (
    ".codebuddy-plugin/plugin.json",
    "ACTIVE_PROFILE",
    "CHANGELOG.md",
    "DATA-GOVERNANCE.md",
    "DISCLAIMER.md",
    "ERASE-LIST.md",
    "LICENSE.md",
    "INSTALL-GITHUB.md",
    "MATERIALS-GUIDE.md",
    "install-macos.command",
    "install-windows.cmd",
    "README.md",
    "SETUP-FOR-FRIEND.md",
    "agents/workplace-dialogue-lab.md",
    "avatars/workplace-dialogue-lab.png",
    "scripts/export_template.py",
    "scripts/init_profile.py",
    "scripts/install.py",
    "scripts/install_release.py",
    "scripts/session_runtime.py",
    "scripts/package_checks.py",
    "skills/dialogue-decoder/SKILL.md",
    "skills/dialogue-decoder/references/decode-protocol.md",
    "skills/dialogue-decoder/references/output-template.md",
    "skills/dialogue-sparring/SKILL.md",
    "skills/dialogue-sparring/references/spar-protocol.md",
    "templates/profile/README.md",
    *("templates/profile/" + name for name in PROFILE_FILES),
)
AVATAR = "avatars/workplace-dialogue-lab.png"
PTR_RESET = "# UNSET\n# 首条非空、非注释行存画像代号。用 scripts/init_profile.py 管理。\n"
CODE_RE = re.compile(r"[a-z0-9_-]{1,32}")
# Reserved device names cannot be used as directories on Windows.
RESERVED_CODES = {"con", "prn", "aux", "nul",
                  *(f"{prefix}{n}" for prefix in ("com", "lpt") for n in range(1, 10))}
DEAD_PATH = re.compile(
    r"skills/dialogue-(?:decoder|sparring)/"
    r"(?:voice|hard-rules|subtext-playbook|PERSONA|evidence|conflicts|"
    r"corrections|FIDELITY|boundaries)\.md"
)
OLD_PROFILE_DIR = re.compile(r"(?<!templates/)profile/")
HOME_PATH = re.compile(
    r"(?:/Users/|/home/|[A-Za-z]:[/\\]Users[/\\])"
    r"(<[^/\\\s>]+>|[\w.%+-]+)(?=[/\\\s`'\"]|$)", re.I
)
PLACEHOLDER_USERS = {"你的名字", "username", "YourName", "<name>", "<用户名>"}


def valid_code(code):
    return CODE_RE.fullmatch(code) is not None and code not in RESERVED_CODES


def read_pointer(path):
    """Return (code, state) using the first non-empty, non-comment line."""
    if not path.exists() and not path.is_symlink():
        return None, "missing"
    if not safe_path(path.parent, path.name):
        return None, "invalid"
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError):
        return None, "invalid"
    for line in lines:
        code = line.strip()
        if code and not code.startswith("#"):
            return (code, "set") if valid_code(code) else (None, "invalid")
    return None, "unset"


def plain_kind(path, is_directory):
    try:
        info = path.lstat()
    except OSError:
        return False
    if getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        return False
    return stat.S_ISDIR(info.st_mode) if is_directory else stat.S_ISREG(info.st_mode)


def safe_path(root, relative, *, directory=False):
    """Validate every component below the package root without following links."""
    if not plain_kind(root, True):
        return False
    parts = Path(relative).parts
    for index, part in enumerate(parts):
        root = root / part
        if not plain_kind(root, directory or index < len(parts) - 1):
            return False
    return True


def profile_issues(root, code):
    relative = f".profiles/{code}"
    if not valid_code(code) or not safe_path(root, relative, directory=True):
        return ["画像目录不存在或不是普通目录"]
    return [name for name in PROFILE_FILES if not safe_path(root, f"{relative}/{name}")]


def release_snapshot(root):
    """Read exactly the bytes that will be distributed and validate them once."""
    denylist = root / ".export-denylist"
    terms = []
    if denylist.exists() or denylist.is_symlink():
        if not safe_path(root, denylist.name):
            raise ValueError("本机黑名单不是普通文件")
        try:
            terms = [s for line in denylist.read_text(encoding="utf-8").splitlines()
                     if (s := line.strip()) and not s.startswith("#")]
        except (OSError, UnicodeError):
            raise ValueError("本机黑名单无法读取为 UTF-8") from None

    entries, errors, warnings = {}, [], []
    for name in RELEASE_FILES:
        if not safe_path(root, name):
            errors.append(f"{name}：缺失或路径包含非普通文件、目录或链接")
            continue
        try:
            data = (root / name).read_bytes()
            content = "" if name == AVATAR else data.decode("utf-8")
        except (OSError, UnicodeError):
            errors.append(f"{name}：无法读取或预期文本不是 UTF-8")
            continue
        if name == "ACTIVE_PROFILE":
            content = PTR_RESET
            data = content.encode("utf-8")
        entries[name] = data
        if any(term in f"{root.name}/{name}" or term in content for term in terms):
            errors.append(f"{name}：命中本机黑名单")
        if any(m.group(1) not in PLACEHOLDER_USERS for m in HOME_PATH.finditer(content)):
            warnings.append(f"{name}：疑似本机绝对路径")
        if re.search(r"\.profiles/[a-z0-9_-]{1,32}(?=[/\s`'\")]|$)", content):
            warnings.append(f"{name}：疑似具体画像代号")
        if name.endswith(".md") and name != "CHANGELOG.md":
            if DEAD_PATH.search(content):
                errors.append(f"{name}：含画像文件死路径")
            if OLD_PROFILE_DIR.search(content):
                errors.append(f"{name}：含旧架构目录引用")
    return entries, errors, warnings
