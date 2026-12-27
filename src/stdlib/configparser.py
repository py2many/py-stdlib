"""Configuration file parser (INI) backed by Lean 4 verified `config_mod`."""

from __future__ import annotations

import re
from collections.abc import MutableMapping
from typing import (
    Any,
    Dict,
    Iterable,
    Iterator,
    List,
    Mapping,
    Optional,
    Sequence,
    TextIO,
    Tuple,
    Union,
)

from ._cffi_util import load_rust_ffi

_INI_CDEF = """
    uint32_t py_ini_classify_line(const uint8_t* data, size_t len);
    uint32_t py_ini_split_kv_pos(const uint8_t* data, size_t len);
"""

_ffi, _lib = load_rust_ffi(_INI_CDEF)

DEFAULTSECT = "DEFAULT"
MAX_INTERPOLATION_DEPTH = 10

_UNSET = object()

_INTERP_RE = re.compile(r"%\(([^)]+)\)s")


class Error(Exception):
    """Base class for ConfigParser exceptions."""

    def __init__(self, msg: str = "") -> None:
        self.message = msg
        super().__init__(msg)


class NoSectionError(Error):
    """Raised when no section matches a requested option."""

    def __init__(self, section: str) -> None:
        super().__init__(f"No section: {section!r}")
        self.section = section


class DuplicateSectionError(Error):
    """Raised when a section is repeated in an input source."""

    def __init__(
        self, section: str, source: Optional[str] = None, lineno: Optional[int] = None
    ) -> None:
        msg = f"Section {section!r} already exists"
        if source is not None:
            msg = f"While reading from {source!r} [line {lineno}]: section {section!r} already exists"
        super().__init__(msg)
        self.section = section
        self.source = source
        self.lineno = lineno


class DuplicateOptionError(Error):
    """Raised when an option is repeated in the same section."""

    def __init__(
        self,
        section: str,
        option: str,
        source: Optional[str] = None,
        lineno: Optional[int] = None,
    ) -> None:
        msg = f"Option {option!r} in section {section!r} already exists"
        super().__init__(msg)
        self.section = section
        self.option = option
        self.source = source
        self.lineno = lineno


class NoOptionError(Error):
    """A requested option was not found."""

    def __init__(self, option: str, section: str) -> None:
        super().__init__(f"No option {option!r} in section: {section!r}")
        self.option = option
        self.section = section


class InterpolationError(Error):
    """Base class for interpolation-related exceptions."""

    def __init__(self, option: str, section: str, msg: str) -> None:
        super().__init__(msg)
        self.option = option
        self.section = section


class InterpolationMissingOptionError(InterpolationError):
    """A string substitution required a setting which was not available."""

    def __init__(self, option: str, section: str, rawval: str, reference: str) -> None:
        msg = (
            f"Bad value substitution: option {option!r} in section {section!r} "
            f"contains an interpolation key {reference!r} which is not a valid option name."
        )
        super().__init__(option, section, msg)
        self.reference = reference


class InterpolationSyntaxError(InterpolationError):
    """Raised when the source text contains invalid syntax."""


class InterpolationDepthError(InterpolationError):
    """Raised when substitutions are nested too deeply."""

    def __init__(self, option: str, section: str, rawval: str) -> None:
        msg = (
            f"Recursion limit exceeded in value substitution: option {option!r} "
            f"in section {section!r} contains an interpolation key which cannot be substituted "
            f"in {MAX_INTERPOLATION_DEPTH} steps."
        )
        super().__init__(option, section, msg)


class ParsingError(Error):
    """Raised when a configuration file does not follow legal syntax."""

    def __init__(self, source: Optional[str] = None) -> None:
        super().__init__(f"Source contains parsing errors: {source!r}")
        self.source = source
        self.errors: List[Tuple[int, str]] = []

    def append(self, lineno: int, line: str) -> None:
        self.errors.append((lineno, line))


class MissingSectionHeaderError(ParsingError):
    """Raised when a key-value pair is found before any section header."""

    def __init__(self, filename: str, lineno: int, line: str) -> None:
        super().__init__(filename)
        self.message = f"File contains no section headers.\nfile: {filename!r}, line: {lineno}\n{line!r}"
        self.args = (self.message,)
        self.filename = filename
        self.lineno = lineno
        self.line = line


class BasicInterpolation:
    """Interpolation as implemented in the classic ConfigParser."""

    def before_get(
        self,
        parser: "ConfigParser",
        section: str,
        option: str,
        value: str,
        defaults: Mapping[str, str],
    ) -> str:
        return self._interpolate_some(parser, option, value, section, defaults, 1)

    def before_set(
        self, parser: "ConfigParser", section: str, option: str, value: str
    ) -> str:
        tmp = value.replace("%%", "")
        tmp = _INTERP_RE.sub("", tmp)
        if "%" in tmp:
            raise ValueError(
                f"invalid interpolation syntax in {value!r} at position {tmp.find('%')}"
            )
        return value

    def _interpolate_some(
        self,
        parser: "ConfigParser",
        option: str,
        rest: str,
        section: str,
        mapping: Mapping[str, str],
        depth: int,
    ) -> str:
        if depth > MAX_INTERPOLATION_DEPTH:
            raise InterpolationDepthError(option, section, rest)
        accum: List[str] = []
        rawval = rest
        while rest:
            p = rest.find("%")
            if p < 0:
                accum.append(rest)
                return "".join(accum)
            if p > 0:
                accum.append(rest[:p])
                rest = rest[p:]
            c = rest[1:2]
            if c == "%":
                accum.append("%")
                rest = rest[2:]
            elif c == "(":
                m = _INTERP_RE.match(rest)
                if m is None:
                    raise InterpolationSyntaxError(
                        option,
                        section,
                        f"bad interpolation variable reference {rest!r}",
                    )
                var = parser.optionxform(m.group(1))
                rest = rest[m.end() :]
                try:
                    v = mapping[var]
                except KeyError as exc:
                    raise InterpolationMissingOptionError(
                        option, section, rawval, var
                    ) from exc
                if "%" in v:
                    accum.append(
                        self._interpolate_some(
                            parser, option, v, section, mapping, depth + 1
                        )
                    )
                else:
                    accum.append(v)
            else:
                raise InterpolationSyntaxError(
                    option,
                    section,
                    f"'%' must be followed by '%' or '(', found: {rest!r}",
                )
        return "".join(accum)


class SectionProxy(MutableMapping):
    """A proxy for a single section from a parser."""

    def __init__(self, parser: "ConfigParser", name: str) -> None:
        self._parser = parser
        self._name = name

    @property
    def name(self) -> str:
        return self._name

    @property
    def parser(self) -> "ConfigParser":
        return self._parser

    def __repr__(self) -> str:
        return f"<Section: {self._name}>"

    def __getitem__(self, key: str) -> str:
        if not self._parser.has_option(self._name, key):
            raise KeyError(key)
        return self._parser.get(self._name, key)

    def __setitem__(self, key: str, value: str) -> None:
        self._parser.set(self._name, key, value)

    def __delitem__(self, key: str) -> None:
        if not (
            self._parser.has_option(self._name, key)
            and self._parser.remove_option(self._name, key)
        ):
            raise KeyError(key)

    def __contains__(self, key: object) -> bool:
        if not isinstance(key, str):
            return False
        return self._parser.has_option(self._name, key)

    def __len__(self) -> int:
        return len(self._options())

    def __iter__(self) -> Iterator[str]:
        return iter(self._options())

    def _options(self) -> List[str]:
        if self._name != self._parser.default_section:
            return self._parser.options(self._name)
        return list(self._parser.defaults().keys())

    def get(
        self, option: str, fallback: Any = None, *, raw: bool = False, vars: Any = None
    ) -> Any:
        return self._parser.get(
            self._name, option, raw=raw, vars=vars, fallback=fallback
        )

    def getint(
        self,
        option: str,
        fallback: Any = _UNSET,
        *,
        raw: bool = False,
        vars: Any = None,
    ) -> Any:
        return self._parser.getint(
            self._name, option, raw=raw, vars=vars, fallback=fallback
        )

    def getfloat(
        self,
        option: str,
        fallback: Any = _UNSET,
        *,
        raw: bool = False,
        vars: Any = None,
    ) -> Any:
        return self._parser.getfloat(
            self._name, option, raw=raw, vars=vars, fallback=fallback
        )

    def getboolean(
        self,
        option: str,
        fallback: Any = _UNSET,
        *,
        raw: bool = False,
        vars: Any = None,
    ) -> Any:
        return self._parser.getboolean(
            self._name, option, raw=raw, vars=vars, fallback=fallback
        )


_BOOLEAN_STATES: Dict[str, bool] = {
    "1": True,
    "yes": True,
    "true": True,
    "on": True,
    "0": False,
    "no": False,
    "false": False,
    "off": False,
}


class ConfigParser(MutableMapping):
    """ConfigParser implementing basic %(key)s interpolation."""

    _SECT_TMPL = re.compile(r"\[(?P<header>[^]]+)\]")

    def __init__(
        self,
        defaults: Optional[Mapping[str, Any]] = None,
        dict_type: Any = dict,
        allow_no_value: bool = False,
        *,
        delimiters: Tuple[str, ...] = ("=", ":"),
        comment_prefixes: Tuple[str, ...] = ("#", ";"),
        inline_comment_prefixes: Optional[Tuple[str, ...]] = None,
        strict: bool = True,
        empty_lines_in_values: bool = True,
        default_section: str = DEFAULTSECT,
        interpolation: Any = _UNSET,
    ) -> None:
        self._dict = dict_type
        self._sections: Dict[str, Dict[str, Any]] = dict_type()
        self._defaults: Dict[str, Any] = dict_type()
        self._proxies: Dict[str, SectionProxy] = dict_type()
        self._delimiters = tuple(delimiters)
        self._comment_prefixes = tuple(comment_prefixes or ())
        self._inline_comment_prefixes = tuple(inline_comment_prefixes or ())
        self._strict = strict
        self._allow_no_value = allow_no_value
        self._empty_lines_in_values = empty_lines_in_values
        self.default_section = default_section
        self._interpolation = (
            BasicInterpolation() if interpolation is _UNSET else interpolation
        )
        self._proxies[default_section] = SectionProxy(self, default_section)
        if defaults:
            for key, value in defaults.items():
                self._defaults[self.optionxform(key)] = str(value)

    def optionxform(self, optionstr: str) -> str:
        return optionstr.lower()

    def defaults(self) -> Dict[str, Any]:
        return self._defaults

    def sections(self) -> List[str]:
        return list(self._sections.keys())

    def add_section(self, section: str) -> None:
        if section == self.default_section:
            raise ValueError(f"Invalid section name: {section!r}")
        if section in self._sections:
            raise DuplicateSectionError(section)
        self._sections[section] = self._dict()
        self._proxies[section] = SectionProxy(self, section)

    def has_section(self, section: str) -> bool:
        return section in self._sections

    def options(self, section: str) -> List[str]:
        try:
            opts = self._sections[section].copy()
        except KeyError as exc:
            raise NoSectionError(section) from exc
        opts.update(self._defaults)
        return list(opts.keys())

    def has_option(self, section: str, option: str) -> bool:
        if not section or section == self.default_section:
            sect = self._defaults
        elif section not in self._sections:
            return False
        else:
            sect = self._sections[section]
        option = self.optionxform(option)
        return option in sect or option in self._defaults

    def _get_conv_map(
        self, section: str, vars: Optional[Mapping[str, Any]]
    ) -> Dict[str, str]:
        d: Dict[str, str] = {}
        for k, v in self._defaults.items():
            if v is not None:
                d[k] = v
        if section in self._sections:
            for k, v in self._sections[section].items():
                if v is not None:
                    d[k] = v
        if vars:
            for k, v in vars.items():
                if v is not None:
                    d[self.optionxform(k)] = v
        return d

    def get(  # type: ignore[override]
        self,
        section: str,
        option: str,
        *,
        raw: bool = False,
        vars: Optional[Mapping[str, Any]] = None,
        fallback: Any = _UNSET,
    ) -> Any:
        try:
            d = self._unify_values(section, vars)
        except NoSectionError:
            if fallback is _UNSET:
                raise
            return fallback
        option = self.optionxform(option)
        try:
            value = d[option]
        except KeyError:
            if fallback is _UNSET:
                raise NoOptionError(option, section)
            return fallback

        if raw or value is None or self._interpolation is None:
            return value
        return self._interpolation.before_get(self, section, option, value, d)

    def _unify_values(
        self, section: str, vars: Optional[Mapping[str, Any]]
    ) -> Dict[str, Any]:
        sectiondict: Dict[str, Any] = {}
        if section != self.default_section:
            if section not in self._sections:
                raise NoSectionError(section)
            sectiondict = self._sections[section]
        d: Dict[str, Any] = dict(self._defaults)
        d.update(sectiondict)
        if vars:
            for k, v in vars.items():
                d[self.optionxform(k)] = v
        return d

    def _get_typed(
        self,
        section: str,
        option: str,
        conv: Any,
        *,
        raw: bool = False,
        vars: Optional[Mapping[str, Any]] = None,
        fallback: Any = _UNSET,
    ) -> Any:
        val = (
            self.get(
                section,
                option,
                raw=raw,
                vars=vars,
                fallback=_UNSET if fallback is _UNSET else _UNSET,
            )
            if fallback is _UNSET
            else self.get(section, option, raw=raw, vars=vars, fallback=fallback)
        )
        if val is fallback and fallback is not _UNSET:
            return fallback
        return conv(val)

    def getint(
        self,
        section: str,
        option: str,
        *,
        raw: bool = False,
        vars: Optional[Mapping[str, Any]] = None,
        fallback: Any = _UNSET,
    ) -> Any:
        return self._get_typed(
            section, option, int, raw=raw, vars=vars, fallback=fallback
        )

    def getfloat(
        self,
        section: str,
        option: str,
        *,
        raw: bool = False,
        vars: Optional[Mapping[str, Any]] = None,
        fallback: Any = _UNSET,
    ) -> Any:
        return self._get_typed(
            section, option, float, raw=raw, vars=vars, fallback=fallback
        )

    def _convert_to_boolean(self, value: str) -> bool:
        key = value.lower()
        if key not in _BOOLEAN_STATES:
            raise ValueError(f"Not a boolean: {value}")
        return _BOOLEAN_STATES[key]

    def getboolean(
        self,
        section: str,
        option: str,
        *,
        raw: bool = False,
        vars: Optional[Mapping[str, Any]] = None,
        fallback: Any = _UNSET,
    ) -> Any:
        return self._get_typed(
            section,
            option,
            self._convert_to_boolean,
            raw=raw,
            vars=vars,
            fallback=fallback,
        )

    def items(
        self,
        section: Any = _UNSET,
        raw: bool = False,
        vars: Optional[Mapping[str, Any]] = None,
    ) -> Any:
        if section is _UNSET:
            return super().items()
        d = self._unify_values(section, vars)
        if self._interpolation is None or raw:
            return [(k, v) for k, v in d.items()]
        return [
            (
                k,
                (
                    None
                    if v is None
                    else self._interpolation.before_get(self, section, k, v, d)
                ),
            )
            for k, v in d.items()
        ]

    def set(
        self, section: Optional[str], option: str, value: Optional[str] = None
    ) -> None:
        if value is not None:
            if not isinstance(value, str):
                raise TypeError("option values must be strings")
            if self._interpolation is not None:
                value = self._interpolation.before_set(
                    self, section or self.default_section, option, value
                )
        opt = self.optionxform(option)
        if not section or section == self.default_section:
            self._defaults[opt] = value
            return
        if section not in self._sections:
            raise NoSectionError(section)
        self._sections[section][opt] = value

    def remove_option(self, section: str, option: str) -> bool:
        if not section or section == self.default_section:
            sect = self._defaults
        elif section not in self._sections:
            raise NoSectionError(section)
        else:
            sect = self._sections[section]
        option = self.optionxform(option)
        existed = option in sect
        if existed:
            del sect[option]
        return existed

    def remove_section(self, section: str) -> bool:
        existed = section in self._sections
        if existed:
            del self._sections[section]
            self._proxies.pop(section, None)
        return existed

    def read_dict(
        self, dictionary: Mapping[str, Mapping[str, Any]], source: str = "<dict>"
    ) -> None:
        elements_added: set[Any] = set()
        for section, keys in dictionary.items():
            section = str(section)
            try:
                self.add_section(section)
            except (DuplicateSectionError, ValueError):
                if self._strict and section in elements_added:
                    raise
            elements_added.add(section)
            for key, value in keys.items():
                key = self.optionxform(str(key))
                if value is not None:
                    value = str(value)
                if self._strict and (section, key) in elements_added:
                    raise DuplicateOptionError(section, key, source)
                elements_added.add((section, key))
                self.set(section, key, value)

    def read_string(self, string: str, source: str = "<string>") -> None:
        self._read(string.splitlines(keepends=True), source)

    def read_file(self, f: Iterable[str], source: Optional[str] = None) -> None:
        src = str(getattr(f, "name", "<???>")) if source is None else source
        self._read(f, src)

    def read(
        self,
        filenames: Union[str, bytes, Any, Sequence[Any]],
        encoding: Optional[str] = None,
    ) -> List[str]:
        if isinstance(filenames, (str, bytes)) or hasattr(filenames, "__fspath__"):
            filenames = [filenames]
        read_ok: List[str] = []
        for filename in filenames:
            try:
                with open(filename, encoding=encoding) as fp:
                    self._read(fp, str(filename))
            except OSError:
                continue
            read_ok.append(str(filename))
        return read_ok

    def write(self, fp: TextIO, space_around_delimiters: bool = True) -> None:
        d = (
            f" {self._delimiters[0]} "
            if space_around_delimiters
            else self._delimiters[0]
        )
        if self._defaults:
            self._write_section(fp, self.default_section, self._defaults.items(), d)
        for section in self._sections:
            self._write_section(fp, section, self._sections[section].items(), d)

    def _write_section(
        self,
        fp: TextIO,
        section_name: str,
        section_items: Iterable[Tuple[str, Any]],
        delimiter: str,
    ) -> None:
        fp.write(f"[{section_name}]\n")
        for key, value in section_items:
            if value is not None or not self._allow_no_value:
                val_str = str(value).replace("\n", "\n\t")
                fp.write(f"{key}{delimiter}{val_str}\n")
            else:
                fp.write(f"{key}\n")
        fp.write("\n")

    def _strip_inline_comment(self, line: str) -> str:
        if not self._inline_comment_prefixes:
            return line
        cur_min = len(line)
        for prefix in self._inline_comment_prefixes:
            idx = line.find(prefix)
            if idx == 0:
                return ""
            if idx > 0 and line[idx - 1].isspace():
                cur_min = min(cur_min, idx)
        return line[:cur_min]

    def _find_delimiter(self, line: str) -> Tuple[int, str]:
        if self._delimiters == ("=", ":"):
            raw_b = line.encode("utf-8")
            pos = int(_lib.py_ini_split_kv_pos(raw_b, len(raw_b)))
            if pos < len(raw_b):
                # Convert byte offset to str index for UTF-8 safety
                ch_pos = len(raw_b[:pos].decode("utf-8", errors="ignore"))
                return ch_pos, line[ch_pos]
            return -1, ""
        best = -1
        best_d = ""
        for delim in self._delimiters:
            idx = line.find(delim)
            if idx != -1 and (best == -1 or idx < best):
                best = idx
                best_d = delim
        return best, best_d

    def _read(self, fp: Iterable[str], fpname: str) -> None:
        elements_added: set[Any] = set()
        cursect: Optional[Dict[str, Any]] = None
        sectname: Optional[str] = None
        optname: Optional[str] = None
        indent_level = 0
        e: Optional[ParsingError] = None
        use_default_comments = self._comment_prefixes == ("#", ";")

        for lineno, line in enumerate(fp, start=1):
            raw_b = line.encode("utf-8")
            cls = int(_lib.py_ini_classify_line(raw_b, len(raw_b)))

            # Comment check (use Rust-verified classifier for default #/;)
            if use_default_comments and cls == 1:
                continue
            stripped = line.strip()
            if not use_default_comments and stripped.startswith(self._comment_prefixes):
                continue

            # Blank line
            if cls == 0 or not stripped:
                if self._empty_lines_in_values:
                    if cursect is not None and optname is not None:
                        if cursect[optname] is not None:
                            cursect[optname].append("")
                else:
                    indent_level = 0
                continue

            value = self._strip_inline_comment(line)
            value = value.strip()
            if not value:
                continue

            first_non_ws = len(line) - len(line.lstrip())
            # Continuation line
            if (
                cursect is not None
                and optname is not None
                and first_non_ws > indent_level
            ):
                if cursect[optname] is None:
                    cursect[optname] = [value]
                else:
                    cursect[optname].append(value)
                continue

            # Section header
            indent_level = first_non_ws
            mo = self._SECT_TMPL.match(value)
            if mo:
                sectname = str(mo.group("header"))
                if sectname in self._sections:
                    if self._strict and sectname in elements_added:
                        raise DuplicateSectionError(sectname, fpname, lineno)
                    cursect = self._sections[sectname]
                    elements_added.add(sectname)
                elif sectname == self.default_section:
                    cursect = self._defaults
                else:
                    new_sect: Dict[str, Any] = self._dict()
                    cursect = new_sect
                    self._sections[sectname] = new_sect
                    self._proxies[sectname] = SectionProxy(self, sectname)
                    elements_added.add(sectname)
                optname = None
                continue

            if cursect is None or sectname is None:
                raise MissingSectionHeaderError(fpname, lineno, line)

            # Key-value option line
            delim_pos, delim = self._find_delimiter(value)
            if delim_pos != -1:
                optname_raw = value[:delim_pos].rstrip()
                optval = value[delim_pos + len(delim) :].strip()
                if not optname_raw:
                    e = e or ParsingError(fpname)
                    e.append(lineno, line)
                    continue
                optname = self.optionxform(optname_raw)
                if self._strict and (sectname, optname) in elements_added:
                    raise DuplicateOptionError(sectname, optname, fpname, lineno)
                elements_added.add((sectname, optname))
                cursect[optname] = [optval]
            elif self._allow_no_value:
                optname = self.optionxform(value)
                if self._strict and (sectname, optname) in elements_added:
                    raise DuplicateOptionError(sectname, optname, fpname, lineno)
                elements_added.add((sectname, optname))
                cursect[optname] = None
            else:
                e = e or ParsingError(fpname)
                e.append(lineno, line)

        # Join multiline option lists into strings
        all_sections: List[Dict[str, Any]] = [self._defaults] + list(
            self._sections.values()
        )
        for sect in all_sections:
            for name, val in list(sect.items()):
                if isinstance(val, list):
                    # Strip trailing empty lines added in continuation mode
                    while val and val[-1] == "":
                        val.pop()
                    sect[name] = "\n".join(val).strip("\n")

        if e is not None:
            raise e

    # Mapping protocol
    def __getitem__(self, key: str) -> SectionProxy:
        if key != self.default_section and not self.has_section(key):
            raise KeyError(key)
        return self._proxies[key]

    def __setitem__(self, key: str, value: Mapping[str, Any]) -> None:
        if key == self.default_section:
            self._defaults.clear()
        elif key in self._sections:
            self._sections[key].clear()
        else:
            self.add_section(key)
        for opt, val in value.items():
            self.set(key, opt, None if val is None else str(val))

    def __delitem__(self, key: str) -> None:
        if key == self.default_section:
            raise ValueError("Cannot remove the default section.")
        if not self.remove_section(key):
            raise KeyError(key)

    def __contains__(self, key: object) -> bool:
        return key == self.default_section or key in self._sections

    def __len__(self) -> int:
        return len(self._sections) + 1

    def __iter__(self) -> Iterator[str]:
        yield self.default_section
        yield from self._sections


__all__ = [
    "BasicInterpolation",
    "ConfigParser",
    "DEFAULTSECT",
    "DuplicateOptionError",
    "DuplicateSectionError",
    "Error",
    "InterpolationDepthError",
    "InterpolationError",
    "InterpolationMissingOptionError",
    "InterpolationSyntaxError",
    "MAX_INTERPOLATION_DEPTH",
    "MissingSectionHeaderError",
    "NoOptionError",
    "NoSectionError",
    "ParsingError",
    "SectionProxy",
]
