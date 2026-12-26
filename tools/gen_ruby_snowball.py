#!/usr/bin/env python3
"""Translate the Snowball 3.2.0 JS Turkish stemmer into Ruby.

Usage:  python tools/gen_ruby_snowball.py

Snowball has no Ruby backend. The JS output uses labeled blocks and `break label`,
which map one to one onto Ruby's catch/throw, so the translation is mechanical.
Reads packages/js/src/snowball/turkish-stemmer.cjs, writes
packages/ruby/lib/trkit/snowball/turkish_stemmer.rb.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "packages" / "js" / "src" / "snowball" / "turkish-stemmer.cjs"
OUT = ROOT / "packages" / "ruby" / "lib" / "trkit" / "snowball" / "turkish_stemmer.rb"

TYPE = re.compile(r"/\*\*\s*@type\s*\{[^}]*\}\s*\*/\s*")
IVARS = ("limit_backward", "limit", "bra", "ket", "c")


def const_name(name: str) -> str:
    # a_0 -> A_0, as_23 -> AS_23, g_vowel -> G_vowel
    head, _, rest = name.partition("_")
    return head.upper() + "_" + rest


def expr(s: str) -> str:
    s = TYPE.sub("", s)
    s = re.sub(r"this\.#(\w+)\(\)", r"\1", s)
    for name in IVARS:
        s = re.sub(rf"this\.{name}\b(?!\()", f"@{name}", s)
    s = re.sub(r"this\.(\w+)\(", r"\1(", s)
    s = re.sub(r"\b(as?_\d+|g_\w+)\b", lambda m: const_name(m.group(1)), s)
    s = s.replace("===", "==").replace("!==", "!=")
    s = re.sub(r"(@\w+)\+\+", r"\1 += 1", s)
    s = re.sub(r"(@\w+)--", r"\1 -= 1", s)
    return s


def statement(line: str) -> str:
    """One JS statement (no braces) to Ruby."""
    line = line.strip().rstrip(";")
    m = re.fullmatch(r"if \((.*)\) (.+)", line)
    if m:
        cond, body = m.groups()
        return f"{statement(body)} if {expr(cond)}"
    m = re.fullmatch(r"break (\w+)", line)
    if m:
        return f"throw :{m.group(1)}"
    m = re.fullmatch(r"(?:const|let) (?:/\*\*[^*]*\*/\s*)?(\w+)(?: = (.*))?", line)
    if m:
        name, value = m.groups()
        return f"{name} = {expr(value) if value is not None else 'nil'}"
    return expr(line)


def translate(js: str) -> str:
    js = re.sub(r"(?<![A-Za-z0-9_])B_", "b_", js)  # Snowball booleans; Ruby reads B_x as a constant
    lines = js.splitlines()
    out: list[str] = []
    closers: list[str] = []
    in_class = False
    pending: str | None = None  # opener waiting for its "{" line
    i = 0
    while i < len(lines):
        raw = lines[i]
        i += 1
        line = raw.strip()
        if not line or line.startswith("//") or line.startswith("/**") or line.startswith("*"):
            continue
        indent = "  " * (len(closers) + 2)

        if not in_class:
            m = re.match(r"const (?:/\*\*[^*]*\*/\s*)?(as?_\d+|g_\w+) = (.*)", line)
            if m:
                name, rest = m.groups()
                body = [rest]
                while not body[-1].rstrip().endswith(";"):
                    body.append(lines[i].strip())
                    i += 1
                text = " ".join(body).rstrip(";")
                if name.startswith("a_"):
                    out.append(f"    {const_name(name)} = among({text})")
                else:
                    out.append(f"    {const_name(name)} = {text}.freeze")
                continue
            if line.startswith("module.exports"):
                in_class = True
            continue

        m = re.fullmatch(r"#(\w+)\(\) \{", line)
        if m:
            name = "stem_impl" if m.group(1) == "stem" else m.group(1)
            out.append(f"\n    def {name}")
            closers.append("end")
            continue
        if line.startswith("stem(") or line.startswith("stemWord"):
            break  # the public entry point lives in base_stemmer.rb
        if line == "}" or line == "};":
            if closers:
                closer = closers.pop()
                out.append("  " * (len(closers) + 2) + closer)
            continue
        m = re.fullmatch(r"(lab\d+): \{", line)
        if m:
            out.append(f"{indent}catch(:{m.group(1)}) do")
            closers.append("end")
            continue
        m = re.fullmatch(r"(golab\d+): while \(true\)", line)
        if m:
            pending = f"catch(:{m.group(1)}) do loop do"
            continue
        m = re.fullmatch(r"for \(let (?:/\*\*[^*]*\*/\s*)?\w+ = (\d+); \w+ > 0; \w+--\)", line)
        if m:
            pending = f"{m.group(1)}.times do"
            continue
        if line == "{":
            if pending is not None:
                out.append(f"{indent}{pending}")
                closers.append("end end" if pending.endswith("loop do") else "end")
                pending = None
            else:
                out.append(f"{indent}begin")
                closers.append("end")
            continue
        m = re.fullmatch(r"if \((.*)\) \{", line)
        if m:
            out.append(f"{indent}if {expr(m.group(1))}")
            closers.append("end")
            continue
        if line.endswith("{"):
            raise SystemExit(f"unhandled block opener at line {i}: {line}")
        for part in re.split(r";\s+(?=\S)", line):
            out.append(f"{indent}{statement(part)}")

    if closers:
        raise SystemExit(f"unbalanced braces: {closers}")
    return "\n".join(out)


def main() -> int:
    body = translate(SRC.read_text(encoding="utf-8"))
    OUT.write_text(
        "# frozen_string_literal: true\n\n"
        "# Generated by tools/gen_ruby_snowball.py from the Snowball 3.2.0 JS output\n"
        "# of turkish.sbl (https://snowballstem.org/). Do not edit by hand.\n\n"
        "require_relative \"base_stemmer\"\n\n"
        "module TrKit\n"
        "  module Snowball\n"
        "    # Snowball Turkish stemmer.\n"
        "    class TurkishStemmer < BaseStemmer\n"
        + "\n".join("  " + l if l.strip() else l for l in body.splitlines())
        + "\n    end\n  end\nend\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"wrote {OUT.relative_to(ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
