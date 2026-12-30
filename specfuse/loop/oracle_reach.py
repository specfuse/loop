#!/usr/bin/env python3
#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""Static check: does a gate's `feature_oracle` name a file a later unit creates?

An oracle that names a file no unit has produced yet is red after every unit
that runs before the producer, so the first attempt of the first unit can never
pass the driver's per-attempt oracle (FEAT-LOOP-2026-0262, gate 2). This module
reads the plan and the units' frontmatter, never runs the oracle, and reports
one `Finding` per (gate, needed path) with the units it is red after and the
fix (FEAT-LOOP-2026-0265, PLAN.md decisions 5-18).

`lint_plan.py` owns printing and severity; this module owns the mapping, the
dispatch-order simulation and the finding type.
"""

from __future__ import annotations

import ast
import fnmatch
import json
import re
import shlex
from dataclasses import dataclass
from pathlib import Path

# A status the driver dispatches as `pending` (`draft` is armed before a run;
# an `in_progress` unit is reset to `pending` when the next run starts).
_AS_PENDING = {"draft": "pending", "in_progress": "pending"}
_GLOB_CHARS = "*?["
# A feature past this is not worth warning about (decision 15).
_FINISHED_FEATURE = frozenset({"done", "abandoned"})


@dataclass(frozen=True)
class Finding:
    """One needed-but-absent file a gate's oracle reaches."""

    gate: str                   # "<feature>/GATE-NN"
    path: str                   # repository-relative path the oracle needs
    reached_by: str             # the command token or rendered item that reaches it
    producers: tuple            # unit IDs that list it in `produces:`
    red_after: tuple            # unit IDs the oracle is red after
    first_unit: str             # the first unit the driver runs
    definite: bool = True


def _command_tokens(command: str) -> set[str]:
    """Every path-like candidate in an oracle command (decision 6(a)).

    Each shell token yields itself, the part before `::` (a pytest node id) and
    the part after `=` (`--rootdir=x`, `FILE=x`). Operators such as `&&` split
    tokens; quotes are removed.
    """
    try:
        lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
        lexer.whitespace_split = True
        tokens = list(lexer)
    except ValueError:
        tokens = command.split()
    out: set[str] = set()
    for tok in tokens:
        for cand in (tok, tok.split("::", 1)[0], tok.split("=", 1)[-1],
                     tok.split("=", 1)[-1].split("::", 1)[0]):
            cand = cand.strip().strip("\"'")
            if cand.startswith("./"):
                cand = cand[2:]
            if cand:
                out.add(cand)
    return out


def _item_in_command(item: str, command: str) -> bool:
    """True when *item* appears in *command* at a dotted segment boundary:
    `tests.test_x` matches `tests.test_x.Cls.test_y`, not `tests.test_xy`."""
    return re.search(
        r"(?<![\w.])" + re.escape(item) + r"(?![\w])", command) is not None


def _is_substantive(wu: dict) -> bool:
    from .lint_plan import GATE_PROPORTIONALITY_SUBSTANTIVE_TYPES

    return str(wu["type"]) in GATE_PROPORTIONALITY_SUBSTANTIVE_TYPES


def _word_in_command(item: str, command: str) -> bool:
    """True when *item* is a whole word of *command* (`FooTest` matches
    `-Dtest=FooTest`, not `-Dtest=FooTestX`)."""
    return re.search(r"(?<!\w)" + re.escape(item) + r"(?!\w)", command) is not None


def _selection_configs(cfg) -> list[dict]:
    """Every distinct narrow-selection config of the `code` gates in *cfg*
    (decision 6(b)); the default when *cfg* declares no code gate."""
    from .loop import DEFAULT_NARROW_SELECTION_CONFIG, resolve_narrow_selection_config

    gates = (cfg or {}).get("code") if isinstance(cfg, dict) else None
    out: list[dict] = []
    seen: set[str] = set()
    for gate in gates if isinstance(gates, list) else []:
        if not isinstance(gate, dict):
            continue
        try:
            conf = resolve_narrow_selection_config(gate)
            key = json.dumps(conf, sort_keys=True, default=str)
        except Exception:  # noqa: BLE001 - a bad gate config is verify()'s error, not ours
            continue
        if key not in seen:
            seen.add(key)
            out.append(conf)
    return out or [dict(DEFAULT_NARROW_SELECTION_CONFIG)]


def _reached_by(path: str, oracle: str, tokens: set, configs: list[dict]):
    """How *oracle* reaches *path*: the token naming it, or the rendered
    selection item (decisions 6(a), 6(b)); None when it does not."""
    from .loop import render_selected_tests

    if path in tokens:
        return path
    for conf in configs:
        if not path.startswith(tuple(conf["test_roots"])):
            continue
        try:
            items = render_selected_tests([path], conf)
        except Exception:  # noqa: BLE001 - e.g. a malformed item_template
            continue
        for item in items:
            if conf["format"] == "path":
                hit = item in tokens
            elif conf["format"] == "class_name":
                hit = _word_in_command(item, oracle)
            else:
                hit = _item_in_command(item, oracle)
            if hit:
                return item
    return None


def _produces(unit: dict, path: str) -> bool:
    """True when *unit* lists *path*, by name or by a `*?[` glob entry."""
    for entry in unit["produces"]:
        if entry == path:
            return True
        if any(c in entry for c in _GLOB_CHARS) and fnmatch.fnmatchcase(path, entry):
            return True
    return False


def _load_units(feature_dir: Path, gate_ref: dict) -> list[dict]:
    from .lint_plan import read_frontmatter  # lint_plan imports this module

    units: list[dict] = []
    for ref in gate_ref.get("work_units") or []:
        if not isinstance(ref, dict) or "file" not in ref:
            continue
        try:
            fm, _ = read_frontmatter(feature_dir / ref["file"])
        except Exception:  # noqa: BLE001 - an unreadable unit is another check's finding
            continue
        produces = fm.get("produces") or []
        if not isinstance(produces, list):
            produces = []
        units.append({
            "id": str(ref.get("id", fm.get("id", ref["file"]))),
            "type": fm.get("type", "implementation"),
            "status": _AS_PENDING.get(
                str(fm.get("status", "pending")), str(fm.get("status", "pending"))),
            "depends_on": [str(d) for d in (ref.get("depends_on") or [])
                           if isinstance(d, str)],
            "produces": [str(p) for p in produces if isinstance(p, str)],
        })
    return units


def dispatch_order(units: list[dict]) -> list[dict]:
    """The units the driver would run, in the order it would run them
    (decision 7): each wave is `stop_rules.ready_units` over the units not yet
    done, in plan order; every unit is assumed to pass. `done` units start
    landed; `blocked_human`, `abandoned` and `waiting` units never run, nor do
    their dependents."""
    from . import stop_rules

    done = {u["id"] for u in units if u["status"] == "done"}
    todo = [u for u in units if u["status"] != "done"]
    order: list[dict] = []
    while True:
        frontier = stop_rules.ready_units(todo, done)
        if not frontier:
            return order
        order.extend(frontier)
        done.update(u["id"] for u in frontier)
        todo = [u for u in todo if u["id"] not in done]


def _red_after(units: list[dict], order: list[dict], path: str) -> list[str]:
    """Substantive units in *order* the oracle is red after: *path* has not
    landed once they pass."""
    landed = any(_produces(u, path) for u in units if u["status"] == "done")
    red: list[str] = []
    for u in order:
        if _produces(u, path):
            landed = True
        if not landed and _is_substantive(u):
            red.append(u["id"])
    return red


# ---------------------------------------------------------------------------
# Python source scan (decisions 6(c), 12, 17)
# ---------------------------------------------------------------------------

_DOTTED = re.compile(r"^[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+$")


def _red_after_pending(units: list[dict], order: list[dict], path: str):
    """For a file that exists but is still being filled: the substantive units
    some producer of *path* has not landed for, and those producers."""
    producers = [u for u in units if _produces(u, path)]
    landed = {u["id"] for u in producers if u["status"] == "done"}
    red: list[str] = []
    pending: list[str] = []
    for u in order:
        if _produces(u, path):
            landed.add(u["id"])
        if not _is_substantive(u):
            continue
        missing = [p["id"] for p in producers if p["id"] not in landed]
        if missing:
            red.append(u["id"])
            pending.extend(m for m in missing if m not in pending)
    return red, pending


def _module_file(root: Path, parts: list[str]):
    """Repository-relative file of the module *parts* name, or None."""
    base = "/".join(parts)
    for rel in (base + ".py", base + "/__init__.py"):
        if (root / rel).is_file():
            return rel
    return None


def _oracle_python_files(root, oracle, tokens, configs, units):
    """The existing Python files the oracle reaches: `.py` path tokens, produced
    `.py` files the selection mapping reaches (decision 6(a), 6(b)) and the
    module file of every dotted command target. Returns the repository-relative
    paths in discovery order and the dotted targets as
    `(module file, names after the module, token)`."""
    files: list[str] = []
    targets: list[tuple] = []

    def add(rel):
        if rel not in files:
            files.append(rel)

    for tok in sorted(tokens):
        if (tok.endswith(".py") and not tok.startswith("/") and ".." not in tok
                and (root / tok).is_file()):
            add(tok)
    for u in units:
        for entry in u["produces"]:
            if (entry.endswith(".py") and not any(c in entry for c in _GLOB_CHARS)
                    and (root / entry).is_file()
                    and _reached_by(entry, oracle, tokens, configs) is not None):
                add(entry)
    for tok in sorted(tokens):
        if not _DOTTED.match(tok):
            continue
        parts = tok.split(".")
        for k in range(len(parts), 0, -1):
            rel = _module_file(root, parts[:k])
            if rel is not None:
                add(rel)
                if k < len(parts):
                    targets.append((rel, parts[k:], tok))
                break
    return files, targets


def _module_level_statements(body):
    """Statements executed when the module loads: the body, plus the bodies of
    a top-level `if` or `try`; never a function or a class. An `if` that only
    runs for the type checker or as a script is not a load-time import."""
    for node in body:
        if isinstance(node, ast.If):
            test = ast.unparse(node.test)
            if "TYPE_CHECKING" in test or "__main__" in test:
                continue
            yield from _module_level_statements(node.body)
            yield from _module_level_statements(node.orelse)
        elif isinstance(node, ast.Try):
            for part in (node.body, node.orelse, node.finalbody):
                yield from _module_level_statements(part)
            for handler in node.handlers:
                yield from _module_level_statements(handler.body)
        else:
            yield node


def _defined_names(tree: ast.Module) -> set[str]:
    out: set[str] = set()
    for node in _module_level_statements(tree.body):
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            out.add(node.name)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            out.update((a.asname or a.name.split(".")[0]) for a in node.names)
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            for tgt in (node.targets if isinstance(node, ast.Assign) else [node.target]):
                out.update(n.id for n in ast.walk(tgt) if isinstance(n, ast.Name))
    return out


def _imports(rel: str, tree: ast.Module):
    """`(line, rendered module, parts)` for every module a module-level import
    of *tree* (the file *rel*) loads; relative imports resolve against the
    file's own package. An import that cannot resolve inside the repository
    yields nothing."""
    package = rel.split("/")[:-1]
    for node in _module_level_statements(tree.body):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield node.lineno, alias.name, alias.name.split(".")
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                if node.level - 1 > len(package):
                    continue
                base = package[:len(package) - (node.level - 1)]
            else:
                base = []
            mod = node.module.split(".") if node.module else []
            dots = "." * node.level
            if mod:
                yield node.lineno, dots + ".".join(mod), base + mod
            for alias in node.names:
                if alias.name != "*":
                    full = base + mod + [alias.name]
                    yield node.lineno, dots + ".".join(mod + [alias.name]), full


def _absent_produced(root: Path, units: list[dict], parts: list[str]):
    """The produced module file *parts* name when it is absent on disk."""
    base = "/".join(parts)
    candidates = (base + ".py", base + "/__init__.py")
    if not parts or any((root / c).exists() for c in candidates):
        return None
    for cand in candidates:
        if any(_produces(u, cand) for u in units):
            return cand
    return None


def _parse(root: Path, rel: str):
    try:
        return ast.parse((root / rel).read_text(encoding="utf-8"), filename=rel)
    except Exception:  # noqa: BLE001 - unreadable or unparsable: skip the file (decision 17)
        return None


def _source_scan_findings(root, label, first, units, order, oracle, tokens, configs):
    """Findings from what an existing Python oracle file needs: module-level
    imports and dotted targets (definite), string-literal paths (probable)."""
    files, targets = _oracle_python_files(root, oracle, tokens, configs, units)
    absent: set[str] = set()
    for u in units:
        for entry in u["produces"]:
            if not any(c in entry for c in _GLOB_CHARS) and not (root / entry).exists():
                absent.add(entry)
    found: list[Finding] = []

    def emit(path, reached, definite, red, producers):
        found.append(Finding(
            gate=label, path=path, reached_by=reached, producers=tuple(producers),
            red_after=tuple(red), first_unit=first, definite=definite))

    trees = {rel: _parse(root, rel) for rel in files}
    for rel in files:
        tree = trees[rel]
        if tree is None:
            continue
        for line, rendered, parts in _imports(rel, tree):
            path = _absent_produced(root, units, parts)
            if path is None:
                continue
            red = _red_after(units, order, path)
            if red:
                emit(path, f"{rel}:{line} imports {rendered}", True, red,
                     [p["id"] for p in units if _produces(p, path)])
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                value = node.value[2:] if node.value.startswith("./") else node.value
                if value in absent:
                    red = _red_after(units, order, value)
                    if red:
                        emit(value, f'{rel}:{node.lineno} names "{value}"', False, red,
                             [p["id"] for p in units if _produces(p, value)])
    for rel, names, token in targets:
        tree = trees.get(rel)
        if tree is None or rel.endswith("__init__.py"):
            continue
        if names[0] in _defined_names(tree):
            continue
        red, pending = _red_after_pending(units, order, rel)
        if red:
            emit(rel, token, True, red, pending)
    return found


def _merge_findings(findings: list[Finding], extra: list[Finding]) -> list[Finding]:
    """One finding per path: the first found, a definite one replacing a
    probable one for the same path."""
    out = list(findings)
    index = {f.path: i for i, f in enumerate(out)}
    for f in extra:
        i = index.get(f.path)
        if i is None:
            index[f.path] = len(out)
            out.append(f)
        elif f.definite and not out[i].definite:
            out[i] = f
    return out


def oracle_reach_findings(feature_dir, cfg=None, gates=None) -> list[Finding]:
    """Findings for every open gate of *feature_dir* whose oracle needs a file
    a later unit produces.

    *cfg* is the parsed `verification.yml`, read for each `code` gate's
    `narrow_selection`; *gates* optionally restricts the gate numbers
    examined.
    """
    from . import plan_baseline
    from .lint_plan import read_frontmatter

    feature_dir = Path(feature_dir).resolve()
    if len(feature_dir.parents) < 3:
        return []
    root = feature_dir.parents[2]
    try:
        plan_fm, _ = read_frontmatter(feature_dir / "PLAN.md")
        graph = plan_baseline.load_plan_graph(feature_dir)
    except Exception:  # noqa: BLE001 - another check reports an unreadable plan
        return []
    if plan_fm.get("status") in _FINISHED_FEATURE:
        return []
    feature_id = plan_fm.get("feature_id", feature_dir.name)
    configs = _selection_configs(cfg)

    findings: list[Finding] = []
    for gate_ref in graph.get("gates") or []:
        if not isinstance(gate_ref, dict) or "file" not in gate_ref:
            continue
        if gates is not None and gate_ref.get("gate") not in gates:
            continue
        try:
            gfm, _ = read_frontmatter(feature_dir / gate_ref["file"])
        except Exception:  # noqa: BLE001
            continue
        oracle = gfm.get("feature_oracle")
        if gfm.get("status") == "passed" or not (
                isinstance(oracle, str) and oracle.strip()):
            continue
        units = _load_units(feature_dir, gate_ref)
        order = dispatch_order(units)
        first = next((u["id"] for u in order if _is_substantive(u)), None)
        if first is None:
            continue
        tokens = _command_tokens(oracle)
        label = f"{feature_id}/{Path(gate_ref['file']).stem}"
        candidates: list[str] = []
        for u in units:
            for entry in u["produces"]:
                if any(c in entry for c in _GLOB_CHARS):
                    candidates.extend(sorted(
                        t for t in tokens if fnmatch.fnmatchcase(t, entry)))
                else:
                    candidates.append(entry)
        seen: set[str] = set()
        gate_findings: list[Finding] = []
        for path in candidates:
            if path in seen or (root / path).exists():
                continue
            seen.add(path)
            reached = _reached_by(path, oracle, tokens, configs)
            if reached is None:
                continue
            red = _red_after(units, order, path)
            if not red:
                continue
            producers = tuple(p["id"] for p in units if _produces(p, path))
            gate_findings.append(Finding(
                gate=label, path=path, reached_by=reached,
                producers=producers, red_after=tuple(red),
                first_unit=first))
        gate_findings = _merge_findings(gate_findings, _source_scan_findings(
            root, label, first, units, order, oracle, tokens, configs))
        findings.extend(gate_findings)
    return findings


def format_finding(f: Finding) -> str:
    """One line per needed path (PLAN.md decision 18)."""
    tag = "" if f.definite else " (probable)"
    return (
        f"{f.gate}: oracle-reach{tag}: `feature_oracle` needs `{f.path}` "
        f"(reached as `{f.reached_by}`), which does not exist yet; "
        f"{', '.join(f.producers)} produces it, so the oracle is red after "
        f"{', '.join(f.red_after)}. Fix: have {f.first_unit}, the first unit "
        f"the driver runs, create it as a skipped skeleton (each case "
        f"`unittest.skip`-ped naming the unit that fills it) and list it in "
        f"its `produces:`; see FEAT-LOOP-2026-0262."
    )
