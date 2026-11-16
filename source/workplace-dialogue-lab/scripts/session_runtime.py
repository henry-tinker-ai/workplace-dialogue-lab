"""Versioned, session-scoped data access for the WorkBuddy dialogue expert."""
import argparse
import hashlib
import json
import os
import re
import secrets
import unicodedata
import sqlite3
import sys
import tempfile
from contextlib import closing
from pathlib import Path

sys.dont_write_bytecode = True
from package_checks import HOME_PATH, PROFILE_FILES, ROOT, plain_kind, read_pointer, safe_path, valid_code

MODES = {"decode": "解码", "spar": "陪练 · 模拟", "profile": "查看画像"}
RULES = {
    "decode": "第三人称。分开事实与推断，给可验证的可能解释和可用回复。证据仅用当前锚点，明确未知项。先判断用户是否明确确认了动作。没有时，草案固定为「收到。」；如需了解结果，可改用「收到，结果出来后请同步一下。」已有承诺时，仅复述原动作及原条件，保留原时间措辞。条件是否满足须有独立事实依据。材料只说「收到批复后发终稿」时，草案到该承诺为止，省略批复当前状态。额外建议放在分析里，草案只用上述句式。禁止引用或复述陪练内容，包括在切换提示、风险和草案中。",
    "spar": "你扮演当前画像的对方，用户扮演自己。对用户的试话术作第一人称回应，禁止代用户写或复述试话术。每轮标注非对方本人原话，只用绑定画像与本轮输入，追问一个场景约束。",
    "profile": "只查看绑定版本的画像，区分已确认结论和待验证信息。",
}
FULL_GUIDES = {
    "decode": (
        "skills/dialogue-decoder/references/decode-protocol.md",
        "skills/dialogue-decoder/references/output-template.md",
    ),
    "spar": ("skills/dialogue-sparring/references/spar-protocol.md",),
}
DEMO = "演示画像在延期时先确认能提前交付哪一部分，再问需要协调的资源。"
CARD_FIELDS = ("scenario", "signal", "action", "limits", "example")
PRIVATE = re.compile(
    r"\b(?:U-[0-9]+|evidence_id|utterance_id)\b|\.profiles|https?://|"
    r"[^\s@]+@[^\s@]+\.[a-z]+|(?<!\d)1[3-9]\d{9}(?!\d)|"
    r"\d{4}[-年/]\d{1,2}[-月/]|[《》「」“”]|\.(?:m4a|png|jpg|mp3|docx)\b",
    re.IGNORECASE,
)
SCHEMA = """
CREATE TABLE IF NOT EXISTS profiles (
    code TEXT PRIMARY KEY, label TEXT NOT NULL, latest INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS revisions (
    code TEXT NOT NULL, version INTEGER NOT NULL, body TEXT NOT NULL,
    PRIMARY KEY (code, version), FOREIGN KEY (code) REFERENCES profiles(code)
);
CREATE TABLE IF NOT EXISTS sessions (
    id TEXT PRIMARY KEY, kind TEXT NOT NULL, code TEXT NOT NULL, version INTEGER NOT NULL,
    mode TEXT, receipt TEXT
);
CREATE TABLE IF NOT EXISTS drafts (
    session TEXT PRIMARY KEY, body TEXT NOT NULL, token TEXT NOT NULL,
    FOREIGN KEY (session) REFERENCES sessions(id)
);
CREATE TABLE IF NOT EXISTS corrections (
    id INTEGER PRIMARY KEY, code TEXT NOT NULL, version INTEGER NOT NULL,
    note TEXT NOT NULL, reviewed INTEGER NOT NULL DEFAULT 0
);
"""


def field(value, name, limit=1200):
    if not isinstance(value, str) or not value.strip() or len(value) > limit or "\x00" in value:
        raise ValueError(f"{name} 缺失或超过 {limit} 字")
    return value.strip()


def short_label(value):
    text = field(value, "显示名", 24)
    if not re.fullmatch(r"[\w -]+", text) or "_" in text:
        raise ValueError("显示名只接受文字、数字、空格和连字符，请用去标识化称谓")
    return text


def object_fields(value, keys):
    if not isinstance(value, dict) or set(value) != set(keys):
        raise ValueError("字段须为：" + "、".join(keys))
    return value


def profile_body(value):
    object_fields(value, ("summary", "evidence", "cards"))
    evidence = value["evidence"]
    cards = value["cards"]
    if not isinstance(evidence, dict) or len(evidence) > 100 or not isinstance(cards, list) or len(cards) > 20:
        raise ValueError("证据或协作建议格式无效")
    checked_evidence = {}
    for anchor, note in evidence.items():
        if not re.fullmatch(r"U-[0-9]{1,8}", anchor):
            raise ValueError("锚点格式应为 U-数字")
        checked_evidence[anchor] = field(note, "证据", 300)
    checked_cards = []
    for card in cards:
        object_fields(card, CARD_FIELDS)
        checked_cards.append({key: field(card[key], key, 200) for key in CARD_FIELDS})
    return {"summary": field(value["summary"], "摘要", 900),
            "evidence": checked_evidence, "cards": checked_cards}


def evidence_terms(text):
    normalized = unicodedata.normalize("NFKC", text).casefold()
    words = set(re.findall(r"[a-z0-9]+", normalized))
    for span in re.findall(r"[\u3400-\u9fff]+", normalized):
        words.update(span[index:index + 2] for index in range(len(span) - 1))
    return words


def select_evidence(evidence, request):
    if "query" in request:
        if "ids" in request:
            raise ValueError("按锚点或按关键词查询，请选一种")
        terms = evidence_terms(field(request["query"], "证据关键词", 200))
        ranked = sorted(
            ((len(terms & evidence_terms(note)), anchor) for anchor, note in evidence.items()),
            key=lambda result: (-result[0], result[1]),
        )
        return {anchor: evidence[anchor] for score, anchor in ranked[:3] if score}
    ids = request.get("ids")
    if not isinstance(ids, list) or len(ids) > 5 or any(not isinstance(n, str) for n in ids):
        raise ValueError("每次最多查询五个已知锚点")
    return {anchor: evidence[anchor] for anchor in ids if anchor in evidence}


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def state_folder(root, name):
    folder = root / name
    if not os.path.lexists(folder):
        try:
            folder.mkdir(mode=0o700)
        except FileExistsError:
            pass
    if not safe_path(root, name, directory=True):
        raise ValueError(f"本机目录无效：{name}")
    return folder


def atomic_text(path, value):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temporary = Path(f.name)
    try:
        temporary.write_text(value, encoding="utf-8")
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


class Runtime:
    def __init__(self, root, db):
        self.root = root
        self.db = db

    def profile(self, code):
        return self.db.execute("SELECT * FROM profiles WHERE code = ?", (code,)).fetchone()

    def revision(self, code, version):
        if code == "demo":
            return {"summary": DEMO, "evidence": {"U-1": DEMO}, "cards": []}
        if code == "general":
            return {"summary": "", "evidence": {}, "cards": []}
        row = self.db.execute("SELECT body FROM revisions WHERE code=? AND version=?", (code, version)).fetchone()
        if row is None:
            raise ValueError("绑定版本不可用，请新建会话并选择画像")
        return json.loads(row["body"])

    def import_legacy(self, code):
        if not all(safe_path(self.root, f".profiles/{code}/{name}") for name in PROFILE_FILES):
            return None
        folder = self.root / ".profiles" / code
        persona = (folder / "PERSONA.md").read_text(encoding="utf-8")
        if not persona.strip() or "状态：未填充（模板）" in persona:
            return None
        # Retain the complete old files privately. Only the short summary and
        # exact evidence rows are exposed through the session commands.
        legacy = {name: (folder / name).read_text(encoding="utf-8") for name in PROFILE_FILES}
        anchors = {}
        for line in legacy["evidence.md"].splitlines():
            for anchor in re.findall(r"\bU-[0-9]{1,8}\b", line):
                anchors.setdefault(anchor, line.strip()[:300])
        self.db.execute("INSERT INTO profiles VALUES (?, ?, 1)", (code, code))
        self.db.execute("INSERT INTO revisions VALUES (?, 1, ?)", (code, encode({
            "summary": persona.strip()[:900], "evidence": anchors, "cards": [], "legacy": legacy,
        })))
        return self.profile(code)

    def binding(self, session):
        return self.db.execute("SELECT * FROM sessions WHERE id = ?", (session,)).fetchone()

    def label(self, binding, mode=None):
        if binding is None:
            return "【画像：未选择｜入口】"
        code = binding["code"]
        if code in {"general", "demo"}:
            name = "未选择" if code == "general" else "合成示例"
        else:
            row = self.profile(code)
            name = row["label"] if row else "画像不可用"
        status = "训练画像" if binding["kind"] == "train" else MODES.get(mode or binding["mode"], "日常使用")
        if code == "general" and status in ("解码", "陪练 · 模拟"):
            status = "通用" + status
        return f"【画像：{name}｜{status}】"

    def start(self, session, req):
        kind, code = req.get("kind"), req.get("code")
        if kind not in {"train", "daily"} or not isinstance(code, str) or not valid_code(code):
            raise ValueError("请选择训练或日常使用，并指定合法画像代号")
        row = self.binding(session)
        if row:
            if row["kind"] == kind and row["code"] == code:
                return row
            raise ValueError("此会话已绑定画像或用途，请从统一入口新建会话")
        if code in {"general", "demo"}:
            if kind != "daily":
                raise ValueError("通用模式和合成示例只用于日常体验")
            version = 1
        else:
            profile = self.profile(code) or self.import_legacy(code)
            if profile is None:
                if kind != "train":
                    raise ValueError("画像未发布，请先训练画像")
                label = short_label(req.get("label", code))
                self.db.execute("INSERT INTO profiles VALUES (?, ?, 0)", (code, label))
                profile = self.profile(code)
            version = profile["latest"]
            if kind == "daily" and not version:
                raise ValueError("画像未发布，请先训练画像")
        self.db.execute("INSERT INTO sessions(id,kind,code,version) VALUES (?,?,?,?)",
                        (session, kind, code, version))
        return self.binding(session)

    def prepare(self, session, binding, req):
        mode = req.get("mode")
        if not isinstance(mode, str) or mode not in MODES:
            raise ValueError("请选择解码、陪练或查看画像")
        detail = req.get("detail", "economy")
        if detail not in ("economy", "full"):
            raise ValueError("请选择省积分或完整提示")
        guides = {}
        if detail == "full":
            if mode not in FULL_GUIDES:
                raise ValueError("完整提示仅用于解码和陪练")
            for path in FULL_GUIDES[mode]:
                if not safe_path(self.root, path):
                    raise ValueError("完整提示文件缺失，请修复安装")
                guides[Path(path).stem] = (self.root / path).read_text(encoding="utf-8")
        receipt = binding["receipt"]
        if detail == "economy" and receipt and mode == binding["mode"] and req.get("receipt") == receipt and not req.get("restore"):
            return {"header": self.label(binding, mode), "version": binding["version"],
                    "detail": detail, "reused": True, "receipt": receipt}
        body = self.revision(binding["code"], binding["version"])
        receipt = secrets.token_hex(12)
        self.db.execute("UPDATE sessions SET mode=?, receipt=? WHERE id=?", (mode, receipt, session))
        response = {"header": self.label(binding, mode), "version": binding["version"],
                "detail": detail, "rules": RULES[mode], "summary": body["summary"], "receipt": receipt,
                "anchors": list(body["evidence"])[:24] if mode == "decode" else [],
                "reused": False}
        if guides:
            response["full_guides"] = guides
        return response

    def training(self, session, binding, req):
        action = req["action"]
        code = binding["code"]
        latest = self.profile(code)["latest"]
        row = self.db.execute("SELECT * FROM drafts WHERE session=?", (session,)).fetchone()
        if action == "draft":
            body = profile_body(req.get("body"))
            selected = req.get("corrections", [])
            if not isinstance(selected, list) or any(type(n) is not int for n in selected):
                raise ValueError("纠错编号必须为整数列表")
            pending = self.pending(code)
            if not set(selected) <= {item["id"] for item in pending}:
                raise ValueError("纠错编号不属于当前画像或已处理")
            saved = encode({"body": body, "corrections": sorted(set(selected)), "base": binding["version"]})
            token = secrets.token_hex(12)
            self.db.execute("INSERT OR REPLACE INTO drafts VALUES (?,?,?)", (session, saved, token))
            return {"draft": body, "review": token, "corrections": selected}
        if action == "review":
            current = self.revision(code, binding["version"]) if binding["version"] else None
            if current:
                current = {key: current[key] for key in ("summary", "evidence", "cards")}
            return {"current": current, "pending": self.pending(code),
                    "draft": json.loads(row["body"]) if row else None, "review": row["token"] if row else None}
        if row is None or req.get("review") != row["token"] or req.get("confirmed") is not True:
            raise ValueError("请先展示本会话的草稿，并由用户明确确认发布")
        saved = json.loads(row["body"])
        if saved["base"] != latest:
            raise ValueError("画像已更新，请重新审阅并生成草稿")
        version = latest + 1
        self.db.execute("INSERT INTO revisions VALUES (?,?,?)", (code, version, encode(saved["body"])))
        self.db.execute("UPDATE profiles SET latest=? WHERE code=?", (version, code))
        self.db.executemany("UPDATE corrections SET reviewed=1 WHERE id=? AND code=?",
                            ((n, code) for n in saved["corrections"]))
        self.db.execute("DELETE FROM drafts WHERE session=?", (session,))
        return {"published": version}

    def pending(self, code):
        return [dict(row) for row in self.db.execute(
            "SELECT id, version, note FROM corrections WHERE code=? AND reviewed=0 ORDER BY id", (code,)
        )]

    def share(self, session, binding, req):
        body = self.revision(binding["code"], binding["version"])
        if req["action"] == "share-list":
            return {"items": [
                {"id": index, "scenario": card["scenario"]}
                for index, card in enumerate(body["cards"], 1)
            ]}
        indexes = req.get("items")
        if not isinstance(indexes, list) or not indexes or any(type(n) is not int for n in indexes):
            raise ValueError("请选择已发布的协作建议编号")
        if len(set(indexes)) != len(indexes) or any(not 1 <= n <= len(body["cards"]) for n in indexes):
            raise ValueError("建议编号超出绑定版本范围或重复")
        audience = field(req.get("audience"), "授权受众", 80)
        cards = [body["cards"][n - 1] for n in indexes]
        markdown = ["# 协作建议"]
        for card in cards:
            markdown.extend(["", f"## {card['scenario']}", "", f"- 可观察信号：{card['signal']}",
                             f"- 建议动作：{card['action']}", f"- 适用限制：{card['limits']}",
                             f"- 新编例句：{card['example']}"])
        content = "\n".join(markdown) + "\n"
        terms = [binding["code"], self.profile(binding["code"])["label"]]
        deny = self.root / ".export-denylist"
        if os.path.lexists(deny):
            if not safe_path(self.root, deny.name):
                raise ValueError("本机黑名单不可读")
            terms.extend(s for line in deny.read_text(encoding="utf-8").splitlines()
                         if (s := line.strip()) and not s.startswith("#"))
        evidence_text = [note.strip() for note in body["evidence"].values()]
        checked = unicodedata.normalize("NFKC", content).casefold()
        if (any(re.search(r"[\r\n<>\[\]\x60\\]", value) for card in cards for value in card.values())
                or PRIVATE.search(checked) or HOME_PATH.search(checked)
                or any((re.search(r"(?<![\w-])" + re.escape(unicodedata.normalize("NFKC", term).casefold()) + r"(?![\w-])", checked)
                        if term.isascii() else unicodedata.normalize("NFKC", term).casefold() in checked) for term in terms)
                or any(unicodedata.normalize("NFKC", note).casefold() in checked for note in evidence_text if note)):
            raise ValueError("分享稿含内部证据或可识别内容，请回训练流程重新审阅")
        receipt = hashlib.sha256(encode([session, binding["version"], audience, indexes, content]).encode()).hexdigest()
        if req["action"] == "share-preview":
            return {"preview": content, "audience": audience, "review": receipt}
        if req.get("review") != receipt or req.get("authorized") is not True:
            raise ValueError("请先预览，并由用户确认受众、授权和内容")
        folder = state_folder(self.root, ".share-exports")
        target = folder / f"协作建议-{receipt[:16]}.md"
        atomic_text(target, content)
        return {"exported": str(target)}

    def run(self, session, req):
        action = req.get("action")
        if not isinstance(action, str):
            raise ValueError("请求缺少操作名")
        binding = self.binding(session)
        if action == "menu":
            rows = self.db.execute("SELECT code,label,latest FROM profiles ORDER BY label").fetchall()
            default, _ = read_pointer(self.root / "ACTIVE_PROFILE")
            old = self.root / ".profiles"
            legacy = []
            if plain_kind(old, True):
                registered = {row["code"] for row in rows}
                legacy = [path.name for path in sorted(old.iterdir())
                          if valid_code(path.name) and path.name not in registered
                          and path.name not in {"general", "demo"} and plain_kind(path, True)]
            return {"header": self.label(binding), "entries": ["训练画像", "日常使用"],
                    "legacy_profiles": legacy,
                    "options": ["general", "demo"], "legacy_default": default,
                    "profiles": [dict(row) for row in rows]}
        if action == "start":
            binding = self.start(session, req)
            return {"header": self.label(binding), "version": binding["version"]}
        if binding is None:
            raise ValueError("请先选择训练或日常使用，并绑定画像")
        header = self.label(binding)
        code, version = binding["code"], binding["version"]
        if action == "status":
            return {"header": header, "version": version}
        if binding["kind"] == "train" and action in ("draft", "review", "publish"):
            return {"header": header, **self.training(session, binding, req)}
        if binding["kind"] != "daily":
            raise ValueError("日常解码和陪练请使用单独的日常会话")
        if action == "prepare":
            return self.prepare(session, binding, req)
        if action == "exit":
            self.db.execute("UPDATE sessions SET mode=NULL, receipt=NULL WHERE id=?", (session,))
            return {"header": self.label(self.binding(session)), "message": "已退出当前模式"}
        if action == "evidence":
            evidence = self.revision(code, version)["evidence"]
            return {"header": header, "evidence": select_evidence(evidence, req)}
        if action == "correction" and code not in {"general", "demo"}:
            note = field(req.get("note"), "去标识化纠错", 600)
            cursor = self.db.execute("INSERT INTO corrections(code,version,note) VALUES (?,?,?)",
                                     (code, version, note))
            return {"header": header, "pending": cursor.lastrowid}
        if action in ("share-list", "share-preview", "share-export") and code not in {"general", "demo"}:
            return {"header": header, **self.share(session, binding, req)}
        raise ValueError("该会话不支持此操作")


def dispatch(root, session, request):
    if not isinstance(session, str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,160}", session):
        return {"header": "【画像：未选择｜入口】", "error": "未取得可信的 WorkBuddy 会话标识，请从专家入口新建任务"}
    state = state_folder(root, ".dialogue-runtime")
    path = state / "sessions.sqlite3"
    if os.path.lexists(path) and not plain_kind(path, False):
        raise ValueError("本机会话数据库无效")
    with closing(sqlite3.connect(path, timeout=10)) as db:
        db.row_factory = sqlite3.Row
        db.executescript(SCHEMA)
        runtime = Runtime(root, db)
        try:
            with db:
                db.execute("BEGIN IMMEDIATE")
                return runtime.run(session, request)
        except (ValueError, OSError, UnicodeError, sqlite3.Error) as error:
            return {"header": runtime.label(runtime.binding(session)), "error": str(error)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--session-id", default=os.environ.get("CODEBUDDY_SESSION_ID"),
                        help="由 WorkBuddy 解析的当前任务标识")
    parser.add_argument("request", nargs="?", help="JSON；省略时从标准输入读取")
    args = parser.parse_args()
    try:
        raw = args.request if args.request is not None else sys.stdin.read(65537)
        if len(raw) > 65536:
            raise ValueError("请求超过 64K 字符")
        request = json.loads(raw)
        if not isinstance(request, dict):
            raise ValueError("请求须为 JSON 对象")
        host_session = os.environ.get("CODEBUDDY_SESSION_ID")
        if host_session and args.session_id != host_session:
            raise ValueError("请求会话与 WorkBuddy 当前任务不一致")
        output = dispatch(ROOT, args.session_id, request)
    except (ValueError, OSError, sqlite3.Error) as error:
        output = {"header": "【画像：未选择｜入口】", "error": str(error)}
    print(encode(output))
    return 1 if "error" in output else 0


if __name__ == "__main__":
    sys.exit(main())
