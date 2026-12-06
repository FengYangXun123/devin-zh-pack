#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Devin Desktop 简体中文语言包 · 统一安装器（外壳 + 可选内核）

跨平台（Windows / macOS / Linux），仅用 Python 标准库。

  python install.py               # 安装外壳汉化（React 界面层，99.9% 覆盖）
  python install.py --kernel      # 同时安装内核语言包扩展（编辑器层，74.3%）
  python install.py --check       # 体检：只读，报告词典对当前构建的覆盖率
  python install.py --remove      # 卸载（恢复英文；--kernel 时连扩展一起卸）
  python install.py --app <path>  # 手动指定 resources/app 目录

原理（与 claude-zh-cn / antigravity 参考案同类，但无需拆包封包）：
Devin 的外壳资源是散装 JS（不在 asar 里），且 product.json 的校验和
不覆盖 devin-webapp-host/assets/ —— 注入 = 新增一个 zh 资源 chunk +
在 i18next 语言注册表追加一行，共两处；首次运行自动备份原文件（.zhorig），
--remove 一键还原。内核层走官方语言包扩展机制（本包自带预合并扩展，
不要求机器上装有 VS Code）。

退出码：0 成功 / 2 路径或兼容性错误 / 3 Devin 正在运行 / 4 语法自检失败
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys

PACK_DIR = os.path.dirname(os.path.abspath(__file__))
PAYLOAD = os.path.join(PACK_DIR, "payload")
ZH_JSON = os.path.join(PAYLOAD, "webapp-zh.json")
LANGPACK_DIRNAME = "ms-ceintl.vscode-language-pack-zh-hans-1.131.2026090407"
LANGPACK_SRC = os.path.join(PAYLOAD, "langpack", LANGPACK_DIRNAME)
CHECKSUMS = os.path.join(PACK_DIR, "checksums.txt")

CHUNK_NAME = "chunk-zh-r1.js"
BACKUP_SUFFIX = ".zhorig"
META_SUFFIX = ".zhorig.meta"
ASSETS_REL = os.path.join("out", "vs", "workbench", "devin-webapp-host", "assets")

ENTRY_SIG = "code:`en`"                       # 语言注册表就在含这个串的 chunk 里
ANCHOR_SIG = re.compile(r"chunk-de-[A-Za-z0-9_-]+\.js")   # 注册表末项（德语）锚点
PATCH_MARK = "code:`zh`"

PACK_ID = "ms-ceintl.vscode-language-pack-zh-hans"
PACK_UUID = "e4ee7751-6514-4731-9cdb-7580ffa9e70b"
PACK_VERSION = "1.131.2026090407"


def die(code: int, msg: str) -> "NoReturn":  # type: ignore[valid-type]
    print(f"[错误] {msg}", file=sys.stderr)
    sys.exit(code)


def sha256_of(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


# ---------------------------------------------------------------- payload 完整性

def verify_payload() -> None:
    if not os.path.exists(ZH_JSON):
        die(2, f"缺少词典文件 {ZH_JSON} —— 安装包不完整，请重新下载")
    if not os.path.exists(CHECKSUMS):
        return  # 旧版包没有清单，跳过
    ok = True
    for line in open(CHECKSUMS, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        digest, _, rel = line.partition("  ")
        p = os.path.join(PACK_DIR, rel.replace("/", os.sep))
        if not os.path.exists(p):
            continue  # 清单里可能列出可选项
        if sha256_of(p) != digest.strip():
            print(f"[校验失败] {rel}")
            ok = False
    if not ok:
        die(2, "安装包文件校验不一致（下载损坏或被篡改），请重新下载")


# ---------------------------------------------------------------- 定位安装

def guess_app_dir() -> str:
    sysname = platform.system()
    if sysname == "Windows":
        return os.path.expandvars(r"%LOCALAPPDATA%\Programs\Devin\resources\app")
    if sysname == "Darwin":
        return "/Applications/Devin.app/Contents/Resources/app"
    return "/usr/share/devin-desktop/resources/app"


def find_assets(app: str) -> str:
    cand = os.path.join(app, ASSETS_REL)
    if os.path.isdir(cand):
        return cand
    for root, _dirs, _files in os.walk(app):
        if root.replace("\\", "/").endswith("devin-webapp-host/assets"):
            return root
    die(2, f"在 {app} 下找不到 devin-webapp-host/assets —— 这不是 Devin 安装目录"
           f"（或版本过旧），可用 --app 指定 resources/app 路径")


def devin_running() -> bool:
    """Best-effort 进程检测（Devin 主进程名 Devin.exe / Devin）。

    手动 bytes 解码：不同环境的控制台代码页不同（GBK/UTF-8），text=True 会
    在读取线程里抛 UnicodeDecodeError 并打印噪音 traceback。
    """
    try:
        if platform.system() == "Windows":
            out = subprocess.run(
                ["tasklist", "/FI", "IMAGENAME eq Devin.exe", "/NH"],
                capture_output=True, timeout=15).stdout or b""
            return b"Devin.exe" in out
        out = subprocess.run(["pgrep", "-x", "Devin"],
                             capture_output=True, timeout=15)
        return out.returncode == 0
    except Exception:  # noqa: BLE001 —— 检测失败不阻塞，仅提示
        return False


def find_entry(assets: str) -> str:
    hits: list[tuple[int, str]] = []
    for name in os.listdir(assets):
        if not name.endswith(".js"):
            continue
        p = os.path.join(assets, name)
        try:
            src = open(p, encoding="utf-8", errors="surrogateescape").read()
        except OSError:
            continue
        if ENTRY_SIG in src and ANCHOR_SIG.search(src):
            hits.append((len(src), p))
    if not hits:
        die(2, f"在 {assets} 中找不到语言注册表（构建变更？）——请到项目仓库反馈版本号")
    hits.sort(reverse=True)
    if len(hits) > 1:
        print(f"提示：{len(hits)} 个疑似注册表文件，取最大者")
    return hits[0][1]


# ---------------------------------------------------------------- 外壳安装

def load_zh() -> dict:
    return json.load(open(ZH_JSON, encoding="utf-8"))


def emit_chunk(assets: str) -> int:
    zh = load_zh()
    ns_count = len(zh)
    leaves = 0

    def count(o):
        nonlocal leaves
        for v in o.values():
            if isinstance(v, dict):
                count(v)
            else:
                leaves += 1

    count(zh)
    body = (
        "// Devin Chinese (Simplified) resource pack, generated by devin-zh-pack.\n"
        f"// namespaces={ns_count} leaves={leaves}\n"
        f"export default ({json.dumps(zh, ensure_ascii=False, separators=(',', ':'))});\n"
    )
    with open(os.path.join(assets, CHUNK_NAME), "w", encoding="utf-8") as fh:
        fh.write(body)
    print(f"写入 {CHUNK_NAME}（{ns_count} 个命名空间 / {leaves} 条）")
    return leaves


def patch_registry(assets: str, entry: str) -> None:
    backup = entry + BACKUP_SUFFIX
    meta_path = entry + META_SUFFIX
    src_now = open(entry, encoding="utf-8", errors="surrogateescape").read()

    if PATCH_MARK not in src_now:
        # 未打补丁的原始文件：若已有备份且哈希不同 → OTA 更新过，重建基线
        if os.path.exists(backup) and os.path.exists(meta_path):
            old_meta = json.load(open(meta_path, encoding="utf-8"))
            if old_meta.get("sha256") != hashlib.sha256(
                    src_now.encode("utf-8", "surrogateescape")).hexdigest():
                print("检测到 Devin 已更新（entry 内容变化），重建基线备份")
        if not os.path.exists(backup):
            shutil.copy2(entry, backup)
            with open(meta_path, "w", encoding="utf-8") as fh:
                json.dump({"sha256": hashlib.sha256(
                    src_now.encode("utf-8", "surrogateescape")).hexdigest(),
                    "entry": os.path.basename(entry)}, fh, ensure_ascii=False)
            print(f"已备份原文件 -> {os.path.basename(backup)}")

    src = open(backup, encoding="utf-8", errors="surrogateescape").read()
    if PATCH_MARK in src:
        print("注册表已包含 zh 条目（刷新 chunk 即可）")
    else:
        m = ANCHOR_SIG.search(src)
        if not m:
            die(2, "找不到注册表锚点（chunk-de-*.js）——构建变更，请到项目仓库反馈")
        close = src.find(")}]", m.end())
        if close < 0:
            die(2, "找不到注册表闭合括号——构建变更，请到项目仓库反馈")
        snippet = (
            ",{code:`zh`,label:`简体中文`,"
            f"translation:()=>import(`./{CHUNK_NAME}`).then(e=>e.default)}}"
        )
        src = src[: close + 2] + snippet + src[close + 2:]
        print("已在语言注册表插入 zh 条目")

    with open(entry, "w", encoding="utf-8", errors="surrogateescape") as fh:
        fh.write(src)


def verify_syntax(assets: str, entry: str) -> None:
    node = shutil.which("node")
    if not node:
        print("（未检测到 node，跳过语法自检——不影响安装）")
        return
    for name in (os.path.basename(entry), CHUNK_NAME):
        proc = subprocess.run([node, "--check", os.path.join(assets, name)],
                              capture_output=True, text=True)
        if proc.returncode != 0:
            sys.stderr.write(proc.stderr)
            die(4, f"语法自检失败：{name}")
    print("语法自检通过（entry + zh chunk）")


def install_shell(app: str) -> None:
    assets = find_assets(app)
    entry = find_entry(assets)
    print(f"安装目录: {app}")
    print(f"entry 文件: {os.path.basename(entry)}")
    emit_chunk(assets)
    patch_registry(assets, entry)
    verify_syntax(assets, entry)
    print("\n完成。重启 Devin 后：Settings/偏好 → Display Language → 简体中文")
    print("（部分界面刷新即生效；内核界面需 --kernel）")


def remove_shell(app: str) -> None:
    assets = find_assets(app)
    entry = find_entry(assets)
    backup = entry + BACKUP_SUFFIX
    if os.path.exists(backup):
        shutil.copy2(backup, entry)
        os.remove(backup)  # 还原成功后备份无用途，留着会让卸载器残留外来文件
        print(f"已还原 {os.path.basename(entry)}（备份已清）")
    else:
        print("没有找到备份（.zhorig），跳过还原——若曾手动改动请自行处理")
    chunk = os.path.join(assets, CHUNK_NAME)
    if os.path.exists(chunk):
        os.remove(chunk)
        print(f"已移除 {CHUNK_NAME}")
    for extra in (entry + META_SUFFIX,):
        if os.path.exists(extra):
            os.remove(extra)
    print("外壳已恢复英文。重启 Devin 生效。")


# ---------------------------------------------------------------- --check 体检

# --check 用到的轻量 catalog 解析器（与 case 工具 extract-js-catalogs.py 同构）。
class ParseError(Exception):
    pass


class Parser:
    def __init__(self, src: str):
        self.src = src
        self.n = len(src)

    def ws(self, i: int) -> int:
        while i < self.n and self.src[i] in " \t\r\n":
            i += 1
        return i

    def string(self, i: int):
        q = self.src[i]
        i += 1
        buf = []
        while i < self.n:
            c = self.src[i]
            if c == "\\":
                nxt = self.src[i + 1] if i + 1 < self.n else ""
                if nxt == "u":
                    try:
                        buf.append(chr(int(self.src[i + 2:i + 6], 16)))
                        i += 6
                        continue
                    except ValueError:
                        buf.append(nxt)
                else:
                    buf.append(nxt)
                i += 2
                continue
            if c == q:
                return "".join(buf), i + 1
            if q == "`" and c == "$" and i + 1 < self.n and self.src[i + 1] == "{":
                depth = 0
                j = i + 1
                while j < self.n:
                    if self.src[j] == "{":
                        depth += 1
                    elif self.src[j] == "}":
                        depth -= 1
                        if depth == 0:
                            break
                    j += 1
                buf.append("{{INTERP}}")
                i = j + 1
                continue
            buf.append(c)
            i += 1
        raise ParseError("unterminated string")

    def value(self, i: int):
        i = self.ws(i)
        if i >= self.n:
            raise ParseError("eof")
        c = self.src[i]
        if c in "\"'`":
            return self.string(i)
        if c == "{":
            return self.obj(i)
        if c == "[":
            i += 1
            out = []
            while True:
                i = self.ws(i)
                if i < self.n and self.src[i] == "]":
                    return out, i + 1
                v, i = self.value(i)
                out.append(v)
                i = self.ws(i)
                if i < self.n and self.src[i] == ",":
                    i += 1
        j = i
        while j < self.n and self.src[j] not in ",}]":
            j += 1
        tok = self.src[i:j].strip()
        if tok in ("true", "false", "!0", "!1"):
            return tok in ("true", "!0"), j
        if tok in ("null", "void 0", "undefined"):
            return None, j
        try:
            return float(tok), j
        except ValueError:
            return tok, j

    def obj(self, i: int):
        i += 1
        out = {}
        while True:
            i = self.ws(i)
            if i >= self.n:
                raise ParseError("eof in object")
            if self.src[i] == "}":
                return out, i + 1
            c = self.src[i]
            if c in "\"'`":
                key, i = self.string(i)
            else:
                j = i
                while j < self.n and self.src[j] not in ":,}":
                    j += 1
                key = self.src[i:j].strip()
                i = j
            i = self.ws(i)
            if i >= self.n or self.src[i] != ":":
                raise ParseError(f"expected ':' after key {key!r}")
            v, i = self.value(i + 1)
            out[key] = v
            i = self.ws(i)
            if i < self.n and self.src[i] == ",":
                i += 1


def balanced(src: str, open_at: int) -> int:
    pairs = {"{": "}", "[": "]", "(": ")"}
    stack = []
    i = open_at
    n = len(src)
    while i < n:
        c = src[i]
        if c in "\"'`":
            j = i + 1
            while j < n:
                if src[j] == "\\":
                    j += 2
                    continue
                if src[j] == c:
                    break
                j += 1
            i = j + 1
            continue
        if c in pairs:
            stack.append(pairs[c])
        elif stack and c == stack[-1]:
            stack.pop()
            if not stack:
                return i + 1
        i += 1
    raise ParseError("unbalanced")


def json_parse_payload(src: str, at: int):
    """Parse the payload of `X = JSON.parse("...")` starting just past the paren.

    Template literals carry nested JSON needing one escape level peeled;
    `${...}` interpolations become {{INTERP}} (same as the case extractor)."""
    i = at
    while i < len(src) and src[i] in " \t\r\n":
        i += 1
    if i >= len(src) or src[i] not in "\"'`":
        return None
    q = src[i]
    i += 1
    buf = []
    n = len(src)
    while i < n:
        c = src[i]
        if c == "\\":
            buf.append(src[i:i + 2])
            i += 2
            continue
        if c == q:
            break
        buf.append(c)
        i += 1
    raw = "".join(buf)
    if q == "`":
        out = []
        i = 0
        while i < len(raw):
            if raw[i] == "\\" and i + 1 < len(raw):
                out.append(raw[i + 1])
                i += 2
                continue
            if raw[i] == "$" and i + 1 < len(raw) and raw[i + 1] == "{":
                depth = 0
                j = i + 1
                while j < len(raw):
                    if raw[j] == "{":
                        depth += 1
                    elif raw[j] == "}":
                        depth -= 1
                        if depth == 0:
                            break
                    j += 1
                out.append("{{INTERP}}")
                i = j + 1
                continue
            out.append(raw[i])
            i += 1
        raw = "".join(out)
    try:
        obj = json.loads(raw)
    except Exception:  # noqa: BLE001
        return None
    return obj if isinstance(obj, dict) else None


def flat(obj, prefix=""):
    for k, v in obj.items():
        p = f"{prefix}.{k}" if prefix else k
        if isinstance(v, dict):
            yield from flat(v, p)
        else:
            yield p, v


def leaf(node, parts):
    cur = node
    for p in parts:
        if not isinstance(cur, dict) or p not in cur:
            return None
        cur = cur[p]
    return cur if isinstance(cur, str) else None


def run_check(app: str) -> int:
    """只读体检：词典对当前构建的键覆盖率 + 安装状态。"""
    assets = find_assets(app)
    entry = find_entry(assets)
    src = open(entry, encoding="utf-8", errors="surrogateescape").read()

    reg_start = None
    reg_re = re.compile(r"[A-Za-z_$][\w$]*=\{([A-Za-z_$][\w$]*:[A-Za-z_$][\w$]*,){20,}")
    for m in reg_re.finditer(src):
        if m.group(0).endswith("{}"):
            continue
        reg_start = m.start() + m.group(0).index("{")
        break
    if reg_start is None:
        die(2, "找不到 catalog 注册表")
    registry, _ = Parser(src[reg_start:balanced(src, reg_start)]).obj(0)

    en_keys = set()
    parsed = 0
    for ns, var in registry.items():
        best, best_n = None, 0
        # 两种赋值形态都要收：对象字面量与 JSON.parse(...)（大 catalog 用后者）
        for m in re.finditer(rf"(?<![\w$.]){re.escape(var)}\s*=\s*JSON\.parse\(", src):
            node = json_parse_payload(src, m.end())
            if node is None:
                continue
            n = sum(1 for _ in flat(node))
            if n > best_n:
                best, best_n = node, n
        for m in re.finditer(rf"(?<![\w$.]){re.escape(var)}\s*=\s*(?=\{{)", src):
            try:
                node, _ = Parser(src[m.end():balanced(src, m.end())]).obj(0)
            except ParseError:
                node = None
            if node is None:
                continue
            n = sum(1 for _ in flat(node))
            if n > best_n:
                best, best_n = node, n
        if best is None:
            continue
        parsed += 1
        for k, _v in flat(best):
            en_keys.add(f"{ns}.{k}")

    zh = load_zh()
    zh_keys = {f"{ns}.{k}" for ns, bag in zh.items() for k, _ in flat(bag)}
    cover = len(en_keys & zh_keys)
    ratio = cover / max(len(en_keys), 1)

    print(f"构建 catalog: {parsed}/{len(registry)} ns, {len(en_keys)} 键")
    print(f"词典覆盖: {cover}/{len(en_keys)} = {ratio:.2%}")
    if ratio < 0.97:
        miss_ns: dict[str, int] = {}
        for k in en_keys - zh_keys:
            miss_ns[k.split(".")[0]] = miss_ns.get(k.split(".")[0], 0) + 1
        top = sorted(miss_ns.items(), key=lambda kv: -kv[1])[:10]
        print("⚠️ 覆盖率偏低（上游改版？），缺词最多的命名空间：")
        for ns, n in top:
            print(f"   {ns}: {n}")
        print("-> 建议到项目仓库查看是否有新版词典")
        return 1

    patched = PATCH_MARK in src
    backup_ok = os.path.exists(entry + BACKUP_SUFFIX)
    chunk_ok = os.path.exists(os.path.join(assets, CHUNK_NAME))
    state = "已安装" if (patched and chunk_ok and backup_ok) else "未安装/不完整"
    print(f"安装状态: {state}（registry={'√' if patched else '×'} "
          f"chunk={'√' if chunk_ok else '×'} backup={'√' if backup_ok else '×'}）")
    print("✅ 覆盖率健康，词典适用当前构建")
    return 0


# ---------------------------------------------------------------- 内核扩展

def devin_user_dir() -> str:
    return os.path.join(os.path.expanduser("~"), ".devin")


def clear_kernel_nls_cache() -> None:
    """清理内核语言包运行时缓存（%APPDATA%/Devin/clp）。缓存按扩展身份做键，
    payload 更新而版本号不变时运行时仍供旧译文（M3 实测：补译装机后 toast
    仍英文——copytree 保留原始 mtime，缓存校验器视为未变更）。装完即清，
    下次启动按刚装的扩展重建。只在 Devin 已退出时才会走到。"""
    bases = [os.environ.get("APPDATA"),
             os.path.expanduser(os.path.join("~", "Library", "Application Support")),
             os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser(os.path.join("~", ".config"))]
    removed = 0
    for base in filter(None, bases):
        clp_root = os.path.join(base, "Devin", "clp")
        if not os.path.isdir(clp_root):
            continue
        for name in os.listdir(clp_root):
            if not (name.endswith(".zh-cn") or name == "languagePacks.json"):
                continue
            path = os.path.join(clp_root, name)
            if os.path.isdir(path):
                shutil.rmtree(path, ignore_errors=True)
            else:
                try:
                    os.remove(path)
                except OSError:
                    continue
            removed += 1
            print(f"已清理内核语言包缓存: {path}")
    if not removed:
        print("无内核语言包缓存需要清理")


def locale_entry(newline: str) -> str:
    return newline.join((',', '', '\t// Display language.', '\t"locale": "zh-cn"'))


def install_kernel() -> None:
    if not os.path.isdir(LANGPACK_SRC):
        die(2, f"缺少内核语言包 {LANGPACK_SRC} —— 安装包不完整")
    ext_root = os.path.join(devin_user_dir(), "extensions")
    target = os.path.join(ext_root, LANGPACK_DIRNAME)
    os.makedirs(ext_root, exist_ok=True)
    if os.path.isdir(target):
        shutil.rmtree(target, ignore_errors=True)
    shutil.copytree(LANGPACK_SRC, target)
    print(f"语言包扩展 -> {target}")

    ext_index = os.path.join(ext_root, "extensions.json")
    idx: list[dict] = []
    if os.path.exists(ext_index):
        try:
            idx = json.load(open(ext_index, encoding="utf-8"))
        except Exception:  # noqa: BLE001
            idx = []
    idx = [e for e in idx if e.get("identifier", {}).get("id") != PACK_ID]
    idx.append({
        "identifier": {"id": PACK_ID, "uuid": PACK_UUID},
        "version": PACK_VERSION,
        "location": {"$mid": 1, "path": "/" + target.replace("\\", "/"), "scheme": "file"},
        "relativeLocation": LANGPACK_DIRNAME,
        "metadata": {
            "isApplicationScoped": True, "isMachineScoped": False,
            "isBuiltin": False, "pinned": False, "source": "gallery",
            "id": PACK_UUID, "targetPlatform": "undefined", "updated": True,
            "private": False, "isPreReleaseVersion": False,
            "hasPreReleaseVersion": False, "preRelease": False,
        },
    })
    with open(ext_index, "w", encoding="utf-8") as fh:
        json.dump(idx, fh, ensure_ascii=False, indent=1)
    print("已注册到 extensions.json")

    argv_path = os.path.join(devin_user_dir(), "argv.json")
    if os.path.exists(argv_path):
        with open(argv_path, encoding="utf-8", newline="") as fh:
            text = fh.read()
        if '"locale"' not in text:
            pos = text.rfind("\n}")
            if pos > 0:
                newline = "\r\n" if text[pos - 1] == "\r" else "\n"
                pos += 1 - len(newline)
                with open(argv_path, "w", encoding="utf-8", newline="") as fh:
                    fh.write(text[:pos] + locale_entry(newline) + text[pos:])
                print("已在 argv.json 设定 locale=zh-cn")
    clear_kernel_nls_cache()
    print("内核语言包安装完成（重启 Devin 后，编辑器/菜单区生效）")


def remove_kernel() -> None:
    target = os.path.join(devin_user_dir(), "extensions", LANGPACK_DIRNAME)
    if os.path.isdir(target):
        shutil.rmtree(target, ignore_errors=True)
        print(f"已移除 {target}")
    ext_index = os.path.join(devin_user_dir(), "extensions", "extensions.json")
    if os.path.exists(ext_index):
        idx = json.load(open(ext_index, encoding="utf-8"))
        idx = [e for e in idx if e.get("identifier", {}).get("id") != PACK_ID]
        with open(ext_index, "w", encoding="utf-8") as fh:
            json.dump(idx, fh, ensure_ascii=False, indent=1)
        print("已从 extensions.json 注销")
    # install_kernel 在 argv.json 留的 locale 也要回收，否则「卸载恢复英文」
    # 留尾巴（内核无语言包时 zh-cn 会触发「语言包不可用」提示）。只删本包
    # 写入的精确形态：用户自己设过 locale 的不动。
    argv_path = os.path.join(devin_user_dir(), "argv.json")
    if os.path.exists(argv_path):
        with open(argv_path, encoding="utf-8", newline="") as fh:
            text = fh.read()
        patched = text.replace(locale_entry("\r\n"), "").replace(locale_entry("\n"), "")
        if patched != text:
            with open(argv_path, "w", encoding="utf-8", newline="") as fh:
                fh.write(patched)
            print("已从 argv.json 移除 locale=zh-cn")


# ---------------------------------------------------------------- 交互菜单

def pause_anykey() -> None:
    """操作完成后按任意键退出（Windows 控制台读任意键；POSIX 或管道输入
    退化为回车/直接通过——headless 测试不被阻塞）。"""
    print()
    if sys.stdin is not None and sys.stdin.isatty():
        try:
            import msvcrt
            print("按任意键退出…", end="", flush=True)
            msvcrt.getch()
            print()
            return
        except ImportError:
            pass
    try:
        input("按回车键退出…")
    except EOFError:
        pass


def run_menu(app: str) -> int:
    """双击入口的交互菜单（一次性：执行完所选操作、按任意键即退出，
    不回菜单循环）。中文菜单放在 python 侧：Windows 控制台输出走
    Unicode API，不受批处理文件编码/控制台码页的坑影响。"""
    while True:
        print()
        print("=" * 50)
        print("  Devin Desktop 简体中文语言包  v0.1.0")
        print("  外壳 33,894 条 (99.9%)  +  内核语言包 (74.3%)")
        print("=" * 50)
        print("  [1] 安装外壳汉化")
        print("  [2] 安装外壳 + 内核 （推荐）")
        print("  [3] 体检（覆盖率/安装状态，只读）")
        print("  [4] 卸载（恢复英文）")
        print("  [q] 退出")
        try:
            choice = input("请选择: ").strip().lower()
        except EOFError:
            return 0
        if choice in ("q", "quit", "exit"):
            return 0
        if choice not in ("1", "2", "3", "4"):
            print("无效选择，请输入 1-4 或 q")
            continue
        done = False
        try:
            if choice == "1":
                install_shell(app)
                done = True
            elif choice == "2":
                install_shell(app)
                install_kernel()
                done = True
            elif choice == "3":
                run_check(app)
            elif choice == "4":
                remove_shell(app)
                remove_kernel()
        except SystemExit as e:  # die() 报错后仍停一拍让用户看清，再退出
            print(f"（操作未完成，退出码 {e.code}；如需帮助请看 README）")
        if done and choice in ("1", "2"):
            print("\n提示：Devin 自动更新会还原汉化（界面回英文），"
                  "更新完成后重跑本安装器即可恢复中文。")
        pause_anykey()
        return 0


# ---------------------------------------------------------------- main

def main() -> int:
    ap = argparse.ArgumentParser(
        description="Devin Desktop 简体中文语言包安装器",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--menu", action="store_true",
                    help="交互菜单（Windows 双击 安装汉化.bat 时进入）")
    ap.add_argument("--app", default=None, help="手动指定 resources/app 目录")
    ap.add_argument("--kernel", action="store_true", help="同时安装/卸载内核语言包扩展")
    ap.add_argument("--remove", action="store_true", help="卸载（还原英文）")
    ap.add_argument("--check", action="store_true", help="只读体检（覆盖率 + 安装状态）")
    ap.add_argument("--force", action="store_true", help="Devin 运行中仍然执行（不推荐）")
    args = ap.parse_args()

    verify_payload()
    app = args.app or guess_app_dir()
    if not os.path.isdir(app):
        die(2, f"找不到 Devin 安装目录 {app}\n"
               "请用 --app 指定 <安装目录>/resources/app；"
               "Windows 默认 %LOCALAPPDATA%\\Programs\\Devin\\resources\\app")

    if devin_running() and not args.force:
        die(3, "Devin 正在运行——请完全退出后重试（涉及用户数据，安全第一）；"
               "确信无碍可用 --force")

    if args.menu:
        return run_menu(app)
    if args.check:
        return run_check(app)
    if args.remove:
        remove_shell(app)
        if args.kernel:
            remove_kernel()
        return 0
    install_shell(app)
    if args.kernel:
        install_kernel()
    return 0


if __name__ == "__main__":
    sys.exit(main())
