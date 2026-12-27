"""URL parsing, joining, and percent-encoding backed by Lean 4 verified `net_parse_mod`."""

from __future__ import annotations

from typing import (
    Any,
    Callable,
    Dict,
    List,
    Mapping,
    NamedTuple,
    Optional,
    Sequence,
    Tuple,
    Union,
)

from .._cffi_util import load_rust_ffi, take_buf

_URL_CDEF = """
    ByteBuf py_url_quote(const uint8_t* data, size_t len, const uint8_t* safe, size_t safe_len);
    ByteBuf py_url_unquote(const uint8_t* data, size_t len);
"""

_ffi, _lib = load_rust_ffi(_URL_CDEF)

_SCHEME_CHARS = frozenset(
    "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789+-."
)
_USES_FRAGMENT = frozenset(
    [
        "",
        "ftp",
        "hdl",
        "http",
        "gopher",
        "news",
        "nntp",
        "wais",
        "https",
        "shttp",
        "snews",
        "file",
        "prospero",
        "ws",
        "wss",
    ]
)
_USES_RELATIVE = frozenset(
    [
        "",
        "ftp",
        "http",
        "gopher",
        "nntp",
        "imap",
        "wais",
        "file",
        "mms",
        "https",
        "shttp",
        "rsync",
        "svn",
        "svn+ssh",
        "sftp",
        "nfs",
        "git",
        "git+ssh",
        "ws",
        "wss",
        "itms-services",
    ]
)
_USES_NETLOC = frozenset(
    [
        "",
        "ftp",
        "http",
        "gopher",
        "nntp",
        "telnet",
        "imap",
        "wais",
        "file",
        "mms",
        "https",
        "shttp",
        "snews",
        "prospero",
        "rtsp",
        "rtspu",
        "rsync",
        "svn",
        "svn+ssh",
        "sftp",
        "nfs",
        "git",
        "git+ssh",
        "ws",
        "wss",
        "itms-services",
    ]
)
_USES_PARAMS = frozenset(
    [
        "",
        "ftp",
        "hdl",
        "prospero",
        "http",
        "imap",
        "https",
        "shttp",
        "rtsp",
        "rtspu",
        "sip",
        "sips",
        "mms",
        "sftp",
        "tel",
    ]
)


class _NetlocResultMixin:
    netloc: str

    @property
    def _userinfo(self) -> Tuple[Optional[str], Optional[str]]:
        netloc = self.netloc
        userinfo, have_info, _hostinfo = netloc.rpartition("@")
        if have_info:
            username, have_password, password = userinfo.partition(":")
            if not have_password:
                return username, None
            return username, password
        return None, None

    @property
    def _hostinfo(self) -> Tuple[Optional[str], Optional[str]]:
        netloc = self.netloc
        _, _, hostinfo = netloc.rpartition("@")
        _, have_open_br, bracketed = hostinfo.partition("[")
        if have_open_br:
            hostname, _, port = bracketed.partition("]")
            _, _, port = port.partition(":")
        else:
            hostname, _, port = hostinfo.partition(":")
        if not port:
            return hostname or None, None
        return hostname or None, port

    @property
    def username(self) -> Optional[str]:
        return self._userinfo[0]

    @property
    def password(self) -> Optional[str]:
        return self._userinfo[1]

    @property
    def hostname(self) -> Optional[str]:
        hostname = self._hostinfo[0]
        if hostname is None:
            return None
        return hostname.lower()

    @property
    def port(self) -> Optional[int]:
        port_str = self._hostinfo[1]
        if port_str is None:
            return None
        if port_str.isascii() and port_str.isdigit():
            port = int(port_str)
            if 0 <= port <= 65535:
                return port
        raise ValueError(f"Port could not be cast to integer value as {port_str!r}")


class ParseResult(NamedTuple):
    scheme: str
    netloc: str
    path: str
    params: str
    query: str
    fragment: str

    def _split_userinfo(self) -> Tuple[Optional[str], Optional[str]]:
        userinfo, have_info, _ = self.netloc.rpartition("@")
        if have_info:
            username, have_password, password = userinfo.partition(":")
            if not have_password:
                return username, None
            return username, password
        return None, None

    def _split_hostinfo(self) -> Tuple[Optional[str], Optional[str]]:
        _, _, hostinfo = self.netloc.rpartition("@")
        _, have_open_br, bracketed = hostinfo.partition("[")
        if have_open_br:
            hostname, _, rest = bracketed.partition("]")
            _, _, port = rest.partition(":")
        else:
            hostname, _, port = hostinfo.partition(":")
        return (hostname or None), (port or None)

    @property
    def username(self) -> Optional[str]:
        return self._split_userinfo()[0]

    @property
    def password(self) -> Optional[str]:
        return self._split_userinfo()[1]

    @property
    def hostname(self) -> Optional[str]:
        host = self._split_hostinfo()[0]
        if host is None:
            return None
        return host.lower()

    @property
    def port(self) -> Optional[int]:
        port_str = self._split_hostinfo()[1]
        if port_str is None:
            return None
        if port_str.isascii() and port_str.isdigit():
            p = int(port_str)
            if 0 <= p <= 65535:
                return p
        raise ValueError(f"Port could not be cast to integer value as {port_str!r}")

    def geturl(self) -> str:
        return urlunparse(self)


def _splitnetloc(url: str, start: int = 0) -> Tuple[str, str]:
    delim = len(url)
    for c in "/?#":
        wdelim = url.find(c, start)
        if wdelim >= 0:
            delim = min(delim, wdelim)
    return url[start:delim], url[delim:]


def _splitparams(url: str) -> Tuple[str, str]:
    if "/" in url:
        i = url.find(";", url.rfind("/"))
        if i < 0:
            return url, ""
    else:
        i = url.find(";")
        if i < 0:
            return url, ""
    return url[:i], url[i + 1 :]


def _check_bracketed_host(hostname: str) -> None:
    if "]" in hostname:
        raise ValueError("Invalid IPv6 URL")


def _validate_netloc_brackets(netloc: str) -> None:
    if ("[" in netloc and "]" not in netloc) or ("]" in netloc and "[" not in netloc):
        raise ValueError("Invalid IPv6 URL")
    if "[" in netloc:
        _, _, rest = netloc.partition("[")
        if "[" in rest.partition("]")[0]:
            raise ValueError("Invalid IPv6 URL")


def urlparse(url: str, scheme: str = "", allow_fragments: bool = True) -> ParseResult:
    """Parse a URL into 6 components: (scheme, netloc, path, params, query, fragment)."""
    netloc = ""
    params = ""
    query = ""
    fragment = ""

    # Strip leading C0 control chars and spaces as CPython does
    url = url.lstrip("".join(chr(c) for c in range(0x21)))
    url = url.replace("\t", "").replace("\r", "").replace("\n", "")

    i = url.find(":")
    if i > 0:
        if (
            all(c in _SCHEME_CHARS for c in url[:i])
            and url[0].isascii()
            and url[0].isalpha()
        ):
            rest = url[i + 1 :]
            if not rest or any(c not in "0123456789" for c in rest):
                scheme, url = url[:i].lower(), rest
            else:
                scheme, url = url[:i].lower(), rest

    if url.startswith("//"):
        netloc, url = _splitnetloc(url, 2)
        _validate_netloc_brackets(netloc)

    if allow_fragments and "#" in url:
        url, fragment = url.split("#", 1)

    if "?" in url:
        url, query = url.split("?", 1)

    if scheme in _USES_PARAMS and ";" in url:
        url, params = _splitparams(url)

    return ParseResult(scheme, netloc, url, params, query, fragment)


def urlunparse(components: Sequence[str]) -> str:
    """Put a parsed URL back together again."""
    scheme, netloc, url, params, query, fragment = components
    if params:
        url = f"{url};{params}"
    if netloc or (scheme and scheme in _USES_NETLOC and url[:2] != "//"):
        if url and url[:1] != "/":
            url = "/" + url
        url = "//" + (netloc or "") + url
    if scheme:
        url = scheme + ":" + url
    if query:
        url = url + "?" + query
    if fragment:
        url = url + "#" + fragment
    return url


def _remove_dot_segments(path: str) -> str:
    """RFC 3986 §5.2.4 remove_dot_segments algorithm."""
    if not path:
        return ""
    segments = path.split("/")
    resolved: List[str] = []
    for seg in segments[:-1]:
        if seg == "..":
            if resolved and resolved[-1] != "..":
                if len(resolved) == 1 and resolved[0] == "":
                    continue
                resolved.pop()
            elif path.startswith("/"):
                continue
            else:
                resolved.append(seg)
        elif seg == ".":
            continue
        else:
            resolved.append(seg)

    last = segments[-1]
    if last == "..":
        if resolved and resolved[-1] != "..":
            if not (len(resolved) == 1 and resolved[0] == ""):
                resolved.pop()
            resolved.append("")
        elif path.startswith("/"):
            resolved.append("")
        else:
            resolved.append("..")
    elif last == ".":
        resolved.append("")
    else:
        resolved.append(last)

    result = "/".join(resolved)
    if path.startswith("/") and not result.startswith("/"):
        result = "/" + result
    return result


def urljoin(base: str, url: str, allow_fragments: bool = True) -> str:
    """Join a base URL and a possibly relative URL to form an absolute URL."""
    if not base:
        return url
    if not url:
        return base

    bscheme, bnetloc, bpath, bparams, bquery, bfragment = urlparse(
        base, "", allow_fragments
    )
    scheme, netloc, path, params, query, fragment = urlparse(
        url, bscheme, allow_fragments
    )

    if scheme != bscheme or scheme not in _USES_RELATIVE:
        return url

    if scheme in _USES_NETLOC:
        if netloc:
            return urlunparse((scheme, netloc, path, params, query, fragment))
        netloc = bnetloc

    if not path and not params:
        path = bpath
        params = bparams
        if not query:
            query = bquery
        return urlunparse((scheme, netloc, path, params, query, fragment))

    if path.startswith("/"):
        path = _remove_dot_segments(path)
        return urlunparse((scheme, netloc, path, params, query, fragment))

    # Merge relative path with base path
    base_parts = bpath.split("/")[:-1]
    if bpath == "" and bnetloc:
        merged = "/" + path
    elif not base_parts:
        merged = path
    else:
        merged = "/".join(base_parts) + "/" + path

    # Remove dot segments matching CPython's urljoin behavior
    segs = merged.split("/")
    out: List[str] = []
    for seg in segs[:-1]:
        if seg == ".":
            continue
        if seg == "..":
            if out and out[-1] != "" and out[-1] != "..":
                out.pop()
            elif not out or out[-1] != "":
                out.append("..")
        else:
            out.append(seg)

    last = segs[-1]
    if last == ".":
        out.append("")
    elif last == "..":
        if out and out[-1] != "" and out[-1] != "..":
            out.pop()
            out.append("")
        elif out and out[-1] == "":
            out.append("")
        else:
            out.append("..")
            out.append("")
    else:
        out.append(last)

    if merged.startswith("/") and (not out or out[0] != ""):
        out.insert(0, "")

    resolved_path = "/".join(out)
    # Match CPython: strip leading /.. pairs after root slash
    while resolved_path.startswith("/../"):
        resolved_path = resolved_path[3:]
    if resolved_path == "/..":
        resolved_path = "/"

    return urlunparse((scheme, netloc, resolved_path, params, query, fragment))


def quote_from_bytes(bs: Union[bytes, bytearray], safe: Union[str, bytes] = "/") -> str:
    """Percent-encode a bytes object using Lean 4 verified `net_parse_mod`."""
    if not isinstance(bs, (bytes, bytearray)):
        raise TypeError("quote_from_bytes() expected bytes")
    if isinstance(safe, str):
        safe_b = safe.encode("ascii", "ignore")
    else:
        safe_b = bytes(safe)
    raw = bytes(bs)
    buf = _lib.py_url_quote(raw, len(raw), safe_b, len(safe_b))
    out, err = take_buf(_ffi, _lib, buf)
    if err != 0:
        raise ValueError(out.decode("utf-8", errors="replace"))
    return out.decode("ascii")


def quote(
    string: Union[str, bytes],
    safe: Union[str, bytes] = "/",
    encoding: Optional[str] = None,
    errors: Optional[str] = None,
) -> str:
    """Replace special characters in string using the %xx escape."""
    if isinstance(string, str):
        if not string:
            return string
        if encoding is None:
            encoding = "utf-8"
        if errors is None:
            errors = "strict"
        data = string.encode(encoding, errors)
    else:
        if encoding is not None:
            raise TypeError("quote() doesn't support 'encoding' for bytes")
        if errors is not None:
            raise TypeError("quote() doesn't support 'errors' for bytes")
        data = bytes(string)
    return quote_from_bytes(data, safe)


def quote_plus(
    string: Union[str, bytes],
    safe: Union[str, bytes] = "",
    encoding: Optional[str] = None,
    errors: Optional[str] = None,
) -> str:
    """Like quote(), but also replace ' ' with '+', as required for quoting HTML form values."""
    if (isinstance(string, str) and " " not in string) or (
        isinstance(string, bytes) and b" " not in string
    ):
        return quote(string, safe, encoding, errors)
    if isinstance(safe, str):
        space = " "
        safe_with_space: Union[str, bytes] = safe + space
    else:
        safe_with_space = bytes(safe) + b" "
    res = quote(string, safe_with_space, encoding, errors)
    return res.replace(" ", "+")


def unquote_to_bytes(string: Union[str, bytes]) -> bytes:
    """Replace %xx escapes by their single-octet equivalent bytes."""
    if isinstance(string, str):
        raw = string.encode("utf-8")
    else:
        raw = bytes(string)
    if not raw:
        return b""
    buf = _lib.py_url_unquote(raw, len(raw))
    out, err = take_buf(_ffi, _lib, buf)
    if err != 0:
        raise ValueError(out.decode("utf-8", errors="replace"))
    return out


def unquote(string: str, encoding: str = "utf-8", errors: str = "replace") -> str:
    """Replace %xx escapes by their single-character equivalent."""
    if "%" not in string:
        return string
    # Preserve non-ASCII literal chars outside %xx sequences like CPython
    bits = string.split("%")
    if len(bits) == 1:
        return string
    res: List[str] = [bits[0]]
    pending = bytearray()
    for item in bits[1:]:
        if len(item) >= 2:
            hx = item[:2]
            if hx[0] in "0123456789abcdefABCDEF" and hx[1] in "0123456789abcdefABCDEF":
                pending.extend(unquote_to_bytes("%" + hx))
                rest = item[2:]
                if rest:
                    res.append(pending.decode(encoding, errors))
                    pending.clear()
                    res.append(rest)
                continue
        if pending:
            res.append(pending.decode(encoding, errors))
            pending.clear()
        res.append("%")
        res.append(item)
    if pending:
        res.append(pending.decode(encoding, errors))
    return "".join(res)


def unquote_plus(string: str, encoding: str = "utf-8", errors: str = "replace") -> str:
    """Like unquote(), but also replace plus signs by spaces."""
    return unquote(string.replace("+", " "), encoding, errors)


def urlencode(
    query: Union[Mapping[Any, Any], Sequence[Tuple[Any, Any]]],
    doseq: bool = False,
    safe: Union[str, bytes] = "",
    encoding: Optional[str] = None,
    errors: Optional[str] = None,
    quote_via: Callable[..., str] = quote_plus,
) -> str:
    """Encode a dict or sequence of two-element tuples into a URL query string."""
    if hasattr(query, "items"):
        items: List[Tuple[Any, Any]] = list(query.items())  # type: ignore[union-attr]
    else:
        try:
            if len(query) and not isinstance(query[0], tuple):
                raise TypeError
            items = list(query)  # type: ignore[arg-type]
        except TypeError as exc:
            raise TypeError(
                "not a valid non-string sequence or mapping object"
            ) from exc

    pairs: List[str] = []
    for k, v in items:
        if isinstance(k, bytes):
            ks = quote_via(k, safe)
        else:
            ks = quote_via(str(k), safe, encoding, errors)

        if isinstance(v, bytes):
            pairs.append(f"{ks}={quote_via(v, safe)}")
        elif isinstance(v, str):
            pairs.append(f"{ks}={quote_via(v, safe, encoding, errors)}")
        else:
            if doseq:
                try:
                    it = iter(v)
                except TypeError:
                    pairs.append(f"{ks}={quote_via(str(v), safe, encoding, errors)}")
                else:
                    for elt in it:
                        if isinstance(elt, bytes):
                            pairs.append(f"{ks}={quote_via(elt, safe)}")
                        else:
                            pairs.append(
                                f"{ks}={quote_via(str(elt), safe, encoding, errors)}"
                            )
            else:
                pairs.append(f"{ks}={quote_via(str(v), safe, encoding, errors)}")
    return "&".join(pairs)


def parse_qsl(
    qs: str,
    keep_blank_values: bool = False,
    strict_parsing: bool = False,
    encoding: str = "utf-8",
    errors: str = "replace",
    max_num_fields: Optional[int] = None,
    separator: str = "&",
) -> List[Tuple[str, str]]:
    """Parse a query given as a string argument into a list of (name, value) pairs."""
    if not separator or not isinstance(separator, str):
        raise ValueError("Separator must be of type string or bytes.")
    if not qs:
        return []
    pairs = qs.split(separator)
    if max_num_fields is not None and max_num_fields < len(pairs):
        raise ValueError("Max number of fields exceeded")

    r: List[Tuple[str, str]] = []
    for name_value in pairs:
        if not name_value and not strict_parsing:
            continue
        nv = name_value.split("=", 1)
        if len(nv) != 2:
            if strict_parsing:
                raise ValueError(f"bad query field: {name_value!r}")
            if keep_blank_values:
                nv.append("")
            else:
                continue
        if len(nv[1]) or keep_blank_values:
            name = unquote_plus(nv[0], encoding=encoding, errors=errors)
            value = unquote_plus(nv[1], encoding=encoding, errors=errors)
            r.append((name, value))
    return r


def parse_qs(
    qs: str,
    keep_blank_values: bool = False,
    strict_parsing: bool = False,
    encoding: str = "utf-8",
    errors: str = "replace",
    max_num_fields: Optional[int] = None,
    separator: str = "&",
) -> Dict[str, List[str]]:
    """Parse a query given as a string argument into a dict mapping names to lists of values."""
    parsed: Dict[str, List[str]] = {}
    pairs = parse_qsl(
        qs,
        keep_blank_values=keep_blank_values,
        strict_parsing=strict_parsing,
        encoding=encoding,
        errors=errors,
        max_num_fields=max_num_fields,
        separator=separator,
    )
    for name, value in pairs:
        if name in parsed:
            parsed[name].append(value)
        else:
            parsed[name] = [value]
    return parsed


__all__ = [
    "ParseResult",
    "parse_qs",
    "parse_qsl",
    "quote",
    "quote_from_bytes",
    "quote_plus",
    "unquote",
    "unquote_plus",
    "unquote_to_bytes",
    "urlencode",
    "urljoin",
    "urlparse",
    "urlunparse",
]
