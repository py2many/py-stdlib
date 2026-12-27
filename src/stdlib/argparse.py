"""Command-line argument parsing backed by verified Static Python token classification."""

from __future__ import annotations

import os as _os
import re
import sys
from typing import (
    TYPE_CHECKING,
    Any,
    Callable,
    Dict,
    Iterable,
    List,
    Optional,
    Sequence,
    Tuple,
)

from ._cffi_util import load_rust_ffi

_CDEF = """
    int64_t py_cli_classify_token(const uint8_t* ptr, size_t len);
"""

_ffi, _lib = load_rust_ffi(_CDEF)

_NEG_NUM_RE = re.compile(r"^-\d+$|^-\d*\.\d+$")


def _classify_token(tok: str) -> int:
    """0=positional, 1=short opt, 2=long opt, 3='--' terminator."""
    tb = tok.encode("utf-8")
    return int(_lib.py_cli_classify_token(tb, len(tb)))


class ArgumentError(Exception):
    """An error from creating or using an argument."""

    def __init__(self, argument: Any, message: str) -> None:
        self.argument_name: Optional[str] = (
            argument.dest
            if hasattr(argument, "dest")
            else (str(argument) if argument else None)
        )
        self.message = message
        super().__init__(self._format_msg())

    def _format_msg(self) -> str:
        if self.argument_name:
            return f"argument {self.argument_name}: {self.message}"
        return self.message


class Namespace:
    """Simple attribute holder for parsed CLI arguments."""

    def __init__(self, **kwargs: Any) -> None:
        for name, value in kwargs.items():
            setattr(self, name, value)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Namespace):
            return NotImplemented
        return vars(self) == vars(other)

    def __contains__(self, key: str) -> bool:
        return key in self.__dict__

    def __repr__(self) -> str:
        items = ", ".join(f"{k}={v!r}" for k, v in sorted(vars(self).items()))
        return f"Namespace({items})"

    if TYPE_CHECKING:

        def __getattr__(self, name: str) -> Any: ...


class _Action:
    def __init__(
        self,
        option_strings: List[str],
        dest: str,
        action: str = "store",
        nargs: Any = None,
        const: Any = None,
        default: Any = None,
        type: Optional[Callable[[str], Any]] = None,
        choices: Optional[Iterable[Any]] = None,
        required: bool = False,
        help: Optional[str] = None,
        metavar: Optional[str] = None,
    ) -> None:
        self.option_strings = option_strings
        self.dest = dest
        self.action = action
        self.nargs = nargs
        self.const = const
        self.default = default
        self.type = type
        self.choices = list(choices) if choices is not None else None
        self.required = required
        self.help = help
        self.metavar = metavar

    def format_invocation(self) -> str:
        if self.option_strings:
            opts = ", ".join(self.option_strings)
            if self.action in (
                "store_true",
                "store_false",
                "store_const",
                "append_const",
                "count",
                "help",
            ):
                return opts
            mv = self.metavar if self.metavar else self.dest.upper()
            return f"{opts} {mv}"
        return self.metavar if self.metavar else self.dest


class _SubParsersAction:
    def __init__(
        self,
        parent: "ArgumentParser",
        title: str = "subcommands",
        description: Optional[str] = None,
        dest: Optional[str] = None,
        required: bool = False,
        help: Optional[str] = None,
        metavar: Optional[str] = None,
    ) -> None:
        self._parent = parent
        self.title = title
        self.description = description
        self.dest = dest
        self.required = required
        self.help = help
        self.metavar = metavar
        self.choices: Dict[str, ArgumentParser] = {}
        self._parsers_help: Dict[str, Optional[str]] = {}

    def add_parser(
        self,
        name: str,
        help: Optional[str] = None,
        description: Optional[str] = None,
        **kwargs: Any,
    ) -> "ArgumentParser":
        prog = kwargs.pop("prog", f"{self._parent.prog} {name}")
        parser = ArgumentParser(prog=prog, description=description or help, **kwargs)
        self.choices[name] = parser
        self._parsers_help[name] = help
        return parser


class ArgumentParser:
    """Object for parsing command-line strings into Python objects."""

    def __init__(
        self,
        prog: Optional[str] = None,
        usage: Optional[str] = None,
        description: Optional[str] = None,
        epilog: Optional[str] = None,
        add_help: bool = True,
        exit_on_error: bool = True,
    ) -> None:
        self.prog = (
            prog
            if prog is not None
            else _os.path.basename(sys.argv[0] if sys.argv else "")
        )
        self.usage = usage
        self.description = description
        self.epilog = epilog
        self.add_help = add_help
        self.exit_on_error = exit_on_error
        self._actions: List[_Action] = []
        self._option_map: Dict[str, _Action] = {}
        self._positionals: List[_Action] = []
        self._optionals: List[_Action] = []
        self._subparsers: Optional[_SubParsersAction] = None

        if add_help:
            self.add_argument(
                "-h",
                "--help",
                action="help",
                help="show this help message and exit",
            )

    def add_argument(
        self,
        *name_or_flags: str,
        action: str = "store",
        nargs: Any = None,
        const: Any = None,
        default: Any = None,
        type: Optional[Callable[[str], Any]] = None,
        choices: Optional[Iterable[Any]] = None,
        required: bool = False,
        help: Optional[str] = None,
        metavar: Optional[str] = None,
        dest: Optional[str] = None,
    ) -> _Action:
        if not name_or_flags:
            raise TypeError("add_argument() requires at least one name or flag")

        option_strings: List[str] = []
        is_optional = False
        for nf in name_or_flags:
            cls = _classify_token(nf)
            if cls in (1, 2):
                is_optional = True
                option_strings.append(nf)
            elif len(name_or_flags) == 1 and cls == 0:
                is_optional = False
            else:
                raise ValueError(f"invalid option string {nf!r}")

        if dest is None:
            if is_optional:
                longs = [s for s in option_strings if s.startswith("--")]
                chosen = longs[0] if longs else option_strings[0]
                dest = chosen.lstrip("-").replace("-", "_")
            else:
                dest = name_or_flags[0]

        if action == "store_true" and default is None:
            default = False
        elif action == "store_false" and default is None:
            default = True
        elif action == "count" and default is None:
            default = 0
        elif action == "help" and default is None:
            default = None

        act = _Action(
            option_strings=option_strings,
            dest=dest,
            action=action,
            nargs=nargs,
            const=const,
            default=default,
            type=type,
            choices=choices,
            required=required,
            help=help,
            metavar=metavar,
        )
        self._actions.append(act)
        if is_optional:
            self._optionals.append(act)
            for opt in option_strings:
                self._option_map[opt] = act
        else:
            if required:
                raise TypeError("'required' is an invalid argument for positionals")
            self._positionals.append(act)
        return act

    def add_subparsers(
        self,
        title: str = "subcommands",
        description: Optional[str] = None,
        dest: Optional[str] = None,
        required: bool = False,
        help: Optional[str] = None,
        metavar: Optional[str] = None,
    ) -> _SubParsersAction:
        if self._subparsers is not None:
            raise ArgumentError(None, "cannot have multiple subparser arguments")
        sp = _SubParsersAction(
            self,
            title=title,
            description=description,
            dest=dest,
            required=required,
            help=help,
            metavar=metavar,
        )
        self._subparsers = sp
        return sp

    def format_usage(self) -> str:
        if self.usage:
            return f"usage: {self.usage}\n"
        parts = [f"usage: {self.prog}"]
        for act in self._optionals:
            if act.action == "help":
                parts.append("[-h]")
            else:
                flag = act.option_strings[0]
                if act.action in (
                    "store_true",
                    "store_false",
                    "store_const",
                    "append_const",
                    "count",
                ):
                    token = flag
                else:
                    mv = act.metavar or act.dest.upper()
                    token = f"{flag} {mv}"
                parts.append(token if act.required else f"[{token}]")
        for act in self._positionals:
            mv = act.metavar or act.dest
            if act.nargs == "?":
                parts.append(f"[{mv}]")
            elif act.nargs == "*":
                parts.append(f"[{mv} ...]")
            elif act.nargs == "+":
                parts.append(f"{mv} [{mv} ...]")
            else:
                parts.append(mv)
        if self._subparsers is not None:
            names = ",".join(self._subparsers.choices.keys())
            parts.append(f"{{{names}}}")
        return " ".join(parts) + "\n"

    def format_help(self) -> str:
        lines: List[str] = [self.format_usage().rstrip("\n")]
        if self.description:
            lines.append("")
            lines.append(self.description)
        if self._positionals:
            lines.append("")
            lines.append("positional arguments:")
            for act in self._positionals:
                inv = act.format_invocation()
                hp = act.help or ""
                lines.append(f"  {inv:<22} {hp}".rstrip())
        if self._optionals:
            lines.append("")
            lines.append("options:")
            for act in self._optionals:
                inv = act.format_invocation()
                hp = act.help or ""
                lines.append(f"  {inv:<22} {hp}".rstrip())
        if self._subparsers is not None:
            lines.append("")
            lines.append(f"{self._subparsers.title}:")
            if self._subparsers.description:
                lines.append(f"  {self._subparsers.description}")
            for name, _p in self._subparsers.choices.items():
                hp = self._subparsers._parsers_help.get(name) or ""
                lines.append(f"  {name:<22} {hp}".rstrip())
        if self.epilog:
            lines.append("")
            lines.append(self.epilog)
        return "\n".join(lines) + "\n"

    def print_help(self, file: Any = None) -> None:
        if file is None:
            file = sys.stdout
        file.write(self.format_help())

    def error(self, message: str) -> None:
        if not self.exit_on_error:
            raise ArgumentError(None, message)
        sys.stderr.write(self.format_usage())
        sys.stderr.write(f"{self.prog}: error: {message}\n")
        raise SystemExit(2)

    def _convert(self, act: _Action, raw: str) -> Any:
        val: Any = raw
        if act.type is not None:
            try:
                val = act.type(raw)
            except (TypeError, ValueError) as exc:
                self.error(
                    f"argument {act.dest}: invalid {getattr(act.type, '__name__', 'value')} value: {raw!r} ({exc})"
                )
        if act.choices is not None and val not in act.choices:
            choices_str = ", ".join(repr(c) for c in act.choices)
            self.error(
                f"argument {act.dest}: invalid choice: {val!r} (choose from {choices_str})"
            )
        return val

    def _apply_value(self, ns: Namespace, act: _Action, value: Any, seen: set) -> None:
        if act.action == "append":
            cur = getattr(ns, act.dest, None)
            if cur is None or act.dest not in seen:
                lst: List[Any] = (
                    list(cur) if isinstance(cur, list) and act.dest in seen else []
                )
            else:
                lst = cur
            if act.dest not in seen and isinstance(act.default, list):
                lst = list(act.default)
            lst.append(value)
            setattr(ns, act.dest, lst)
        elif act.action == "append_const":
            cur = getattr(ns, act.dest, None)
            lst = list(cur) if isinstance(cur, list) else []
            lst.append(act.const)
            setattr(ns, act.dest, lst)
        else:
            setattr(ns, act.dest, value)
        seen.add(act.dest)

    def _is_option_like(self, tok: str, has_negative_number_option: bool) -> bool:
        cls = _classify_token(tok)
        if cls == 0:
            return False
        if cls == 3:
            return True
        if not has_negative_number_option and _NEG_NUM_RE.match(tok):
            return False
        return True

    def _consume_option_values(
        self,
        act: _Action,
        tokens: List[str],
        i: int,
        explicit_val: Optional[str],
        has_neg_opt: bool,
    ) -> Tuple[Any, int]:
        nargs = act.nargs
        if act.action == "help":
            self.print_help()
            raise SystemExit(0)
        if act.action == "store_true":
            if explicit_val is not None:
                self.error(
                    f"argument {'/'.join(act.option_strings)}: ignored explicit argument {explicit_val!r}"
                )
            return True, i
        if act.action == "store_false":
            if explicit_val is not None:
                self.error(
                    f"argument {'/'.join(act.option_strings)}: ignored explicit argument {explicit_val!r}"
                )
            return False, i
        if act.action == "store_const":
            if explicit_val is not None:
                self.error(
                    f"argument {'/'.join(act.option_strings)}: ignored explicit argument {explicit_val!r}"
                )
            return act.const, i
        if act.action == "append_const":
            if explicit_val is not None:
                self.error(
                    f"argument {'/'.join(act.option_strings)}: ignored explicit argument {explicit_val!r}"
                )
            return act.const, i
        if act.action == "count":
            return 1, i

        if nargs is None:
            if explicit_val is not None:
                return self._convert(act, explicit_val), i
            if i >= len(tokens):
                self.error(
                    f"argument {'/'.join(act.option_strings)}: expected one argument"
                )
            return self._convert(act, tokens[i]), i + 1

        if nargs == "?":
            if explicit_val is not None:
                return self._convert(act, explicit_val), i
            if i < len(tokens) and not self._is_option_like(tokens[i], has_neg_opt):
                return self._convert(act, tokens[i]), i + 1
            return act.const, i

        if nargs in ("*", "+"):
            collected: List[Any] = []
            if explicit_val is not None:
                collected.append(self._convert(act, explicit_val))
            else:
                while i < len(tokens) and not self._is_option_like(
                    tokens[i], has_neg_opt
                ):
                    collected.append(self._convert(act, tokens[i]))
                    i += 1
            if nargs == "+" and not collected:
                self.error(
                    f"argument {'/'.join(act.option_strings)}: expected at least one argument"
                )
            return collected, i

        if isinstance(nargs, int):
            collected = []
            if explicit_val is not None:
                if nargs == 1:
                    return [self._convert(act, explicit_val)], i
                self.error(
                    f"argument {'/'.join(act.option_strings)}: expected {nargs} arguments"
                )
            for _ in range(nargs):
                if i >= len(tokens):
                    self.error(
                        f"argument {'/'.join(act.option_strings)}: expected {nargs} arguments"
                    )
                collected.append(self._convert(act, tokens[i]))
                i += 1
            return collected, i

        self.error(f"unsupported nargs: {nargs!r}")
        return None, i

    def parse_known_args(
        self,
        args: Optional[Sequence[str]] = None,
        namespace: Optional[Namespace] = None,
    ) -> Tuple[Namespace, List[str]]:
        if args is None:
            tokens = list(sys.argv[1:])
        else:
            tokens = list(args)
        ns = namespace if namespace is not None else Namespace()

        # Populate defaults
        for act in self._actions:
            if act.action == "help":
                continue
            if not hasattr(ns, act.dest):
                setattr(ns, act.dest, act.default)
        if self._subparsers is not None and self._subparsers.dest is not None:
            if not hasattr(ns, self._subparsers.dest):
                setattr(ns, self._subparsers.dest, None)

        has_neg_opt = any(_NEG_NUM_RE.match(k) for k in self._option_map)
        seen_dests: set = set()
        seen_opts: set = set()
        positionals: List[str] = []
        unknown: List[str] = []
        end_of_opts = False

        i = 0
        while i < len(tokens):
            tok = tokens[i]
            if not end_of_opts:
                cls = _classify_token(tok)
                if cls == 3:
                    end_of_opts = True
                    i += 1
                    continue

                # Subparser dispatch
                if (
                    self._subparsers is not None
                    and len(positionals) == len(self._positionals)
                    and tok in self._subparsers.choices
                ):
                    sub_name = tok
                    if self._subparsers.dest is not None:
                        setattr(ns, self._subparsers.dest, sub_name)
                    sub_parser = self._subparsers.choices[sub_name]
                    ns, sub_unknown = sub_parser.parse_known_args(
                        tokens[i + 1 :], namespace=ns
                    )
                    unknown.extend(sub_unknown)
                    break

                if cls == 2:
                    # Long option: --opt or --opt=val
                    if "=" in tok:
                        opt_name, explicit_val = tok.split("=", 1)
                    else:
                        opt_name, explicit_val = tok, None
                    act = self._option_map.get(opt_name)
                    if act is None:
                        unknown.append(tok)
                        i += 1
                        continue
                    seen_opts.add(act)
                    if act.action == "count":
                        cur = getattr(ns, act.dest, 0) or 0
                        setattr(ns, act.dest, cur + 1)
                        seen_dests.add(act.dest)
                        i += 1
                    else:
                        val, i = self._consume_option_values(
                            act, tokens, i + 1, explicit_val, has_neg_opt
                        )
                        self._apply_value(ns, act, val, seen_dests)
                    continue

                if cls == 1 and (has_neg_opt or not _NEG_NUM_RE.match(tok)):
                    # Short option(s): -v, -abc, -n5, -n 5
                    body = tok[1:]
                    j = 0
                    matched_any = False
                    while j < len(body):
                        opt = "-" + body[j]
                        act = self._option_map.get(opt)
                        if act is None:
                            if not matched_any:
                                unknown.append(tok)
                            else:
                                unknown.append("-" + body[j:])
                            i += 1
                            break
                        matched_any = True
                        seen_opts.add(act)
                        rest = body[j + 1 :]
                        if act.action == "count":
                            cur = getattr(ns, act.dest, 0) or 0
                            setattr(ns, act.dest, cur + 1)
                            seen_dests.add(act.dest)
                            j += 1
                            if j == len(body):
                                i += 1
                            continue
                        if act.action in (
                            "store_true",
                            "store_false",
                            "store_const",
                            "append_const",
                            "help",
                        ):
                            val, _ = self._consume_option_values(
                                act, tokens, i + 1, None, has_neg_opt
                            )
                            self._apply_value(ns, act, val, seen_dests)
                            j += 1
                            if j == len(body):
                                i += 1
                            continue
                        # Value-taking short option
                        if rest:
                            val, i = self._consume_option_values(
                                act, tokens, i + 1, rest, has_neg_opt
                            )
                        else:
                            val, i = self._consume_option_values(
                                act, tokens, i + 1, None, has_neg_opt
                            )
                        self._apply_value(ns, act, val, seen_dests)
                        break
                    continue

            positionals.append(tok)
            i += 1

        # Bind positional arguments
        pi = 0
        for idx, act in enumerate(self._positionals):
            remaining_pos = len(positionals) - pi
            # Reserve minimum required for later positionals
            reserve = 0
            for later in self._positionals[idx + 1 :]:
                if later.nargs is None:
                    reserve += 1
                elif later.nargs == "+":
                    reserve += 1
                elif isinstance(later.nargs, int):
                    reserve += later.nargs
            avail = max(0, remaining_pos - reserve)

            if act.nargs is None:
                if avail < 1:
                    self.error(f"the following arguments are required: {act.dest}")
                val = self._convert(act, positionals[pi])
                pi += 1
                self._apply_value(ns, act, val, seen_dests)
            elif act.nargs == "?":
                if avail >= 1:
                    val = self._convert(act, positionals[pi])
                    pi += 1
                else:
                    val = act.default
                setattr(ns, act.dest, val)
                seen_dests.add(act.dest)
            elif act.nargs == "*":
                chunk = positionals[pi : pi + avail]
                pi += avail
                vals = [self._convert(act, x) for x in chunk]
                setattr(ns, act.dest, vals)
                seen_dests.add(act.dest)
            elif act.nargs == "+":
                if avail < 1:
                    self.error(f"the following arguments are required: {act.dest}")
                chunk = positionals[pi : pi + avail]
                pi += avail
                vals = [self._convert(act, x) for x in chunk]
                setattr(ns, act.dest, vals)
                seen_dests.add(act.dest)
            elif isinstance(act.nargs, int):
                if avail < act.nargs:
                    self.error(f"argument {act.dest}: expected {act.nargs} arguments")
                chunk = positionals[pi : pi + act.nargs]
                pi += act.nargs
                vals = [self._convert(act, x) for x in chunk]
                setattr(ns, act.dest, vals)
                seen_dests.add(act.dest)

        # Extra positionals become unknown
        if pi < len(positionals):
            unknown.extend(positionals[pi:])

        # Check required optionals
        missing: List[str] = []
        for act in self._optionals:
            if act.required and act not in seen_opts:
                missing.append("/".join(act.option_strings))
        if missing:
            self.error(f"the following arguments are required: {', '.join(missing)}")

        # Check required subparsers
        if (
            self._subparsers is not None
            and self._subparsers.required
            and (
                self._subparsers.dest is None
                or getattr(ns, self._subparsers.dest, None) is None
            )
        ):
            self.error(
                f"the following arguments are required: {self._subparsers.dest or 'command'}"
            )

        return ns, unknown

    def parse_args(
        self,
        args: Optional[Sequence[str]] = None,
        namespace: Optional[Namespace] = None,
    ) -> Namespace:
        ns, unknown = self.parse_known_args(args, namespace)
        if unknown:
            self.error(f"unrecognized arguments: {' '.join(unknown)}")
        return ns


__all__ = [
    "ArgumentParser",
    "Namespace",
    "ArgumentError",
]
