"""只读核对 Markdown 台账的索引、活动表和任务首页。"""

import argparse
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote


STATES = ("进行中", "等待", "暂停", "阻塞", "已关闭")
STATE_PREFIX = re.compile(rf"({'|'.join(STATES)})(?:$|[\s，。,（(；;：:、/])")
TOP_FIELDS = ("目标与授权", "状态", "停点与证据", "下一步")
LINK_COLUMNS = ("工作页", "日志", "原日志", "工作记录", "目标")
WORK_ID = re.compile(r"\d{4}-\d{2}-\d{2}-[^\r\n/\\]+")
LINK = re.compile(r'\[[^\]]*\]\(\s*(?:<([^>]+)>|([^\s]+?))(?:\s+"[^"]*")?\s*\)')
SEPARATOR = re.compile(r":?-{3,}:?")


@dataclass(frozen=True)
class Row:
    line: int
    ids: tuple[str, ...]
    link: str
    state: str


def local_path(root, base, name):
    if not name or re.match(r"(?:[A-Za-z][\w+.-]*:|[/\\])", name):
        raise ValueError(f"需要项目内的相对路径：{name!r}")
    path = (base / name).resolve()
    if not path.is_relative_to(root):
        raise ValueError(f"路径越出项目：{name}")
    return path


def home_path(root, source, cell):
    match = LINK.fullmatch(cell)
    if not match:
        raise ValueError(f"工作页列需要一个 Markdown 链接：{cell!r}")
    target = unquote(re.split(r"[?#]", match.group(1) or match.group(2), maxsplit=1)[0])
    path = local_path(root, source.parent, target)
    if path.suffix.lower() != ".md" or not path.is_file():
        raise ValueError(f"找不到 Markdown 工作页：{target}")
    return path


def table_cells(line):
    if "|" not in line:
        return []
    body = line.strip().removeprefix("|").removesuffix("|")
    return [part.strip() for part in re.split(r"(?<!\\)\|", body)]


def read_rows(path, active=False):
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    rows = []
    columns = None
    fence = ""
    found = False
    for n, line in enumerate(lines):
        stripped = line.lstrip()
        marker = re.match(r"(`{3,}|~{3,})", stripped)
        if fence:
            if stripped.startswith(fence) and not stripped.rstrip().strip(fence[0]):
                fence = ""
            continue
        if marker:
            fence = marker.group()
            columns = None
            continue
        cells = table_cells(line)
        if not cells:
            columns = None
            continue
        divider = table_cells(lines[n + 1]) if n + 1 < len(lines) else []
        if len(divider) == len(cells) and all(SEPARATOR.fullmatch(c) for c in divider):
            columns = None
            names = [re.sub(r"[\s`*]", "", c).lower() for c in cells]
            id_col = next((i for i, c in enumerate(names) if c in ("id", "工作id", "主工作id")), None)
            link_col = next((names.index(c) for c in LINK_COLUMNS if c in names), None)
            if id_col is not None and link_col is not None and (not active or "状态" in names):
                columns = (id_col, link_col, names.index("状态") if active else None)
                found = True
            continue
        if columns is None or all(SEPARATOR.fullmatch(c) for c in cells):
            continue
        id_col, link_col, state_col = columns
        # 补齐缺失的末列，后续诊断仍能指向原表格行。
        cells.extend([""] * (max(id_col, link_col, state_col or 0) + 1 - len(cells)))
        tokens = re.findall(r"`([^`]+)`|([^`·、,，;；]+)", cells[id_col])
        ids = tuple(value for quoted, plain in tokens if (value := (quoted or plain).strip()))
        rows.append(Row(n + 1, ids, cells[link_col], cells[state_col] if active else ""))
    if not found:
        required = "工作 ID、状态和工作页" if active else "工作 ID 和工作页"
        raise ValueError(f"找不到含{required}列的 Markdown 表格")
    return rows


def known_state(value):
    match = STATE_PREFIX.match(value.strip().strip("`*_"))
    return match.group(1) if match else None


def read_top(path):
    fields = {}
    with path.open(encoding="utf-8-sig") as stream:
        for line in stream:
            line = line.strip().replace("**", "")
            if re.match(r"^#{1,6}\s", line):
                if line.startswith("# ") or line in ("## 最小续接资料", "## 续接摘要", "## 当前续接资料"):
                    continue
                break
            if re.match(r"^(`{3,}|~{3,})", line):
                break
            field = re.match(r"^[-*]\s*(目标与授权|状态(?:与最后确认停点)?|停点与证据|下一步)\s*(?:[:：]|为)\s*(.*)", line)
            if field:
                key, value = field.groups()
                fields.setdefault("状态" if key.startswith("状态") else key, value)
    return fields


def check(root, index, status, selected):
    errors = []
    reviews = []
    tables = []
    for source, active in ((index, False), (status, True)):
        try:
            tables.append(read_rows(source, active))
        except (OSError, UnicodeError, ValueError) as exc:
            errors.append(f"{source.relative_to(root)}：{exc}")
    if errors:
        return errors, reviews, 0
    catalog, activity = tables
    goals = [r for r in catalog if selected is None or selected in r.ids]
    if selected and not goals:
        errors.append(f"{index.relative_to(root)}：找不到工作 ID {selected}")
    scope = {key for row in goals for key in row.ids}
    occurrences = Counter(key for row in catalog for key in row.ids)
    paths = {}
    home_states = {}
    working = set()
    for row in goals:
        at = f"{index.relative_to(root)}:{row.line}"
        if not row.ids:
            errors.append(f"{at} 缺少工作 ID")
            continue
        key = row.ids[0]
        for alias in row.ids:
            if not WORK_ID.fullmatch(alias):
                errors.append(f"{at} 工作 ID 格式错误：{alias}")
            if occurrences[alias] > 1:
                errors.append(f"{at} 重复 ID {alias}")
        try:
            path = home_path(root, index, row.link)
            file_id = path.parent.name if path.name == "工作.md" else path.stem
            if WORK_ID.fullmatch(file_id) and file_id not in row.ids:
                errors.append(f"{at} 工作页的 ID {file_id} 与索引不一致")
            if path in paths:
                errors.append(f"{at} 与 {paths[path]} 共用工作页，应核对是否为同一目标")
            paths[path] = key
            fields = read_top(path)
            where = path.relative_to(root)
            if selected:
                print(f"{key} → {where.as_posix()}")
            canonical = path.name == "工作.md" and (path.parent.name == key or "目标与授权" in fields)
            if canonical:
                for name in TOP_FIELDS:
                    if not fields.get(name):
                        errors.append(f"{where}：顶部缺少{name}")
            state = known_state(fields.get("状态", ""))
            if state is None:
                reviews.append(f"{where}：请人工核对顶部状态和活动登记")
            home_states[key] = (path, state)
        except (OSError, UnicodeError, ValueError) as exc:
            errors.append(f"{at} {key}：{exc}")

    for row in activity:
        if selected and not scope.intersection(row.ids):
            continue
        at = f"{status.relative_to(root)}:{row.line}"
        if len(row.ids) != 1:
            errors.append(f"{at} 活动项应登记一个主工作 ID")
            continue
        key = row.ids[0]
        if key not in home_states:
            errors.append(f"{at} {key} 没有对应主 ID 的有效索引入口")
            continue
        if key in working:
            errors.append(f"{at} 重复活动项 {key}")
        working.add(key)
        path, state = home_states[key]
        try:
            if home_path(root, status, row.link) != path:
                errors.append(f"{at} {key} 的工作页与索引不一致")
        except (OSError, UnicodeError, ValueError) as exc:
            errors.append(f"{at} {key}：{exc}")
        current = known_state(row.state)
        if "已关闭" in (state, current):
            errors.append(f"{at} 已关闭的 {key} 仍在活动表")
        elif current is None:
            reviews.append(f"{at} {key}：请人工核对活动状态 {row.state!r}")
        elif state and state != current:
            errors.append(f"{at} {key} 活动状态 {current} 与工作页 {state} 不一致")
    for key, (path, state) in home_states.items():
        if state and state != "已关闭" and key not in working:
            errors.append(f"{path.relative_to(root)}：{key} 为{state}，活动表缺少该目标")
    return errors, reviews, len(goals)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="项目根目录")
    parser.add_argument("--work", help="仅检查指定的主 ID 或旧 ID")
    parser.add_argument("--index", default="logs/INDEX.md", help="项目内的历史索引")
    parser.add_argument("--status", default="STATUS.md", help="项目内的活动表")
    args = parser.parse_args()
    try:
        root = args.project.resolve()
        errors, reviews, count = check(root, local_path(root, root, args.index),
                                      local_path(root, root, args.status), args.work)
    except (OSError, ValueError) as exc:
        errors, reviews, count = [str(exc)], [], 0
    for message in errors:
        print("错误", message, file=sys.stderr)
    for message in reviews:
        print("人工复核", message)
    print(f"核对 {count} 个目标，{len(errors)} 个错误，{len(reviews)} 项需人工复核。")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
