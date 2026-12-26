#!/usr/bin/env python3
"""Lower spy-ast `match` expressions into `if`/`elif`/`else` for `py2many --lean`.

`py2many --rust` compiles `spy` match expressions directly to native Rust `match`,
while `pylean` does not yet implement `visit_Match`. This script preserves all
dependent types (`Annotated`), `CHECKER` contracts, and `@lemma` decorators while
desugaring `ast.Match` expression nodes into equivalent `if`/`else` blocks so Lean 4
verifies the exact same semantics.
"""

from __future__ import annotations

import ast
import copy
import sys
from pathlib import Path
from typing import Callable, List

import spy_ast  # type: ignore[import-not-found]


class _MatchExprLowerer(ast.NodeTransformer):
    def __init__(self) -> None:
        self._counter = 0

    def _fresh(self, prefix: str = "__m") -> str:
        self._counter += 1
        return f"{prefix}_{self._counter}"

    @staticmethod
    def _is_simple(expr: ast.expr) -> bool:
        return isinstance(expr, (ast.Name, ast.Constant))

    def _lower_match_to_stmts(
        self,
        match_node: ast.Match,
        wrap_leaf: Callable[[ast.expr], List[ast.stmt]],
    ) -> List[ast.stmt]:
        preamble: List[ast.stmt] = []
        subj = self.visit(match_node.subject)
        if not self._is_simple(subj):
            tmp = self._fresh("__match_subj")
            preamble.append(
                ast.Assign(
                    targets=[ast.Name(id=tmp, ctx=ast.Store())],
                    value=subj,
                )
            )
            subj_ref: ast.expr = ast.Name(id=tmp, ctx=ast.Load())
        else:
            subj_ref = subj

        def arm_stmts(case: ast.match_case) -> List[ast.stmt]:
            if len(case.body) == 1 and isinstance(case.body[0], ast.Expr):
                val = case.body[0].value
                if isinstance(val, ast.Match):
                    return self._lower_match_to_stmts(val, wrap_leaf)
                return wrap_leaf(self.visit(val))
            # Multi-statement arm fallback
            out: List[ast.stmt] = []
            for st in case.body:
                res = self.visit(st)
                if isinstance(res, list):
                    out.extend(res)
                elif res is not None:
                    out.append(res)
            return out

        # Build nested if/else from last case backwards
        cases = match_node.cases
        cur_else: List[ast.stmt] = []
        idx = len(cases) - 1
        if idx >= 0 and isinstance(cases[idx].pattern, ast.MatchAs):
            pat = cases[idx].pattern
            assert isinstance(pat, ast.MatchAs)
            body = arm_stmts(cases[idx])
            if pat.name is not None:
                body = [
                    ast.Assign(
                        targets=[ast.Name(id=pat.name, ctx=ast.Store())],
                        value=copy.deepcopy(subj_ref),
                    )
                ] + body
            cur_else = body
            idx -= 1

        while idx >= 0:
            case = cases[idx]
            pat = case.pattern
            if isinstance(pat, ast.MatchValue):
                test = ast.Compare(
                    left=copy.deepcopy(subj_ref),
                    ops=[ast.Eq()],
                    comparators=[self.visit(pat.value)],
                )
            elif isinstance(pat, ast.MatchSingleton):
                test = ast.Compare(
                    left=copy.deepcopy(subj_ref),
                    ops=[ast.Eq()],
                    comparators=[ast.Constant(value=pat.value)],
                )
            elif isinstance(pat, ast.MatchAs):
                # Wildcard / capture earlier than end
                body = arm_stmts(case)
                if pat.name is not None:
                    body = [
                        ast.Assign(
                            targets=[ast.Name(id=pat.name, ctx=ast.Store())],
                            value=copy.deepcopy(subj_ref),
                        )
                    ] + body
                cur_else = body
                idx -= 1
                continue
            else:
                raise NotImplementedError(
                    f"Unsupported pattern for Lean lowering: {ast.dump(pat)}"
                )

            cur_else = [ast.If(test=test, body=arm_stmts(case), orelse=cur_else)]
            idx -= 1

        return preamble + cur_else

    def _lower_match_to_ifexp(self, match_node: ast.Match) -> ast.expr:
        subj = self.visit(match_node.subject)
        cases = match_node.cases
        if not cases:
            raise ValueError("Empty match expression")

        def arm_expr(case: ast.match_case) -> ast.expr:
            assert len(case.body) == 1 and isinstance(case.body[0], ast.Expr)
            val = case.body[0].value
            if isinstance(val, ast.Match):
                return self._lower_match_to_ifexp(val)
            return self.visit(val)

        cur: ast.expr = arm_expr(cases[-1])
        for case in reversed(cases[:-1]):
            pat = case.pattern
            if isinstance(pat, ast.MatchValue):
                test = ast.Compare(
                    left=copy.deepcopy(subj),
                    ops=[ast.Eq()],
                    comparators=[self.visit(pat.value)],
                )
            elif isinstance(pat, ast.MatchSingleton):
                test = ast.Compare(
                    left=copy.deepcopy(subj),
                    ops=[ast.Eq()],
                    comparators=[ast.Constant(value=pat.value)],
                )
            else:
                raise NotImplementedError(
                    f"Unsupported pattern in expr position: {ast.dump(pat)}"
                )
            cur = ast.IfExp(test=test, body=arm_expr(case), orelse=cur)
        return cur

    def visit_Return(self, node: ast.Return):
        if isinstance(node.value, ast.Match):
            return self._lower_match_to_stmts(
                node.value,
                lambda expr: [ast.Return(value=expr)],
            )
        return self.generic_visit(node)

    def visit_Assign(self, node: ast.Assign):
        if isinstance(node.value, ast.Match):
            targets = node.targets
            return self._lower_match_to_stmts(
                node.value,
                lambda expr: [ast.Assign(targets=copy.deepcopy(targets), value=expr)],
            )
        return self.generic_visit(node)

    def visit_AnnAssign(self, node: ast.AnnAssign):
        if isinstance(node.value, ast.Match):
            # Declare with default or assign inside branches?
            # In Lean (`pylean`), an annotated local `x: T = match ...` lowers cleanly
            # by lowering the match into a nested `IfExp` when simple, or binding via if-chain.
            # If the annotation is a plain base type (int/c_int64/bool/etc.), using
            # AnnAssign(value=IfExp) preserves exact type inference in pylean!
            target = node.target
            ann = node.annotation
            if self._is_simple(node.value.subject):
                return ast.AnnAssign(
                    target=target,
                    annotation=ann,
                    value=self._lower_match_to_ifexp(node.value),
                    simple=node.simple,
                )
            tmp = self._fresh("__match_subj")
            subj_expr = self.visit(node.value.subject)
            cloned = copy.deepcopy(node.value)
            cloned.subject = ast.Name(id=tmp, ctx=ast.Load())
            return [
                ast.Assign(
                    targets=[ast.Name(id=tmp, ctx=ast.Store())],
                    value=subj_expr,
                ),
                ast.AnnAssign(
                    target=target,
                    annotation=ann,
                    value=self._lower_match_to_ifexp(cloned),
                    simple=node.simple,
                ),
            ]
        return self.generic_visit(node)

    def visit_Match(self, node: ast.Match):
        return self._lower_match_to_ifexp(node)


def has_match(tree: ast.AST) -> bool:
    return any(isinstance(n, ast.Match) for n in ast.walk(tree))


def main() -> int:
    if len(sys.argv) != 3:
        print("Usage: _lower_match_lean.py <in.py> <out.py>", file=sys.stderr)
        return 2
    src_path = Path(sys.argv[1])
    out_path = Path(sys.argv[2])
    source = src_path.read_text(encoding="utf-8")
    tree = spy_ast.parse(source)
    if has_match(tree):
        tree = _MatchExprLowerer().visit(tree)
        ast.fix_missing_locations(tree)
        out_path.write_text(ast.unparse(tree) + "\n", encoding="utf-8")
    else:
        out_path.write_text(source, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
