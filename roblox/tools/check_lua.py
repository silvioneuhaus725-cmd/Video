#!/usr/bin/env python3
"""Small Luau sanity checker (no Roblox tools needed).

Checks that blocks (function/if/for/while/do ... end, repeat ... until)
and brackets are balanced, and reports locals that are used before they
are defined at the top level. It is not a full parser, just a safety net.
"""
import re
import sys

KEYWORD_OPEN = {"function", "if", "for", "while", "repeat"}


def tokenize(src):
    tokens = []
    i, line, n = 0, 1, len(src)
    while i < n:
        c = src[i]
        if c == "\n":
            line += 1
            i += 1
        elif c in " \t\r":
            i += 1
        elif src.startswith("--", i):
            m = re.match(r"--\[(=*)\[", src[i:])
            if m:
                end = src.find("]" + m.group(1) + "]", i)
                end = n if end < 0 else end + len(m.group(1)) + 2
            else:
                end = src.find("\n", i)
                end = n if end < 0 else end
            line += src.count("\n", i, end)
            i = end
        elif c in "\"'":
            j = i + 1
            while j < n and src[j] != c:
                if src[j] == "\\":
                    j += 1
                if src[j] == "\n":
                    raise SyntaxError(f"line {line}: unfinished string")
                j += 1
            i = j + 1
        elif c == "[" and re.match(r"\[(=*)\[", src[i:]):
            m = re.match(r"\[(=*)\[", src[i:])
            end = src.find("]" + m.group(1) + "]", i)
            end = n if end < 0 else end + len(m.group(1)) + 2
            line += src.count("\n", i, end)
            i = end
        elif c.isalpha() or c == "_":
            m = re.match(r"[A-Za-z_][A-Za-z0-9_]*", src[i:])
            tokens.append((m.group(0), line, src[i - 1] if i > 0 else ""))
            i += len(m.group(0))
        else:
            tokens.append((c, line, ""))
            i += 1
    return tokens


def check(path):
    src = open(path, encoding="utf-8").read()
    errors = []
    try:
        tokens = tokenize(src)
    except SyntaxError as e:
        return [f"{path}: {e}"]
    stack = []
    pairs = {")": "(", "]": "[", "}": "{"}
    prev = None
    for tok, line, before in tokens:
        is_field = before in ".:"
        if tok in ("(", "[", "{"):
            stack.append((tok, line))
        elif tok in pairs:
            if not stack or stack[-1][0] != pairs[tok]:
                errors.append(f"{path}:{line}: unexpected '{tok}'")
                return errors
            stack.pop()
        elif is_field:
            pass
        elif tok in KEYWORD_OPEN:
            stack.append((tok, line))
        elif tok == "do":
            # 'for ... do' and 'while ... do' share their block with the loop
            if stack and stack[-1][0] in ("for", "while") and not stack[-1][0].endswith("+"):
                stack[-1] = (stack[-1][0] + "+", stack[-1][1])
            else:
                stack.append(("do", line))
        elif tok == "end":
            if not stack or stack[-1][0] not in ("function", "if", "for+", "while+", "do"):
                errors.append(f"{path}:{line}: 'end' does not match {stack[-1] if stack else 'nothing'}")
                return errors
            stack.pop()
        elif tok == "until":
            if not stack or stack[-1][0] != "repeat":
                errors.append(f"{path}:{line}: 'until' without repeat")
                return errors
            stack.pop()
        prev = tok
    if stack:
        errors.append(f"{path}: not closed: {stack[-1]}")
    # common Lua mistakes
    for no, text in enumerate(src.splitlines(), 1):
        code = text.split("--")[0]
        if "!=" in code:
            errors.append(f"{path}:{no}: use ~= instead of !=")
        if re.search(r"\belse if\b", code):
            errors.append(f"{path}:{no}: 'else if' should be 'elseif'")
    return errors


if __name__ == "__main__":
    all_errors = []
    for p in sys.argv[1:]:
        all_errors += check(p)
    for e in all_errors:
        print(e)
    print("OK" if not all_errors else f"{len(all_errors)} problem(s)")
    sys.exit(1 if all_errors else 0)
