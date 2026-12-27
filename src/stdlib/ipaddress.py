"""IPv4/IPv6 manipulation library backed by Lean 4 verified `net_parse_mod`."""

from __future__ import annotations

from typing import Any, Iterator, Optional, Tuple, Union

from ._cffi_util import load_rust_ffi, take_buf

_IP_CDEF = """
    int64_t py_ipv4_parse(const uint8_t* data, size_t len);
    ByteBuf py_ipv4_format(uint32_t addr);
    uint32_t py_ipv4_prefix_mask(uint32_t plen);
    uint32_t py_ipv4_hostmask(uint32_t plen);
    bool py_ipv4_in_network(uint32_t addr, uint32_t net_addr, uint32_t plen);
    bool py_ipv4_is_private(uint32_t addr);
    bool py_ipv4_is_loopback(uint32_t addr);
    bool py_ipv4_is_global(uint32_t addr);
    bool py_ipv4_is_multicast(uint32_t addr);
"""

_ffi, _lib = load_rust_ffi(_IP_CDEF)

IPV4LENGTH = 32
IPV6LENGTH = 128
_ALL_ONES_V4 = 0xFFFFFFFF
_ALL_ONES_V6 = (1 << 128) - 1

_V4_PRIVATE_RANGES = (
    (0x00000000, 8),
    (0x0A000000, 8),
    (0x7F000000, 8),
    (0xA9FE0000, 16),
    (0xAC100000, 12),
    (0xC0000000, 24),
    (0xC00000AA, 31),
    (0xC0000200, 24),
    (0xC0A80000, 16),
    (0xC6120000, 15),
    (0xC6336400, 24),
    (0xCB007100, 24),
    (0xF0000000, 4),
    (0xFFFFFFFF, 32),
)


class AddressValueError(ValueError):
    """A Value Error related to the address."""


class NetmaskValueError(ValueError):
    """A Value Error related to the netmask."""


def _prefix_mask_v4(plen: int) -> int:
    return int(_lib.py_ipv4_prefix_mask(plen))


def _hostmask_v4(plen: int) -> int:
    return int(_lib.py_ipv4_hostmask(plen))


def _parse_v4_str(s: str) -> int:
    raw = s.encode("ascii", errors="strict")
    val = int(_lib.py_ipv4_parse(raw, len(raw)))
    if val < 0:
        raise AddressValueError(f"Expected 4 octets in {s!r}")
    return val


def _format_v4(addr: int) -> str:
    buf = _lib.py_ipv4_format(addr & _ALL_ONES_V4)
    data, err = take_buf(_ffi, _lib, buf)
    if err != 0:
        raise AddressValueError(data.decode("utf-8", errors="replace"))
    return data.decode("ascii")


def _parse_v6_str(ip_str: str) -> Tuple[int, Optional[str]]:
    if not ip_str:
        raise AddressValueError("Address cannot be empty")
    scope_id: Optional[str] = None
    if "%" in ip_str:
        ip_str, scope_id = ip_str.split("%", 1)
        if not scope_id:
            raise AddressValueError(f"Empty scope id in {ip_str!r}")

    if ip_str.count("::") > 1:
        raise AddressValueError(f"At most one '::' permitted in {ip_str!r}")

    parts = ip_str.split("::")
    if len(parts) == 2:
        left_s, right_s = parts
        left = left_s.split(":") if left_s else []
        right = right_s.split(":") if right_s else []
    else:
        left = ip_str.split(":")
        right = []

    def _parse_group_list(groups: list[str], allow_v4: bool) -> list[int]:
        out: list[int] = []
        for idx, g in enumerate(groups):
            if "." in g:
                if not allow_v4 or idx != len(groups) - 1:
                    raise AddressValueError(f"Misplaced IPv4 suffix in {ip_str!r}")
                v4 = _parse_v4_str(g)
                out.append((v4 >> 16) & 0xFFFF)
                out.append(v4 & 0xFFFF)
            else:
                if not g or len(g) > 4:
                    raise AddressValueError(f"Invalid hextet {g!r} in {ip_str!r}")
                if not all(c in "0123456789abcdefABCDEF" for c in g):
                    raise AddressValueError(f"Invalid hex digit in {g!r}")
                out.append(int(g, 16))
        return out

    if len(parts) == 2:
        left_vals = _parse_group_list(left, allow_v4=not right)
        right_vals = _parse_group_list(right, allow_v4=True)
        missing = 8 - (len(left_vals) + len(right_vals))
        if missing < 1:
            raise AddressValueError(f"Too many hextets in {ip_str!r}")
        hextets = left_vals + [0] * missing + right_vals
    else:
        hextets = _parse_group_list(left, allow_v4=True)
        if len(hextets) != 8:
            raise AddressValueError(f"Expected 8 hextets in {ip_str!r}")

    val = 0
    for h in hextets:
        val = (val << 16) | h
    return val, scope_id


def _format_v6(ip_int: int) -> str:
    # RFC 5952 section 5: IPv4-mapped IPv6 addresses (::ffff:a.b.c.d)
    if (ip_int >> 32) == 0xFFFF:
        return f"::ffff:{_format_v4(ip_int & 0xFFFFFFFF)}"
    hextets = [f"{(ip_int >> (16 * (7 - i))) & 0xFFFF:x}" for i in range(8)]
    # Find longest run of '0' of length >= 2 (leftmost wins ties per RFC 5952)
    best_start = -1
    best_len = 0
    cur_start = -1
    cur_len = 0
    for i, h in enumerate(hextets):
        if h == "0":
            if cur_start == -1:
                cur_start = i
                cur_len = 1
            else:
                cur_len += 1
            if cur_len > best_len:
                best_start = cur_start
                best_len = cur_len
        else:
            cur_start = -1
            cur_len = 0
    if best_len >= 2:
        left = ":".join(hextets[:best_start])
        right = ":".join(hextets[best_start + best_len :])
        return f"{left}::{right}"
    return ":".join(hextets)


def _prefixlen_from_netmask_v4(mask_int: int) -> int:
    if mask_int < 0 or mask_int > _ALL_ONES_V4:
        raise NetmaskValueError(f"Invalid netmask value {mask_int}")
    # Must be contiguous 1s followed by contiguous 0s
    inv = mask_int ^ _ALL_ONES_V4
    if inv & (inv + 1) != 0:
        raise NetmaskValueError(f"Netmask {mask_int:#x} is not contiguous")
    return bin(mask_int).count("1")


def _prefixlen_from_hostmask_v4(mask_int: int) -> int:
    return _prefixlen_from_netmask_v4(mask_int ^ _ALL_ONES_V4)


def _prefixlen_from_netmask_v6(mask_int: int) -> int:
    if mask_int < 0 or mask_int > _ALL_ONES_V6:
        raise NetmaskValueError("Invalid IPv6 netmask")
    inv = mask_int ^ _ALL_ONES_V6
    if inv & (inv + 1) != 0:
        raise NetmaskValueError("IPv6 netmask is not contiguous")
    return bin(mask_int).count("1")


class IPv4Address:
    """Represent and manipulate single IPv4 Addresses."""

    version = 4
    max_prefixlen = IPV4LENGTH

    def __init__(self, address: Union[int, str, bytes, "IPv4Address"]) -> None:
        if isinstance(address, IPv4Address):
            self._ip = address._ip
            return
        if isinstance(address, bool):
            raise AddressValueError(f"Invalid IPv4 address {address!r}")
        if isinstance(address, int):
            if address < 0 or address > _ALL_ONES_V4:
                raise AddressValueError(f"{address} is not a valid IPv4 address")
            self._ip = address
            return
        if isinstance(address, bytes):
            if len(address) != 4:
                raise AddressValueError(
                    f"Bytes representation must have length 4, got {len(address)}"
                )
            self._ip = int.from_bytes(address, "big")
            return
        if isinstance(address, str):
            if "/" in address:
                raise AddressValueError(f"Unexpected '/' in {address!r}")
            try:
                self._ip = _parse_v4_str(address)
            except UnicodeEncodeError as exc:
                raise AddressValueError(f"Non-ASCII character in {address!r}") from exc
            return
        raise AddressValueError(f"Unsupported address type: {type(address).__name__}")

    def __int__(self) -> int:
        return self._ip

    def __str__(self) -> str:
        return _format_v4(self._ip)

    def __repr__(self) -> str:
        return f"IPv4Address('{self}')"

    def __hash__(self) -> int:
        return hash(hex(self._ip))

    def __eq__(self, other: object) -> bool:
        if isinstance(other, IPv4Address):
            return self._ip == other._ip
        return NotImplemented

    def __lt__(self, other: object) -> bool:
        if isinstance(other, IPv4Address):
            return self._ip < other._ip
        return NotImplemented

    def __le__(self, other: object) -> bool:
        if isinstance(other, IPv4Address):
            return self._ip <= other._ip
        return NotImplemented

    def __gt__(self, other: object) -> bool:
        if isinstance(other, IPv4Address):
            return self._ip > other._ip
        return NotImplemented

    def __ge__(self, other: object) -> bool:
        if isinstance(other, IPv4Address):
            return self._ip >= other._ip
        return NotImplemented

    def __add__(self, other: int) -> "IPv4Address":
        if not isinstance(other, int):
            return NotImplemented
        return IPv4Address(self._ip + other)

    def __sub__(self, other: Union[int, "IPv4Address"]) -> Union["IPv4Address", int]:
        if isinstance(other, IPv4Address):
            return self._ip - other._ip
        if isinstance(other, int):
            return IPv4Address(self._ip - other)
        return NotImplemented

    @property
    def packed(self) -> bytes:
        return self._ip.to_bytes(4, "big")

    @property
    def exploded(self) -> str:
        return str(self)

    @property
    def compressed(self) -> str:
        return str(self)

    @property
    def is_private(self) -> bool:
        return bool(_lib.py_ipv4_is_private(self._ip))

    @property
    def is_loopback(self) -> bool:
        return bool(_lib.py_ipv4_is_loopback(self._ip))

    @property
    def is_global(self) -> bool:
        return bool(_lib.py_ipv4_is_global(self._ip))

    @property
    def is_multicast(self) -> bool:
        return bool(_lib.py_ipv4_is_multicast(self._ip))

    @property
    def is_link_local(self) -> bool:
        return bool(_lib.py_ipv4_in_network(self._ip, 0xA9FE0000, 16))

    @property
    def is_unspecified(self) -> bool:
        return self._ip == 0

    @property
    def is_reserved(self) -> bool:
        return bool(_lib.py_ipv4_in_network(self._ip, 0xF0000000, 4))


class IPv4Network:
    """Represent and manipulate 32-bit IPv4 networks."""

    version = 4
    max_prefixlen = IPV4LENGTH

    def __init__(
        self,
        address: Union[
            int,
            str,
            bytes,
            IPv4Address,
            Tuple[Union[int, str, IPv4Address], Union[int, str]],
        ],
        strict: bool = True,
    ) -> None:
        if isinstance(address, tuple):
            if len(address) != 2:
                raise AddressValueError(f"Expected 2-tuple, got {address!r}")
            addr_part, mask_part = address
            base_addr = IPv4Address(addr_part)
            plen = self._parse_prefixlen_or_mask(str(mask_part))
        elif isinstance(address, (int, bytes, IPv4Address)):
            base_addr = IPv4Address(address)
            plen = IPV4LENGTH
        elif isinstance(address, str):
            parts = address.split("/")
            if len(parts) > 2:
                raise AddressValueError(f"Only one '/' permitted in {address!r}")
            base_addr = IPv4Address(parts[0])
            plen = (
                self._parse_prefixlen_or_mask(parts[1])
                if len(parts) == 2
                else IPV4LENGTH
            )
        else:
            raise AddressValueError(f"Unsupported network address: {address!r}")

        mask_int = _prefix_mask_v4(plen)
        if strict and (base_addr._ip & mask_int) != base_addr._ip:
            raise ValueError(f"{address} has host bits set")

        self._prefixlen = plen
        self.network_address = IPv4Address(base_addr._ip & mask_int)
        self.netmask = IPv4Address(mask_int)
        self.hostmask = IPv4Address(_hostmask_v4(plen))

    @staticmethod
    def _parse_prefixlen_or_mask(mask_str: str) -> int:
        if mask_str.isascii() and mask_str.isdigit():
            plen = int(mask_str)
            if 0 <= plen <= IPV4LENGTH:
                return plen
            raise NetmaskValueError(f"{mask_str!r} is not a valid netmask")
        try:
            m = _parse_v4_str(mask_str)
        except AddressValueError as exc:
            raise NetmaskValueError(f"{mask_str!r} is not a valid netmask") from exc
        try:
            return _prefixlen_from_netmask_v4(m)
        except NetmaskValueError:
            return _prefixlen_from_hostmask_v4(m)

    @property
    def prefixlen(self) -> int:
        return self._prefixlen

    @property
    def broadcast_address(self) -> IPv4Address:
        return IPv4Address(self.network_address._ip | self.hostmask._ip)

    @property
    def num_addresses(self) -> int:
        return 1 << (IPV4LENGTH - self._prefixlen)

    @property
    def with_prefixlen(self) -> str:
        return f"{self.network_address}/{self._prefixlen}"

    @property
    def with_netmask(self) -> str:
        return f"{self.network_address}/{self.netmask}"

    @property
    def with_hostmask(self) -> str:
        return f"{self.network_address}/{self.hostmask}"

    @property
    def is_private(self) -> bool:
        net = self.network_address._ip
        bcast = self.broadcast_address._ip
        # Exceptions (192.0.0.9/32, 192.0.0.10/32) are not private
        if net <= 0xC0000009 <= bcast or net <= 0xC000000A <= bcast:
            return False
        for base, plen in _V4_PRIVATE_RANGES:
            mask = _prefix_mask_v4(plen)
            end = base | (mask ^ _ALL_ONES_V4)
            if net >= base and bcast <= end:
                return True
        return False

    @property
    def is_loopback(self) -> bool:
        return self.network_address.is_loopback and self.broadcast_address.is_loopback

    @property
    def is_global(self) -> bool:
        net = self.network_address._ip
        bcast = self.broadcast_address._ip
        # Match CPython 3.12: global iff not in shared (100.64.0.0/10) and not private
        if net >= 0x64400000 and bcast <= 0x647FFFFF:
            return False
        return not self.is_private

    @property
    def is_multicast(self) -> bool:
        return self.network_address.is_multicast and self.broadcast_address.is_multicast

    def __str__(self) -> str:
        return f"{self.network_address}/{self._prefixlen}"

    def __repr__(self) -> str:
        return f"IPv4Network('{self}')"

    def __hash__(self) -> int:
        return hash((self.network_address._ip, self.netmask._ip))

    def __eq__(self, other: object) -> bool:
        if isinstance(other, IPv4Network):
            return (
                self.network_address._ip == other.network_address._ip
                and self._prefixlen == other._prefixlen
            )
        return NotImplemented

    def __lt__(self, other: object) -> bool:
        if isinstance(other, IPv4Network):
            return (self.network_address._ip, self.netmask._ip) < (
                other.network_address._ip,
                other.netmask._ip,
            )
        return NotImplemented

    def __le__(self, other: object) -> bool:
        if isinstance(other, IPv4Network):
            return (self.network_address._ip, self.netmask._ip) <= (
                other.network_address._ip,
                other.netmask._ip,
            )
        return NotImplemented

    def __gt__(self, other: object) -> bool:
        if isinstance(other, IPv4Network):
            return (self.network_address._ip, self.netmask._ip) > (
                other.network_address._ip,
                other.netmask._ip,
            )
        return NotImplemented

    def __ge__(self, other: object) -> bool:
        if isinstance(other, IPv4Network):
            return (self.network_address._ip, self.netmask._ip) >= (
                other.network_address._ip,
                other.netmask._ip,
            )
        return NotImplemented

    def __contains__(self, other: object) -> bool:
        if isinstance(other, IPv4Address):
            return bool(
                _lib.py_ipv4_in_network(
                    other._ip, self.network_address._ip, self._prefixlen
                )
            )
        if isinstance(other, IPv4Network):
            return self.supernet_of(other)
        return False

    def __iter__(self) -> Iterator[IPv4Address]:
        net = self.network_address._ip
        bcast = self.broadcast_address._ip
        for x in range(net, bcast + 1):
            yield IPv4Address(x)

    def hosts(self) -> Iterator[IPv4Address]:
        net = self.network_address._ip
        bcast = self.broadcast_address._ip
        if self._prefixlen >= 31:
            for x in range(net, bcast + 1):
                yield IPv4Address(x)
        else:
            for x in range(net + 1, bcast):
                yield IPv4Address(x)

    def subnets(
        self, prefixlen_diff: int = 1, new_prefix: Optional[int] = None
    ) -> Iterator["IPv4Network"]:
        if self._prefixlen == IPV4LENGTH:
            yield self
            return
        if new_prefix is not None:
            if new_prefix < self._prefixlen:
                raise ValueError("new prefix must be longer")
            if new_prefix > IPV4LENGTH:
                raise ValueError("invalid prefix")
            prefixlen_diff = new_prefix - self._prefixlen
        if prefixlen_diff < 0:
            raise ValueError("prefix length diff must be >= 0")
        target = self._prefixlen + prefixlen_diff
        if target > IPV4LENGTH:
            raise ValueError("prefix length after diff is invalid")
        step = 1 << (IPV4LENGTH - target)
        cur = self.network_address._ip
        end = self.broadcast_address._ip
        while cur <= end:
            yield IPv4Network((cur, target), strict=True)
            cur += step

    def supernet(
        self, prefixlen_diff: int = 1, new_prefix: Optional[int] = None
    ) -> "IPv4Network":
        if self._prefixlen == 0:
            return self
        if new_prefix is not None:
            if new_prefix > self._prefixlen:
                raise ValueError("new prefix must be shorter")
            prefixlen_diff = self._prefixlen - new_prefix
        if prefixlen_diff < 0:
            raise ValueError("prefix length diff must be >= 0")
        target = max(0, self._prefixlen - prefixlen_diff)
        mask = _prefix_mask_v4(target)
        return IPv4Network((self.network_address._ip & mask, target), strict=True)

    def subnet_of(self, other: "IPv4Network") -> bool:
        return (
            self.network_address._ip >= other.network_address._ip
            and self.broadcast_address._ip <= other.broadcast_address._ip
        )

    def supernet_of(self, other: "IPv4Network") -> bool:
        return other.subnet_of(self)

    def overlaps(self, other: "IPv4Network") -> bool:
        return (
            other.network_address in self
            or other.broadcast_address in self
            or self.network_address in other
            or self.broadcast_address in other
        )


class IPv6Address:
    """Represent and manipulate single IPv6 Addresses."""

    version = 6
    max_prefixlen = IPV6LENGTH

    def __init__(self, address: Union[int, str, bytes, "IPv6Address"]) -> None:
        self._scope_id: Optional[str] = None
        if isinstance(address, IPv6Address):
            self._ip = address._ip
            self._scope_id = address._scope_id
            return
        if isinstance(address, bool):
            raise AddressValueError(f"Invalid IPv6 address {address!r}")
        if isinstance(address, int):
            if address < 0 or address > _ALL_ONES_V6:
                raise AddressValueError(f"{address} is not a valid IPv6 address")
            self._ip = address
            return
        if isinstance(address, bytes):
            if len(address) != 16:
                raise AddressValueError(
                    f"Bytes representation must have length 16, got {len(address)}"
                )
            self._ip = int.from_bytes(address, "big")
            return
        if isinstance(address, str):
            if "/" in address:
                raise AddressValueError(f"Unexpected '/' in {address!r}")
            self._ip, self._scope_id = _parse_v6_str(address)
            return
        raise AddressValueError(f"Unsupported address type: {type(address).__name__}")

    def __int__(self) -> int:
        return self._ip

    def __str__(self) -> str:
        s = _format_v6(self._ip)
        if self._scope_id:
            return f"{s}%{self._scope_id}"
        return s

    def __repr__(self) -> str:
        return f"IPv6Address('{self}')"

    def __hash__(self) -> int:
        return hash((self._ip, self._scope_id))

    def __eq__(self, other: object) -> bool:
        if isinstance(other, IPv6Address):
            return self._ip == other._ip and self._scope_id == other._scope_id
        return NotImplemented

    def __lt__(self, other: object) -> bool:
        if isinstance(other, IPv6Address):
            return self._ip < other._ip
        return NotImplemented

    def __le__(self, other: object) -> bool:
        if isinstance(other, IPv6Address):
            return self._ip <= other._ip
        return NotImplemented

    def __gt__(self, other: object) -> bool:
        if isinstance(other, IPv6Address):
            return self._ip > other._ip
        return NotImplemented

    def __ge__(self, other: object) -> bool:
        if isinstance(other, IPv6Address):
            return self._ip >= other._ip
        return NotImplemented

    @property
    def scope_id(self) -> Optional[str]:
        return self._scope_id

    @property
    def packed(self) -> bytes:
        return self._ip.to_bytes(16, "big")

    @property
    def exploded(self) -> str:
        if (self._ip >> 32) == 0xFFFF:
            base = f"0000:0000:0000:0000:0000:ffff:{_format_v4(self._ip & 0xFFFFFFFF)}"
        else:
            base = ":".join(
                f"{(self._ip >> (16 * (7 - i))) & 0xFFFF:04x}" for i in range(8)
            )
        return f"{base}%{self._scope_id}" if self._scope_id else base

    @property
    def compressed(self) -> str:
        return str(self)

    @property
    def is_loopback(self) -> bool:
        return self._ip == 1

    @property
    def is_unspecified(self) -> bool:
        return self._ip == 0

    @property
    def is_multicast(self) -> bool:
        return (self._ip >> 120) == 0xFF

    @property
    def is_link_local(self) -> bool:
        return (self._ip >> 118) == 0x3FA  # fe80::/10

    @property
    def is_private(self) -> bool:
        a = self._ip
        if a == 0 or a == 1:
            return True
        if (a >> 121) == 0x7E:  # fc00::/7
            return True
        if (a >> 118) == 0x3FA:  # fe80::/10
            return True
        if (a >> 96) == 0x20010DB8:  # 2001:db8::/32
            return True
        if (a >> 100) == 0x0064FF9B:  # 64:ff9b::/96 -> wait: 64:ff9b:1::/48
            return False
        if (a >> 32) == 0x00000000000000000000FFFF:  # ::ffff:0:0/96
            return IPv4Address(a & _ALL_ONES_V4).is_private
        return False

    @property
    def is_global(self) -> bool:
        return not self.is_private


class IPv6Network:
    """Represent and manipulate 128-bit IPv6 networks."""

    version = 6
    max_prefixlen = IPV6LENGTH

    def __init__(
        self,
        address: Union[
            int,
            str,
            bytes,
            IPv6Address,
            Tuple[Union[int, str, IPv6Address], Union[int, str]],
        ],
        strict: bool = True,
    ) -> None:
        if isinstance(address, tuple):
            base_addr = IPv6Address(address[0])
            plen = self._parse_prefixlen(str(address[1]))
        elif isinstance(address, (int, bytes, IPv6Address)):
            base_addr = IPv6Address(address)
            plen = IPV6LENGTH
        elif isinstance(address, str):
            parts = address.split("/")
            if len(parts) > 2:
                raise AddressValueError(f"Only one '/' permitted in {address!r}")
            base_addr = IPv6Address(parts[0])
            plen = self._parse_prefixlen(parts[1]) if len(parts) == 2 else IPV6LENGTH
        else:
            raise AddressValueError(f"Unsupported network address: {address!r}")

        mask_int = (
            0 if plen == 0 else ((_ALL_ONES_V6 << (IPV6LENGTH - plen)) & _ALL_ONES_V6)
        )
        if strict and (base_addr._ip & mask_int) != base_addr._ip:
            raise ValueError(f"{address} has host bits set")

        self._prefixlen = plen
        self.network_address = IPv6Address(base_addr._ip & mask_int)
        self.netmask = IPv6Address(mask_int)
        self.hostmask = IPv6Address(mask_int ^ _ALL_ONES_V6)

    @staticmethod
    def _parse_prefixlen(mask_str: str) -> int:
        if mask_str.isascii() and mask_str.isdigit():
            plen = int(mask_str)
            if 0 <= plen <= IPV6LENGTH:
                return plen
        raise NetmaskValueError(f"{mask_str!r} is not a valid IPv6 netmask")

    @property
    def prefixlen(self) -> int:
        return self._prefixlen

    @property
    def broadcast_address(self) -> IPv6Address:
        return IPv6Address(self.network_address._ip | self.hostmask._ip)

    @property
    def num_addresses(self) -> int:
        return 1 << (IPV6LENGTH - self._prefixlen)

    @property
    def is_private(self) -> bool:
        return self.network_address.is_private and self.broadcast_address.is_private

    @property
    def is_loopback(self) -> bool:
        return self.network_address.is_loopback and self.broadcast_address.is_loopback

    @property
    def is_global(self) -> bool:
        return self.network_address.is_global and self.broadcast_address.is_global

    @property
    def is_multicast(self) -> bool:
        return self.network_address.is_multicast and self.broadcast_address.is_multicast

    def __str__(self) -> str:
        return f"{self.network_address}/{self._prefixlen}"

    def __repr__(self) -> str:
        return f"IPv6Network('{self}')"

    def __hash__(self) -> int:
        return hash((self.network_address._ip, self.netmask._ip))

    def __eq__(self, other: object) -> bool:
        if isinstance(other, IPv6Network):
            return (
                self.network_address._ip == other.network_address._ip
                and self._prefixlen == other._prefixlen
            )
        return NotImplemented

    def __contains__(self, other: object) -> bool:
        if isinstance(other, IPv6Address):
            return (other._ip & self.netmask._ip) == self.network_address._ip
        if isinstance(other, IPv6Network):
            return (
                other.network_address._ip >= self.network_address._ip
                and other.broadcast_address._ip <= self.broadcast_address._ip
            )
        return False

    def __iter__(self) -> Iterator[IPv6Address]:
        net = self.network_address._ip
        bcast = self.broadcast_address._ip
        for x in range(net, bcast + 1):
            yield IPv6Address(x)

    def hosts(self) -> Iterator[IPv6Address]:
        net = self.network_address._ip
        bcast = self.broadcast_address._ip
        if self._prefixlen >= 127:
            for x in range(net, bcast + 1):
                yield IPv6Address(x)
        else:
            for x in range(net + 1, bcast + 1):
                yield IPv6Address(x)

    def subnets(
        self, prefixlen_diff: int = 1, new_prefix: Optional[int] = None
    ) -> Iterator["IPv6Network"]:
        if self._prefixlen == IPV6LENGTH:
            yield self
            return
        if new_prefix is not None:
            if new_prefix < self._prefixlen:
                raise ValueError("new prefix must be longer")
            if new_prefix > IPV6LENGTH:
                raise ValueError("invalid prefix")
            prefixlen_diff = new_prefix - self._prefixlen
        if prefixlen_diff < 0:
            raise ValueError("prefix length diff must be >= 0")
        target = self._prefixlen + prefixlen_diff
        if target > IPV6LENGTH:
            raise ValueError("prefix length after diff is invalid")
        step = 1 << (IPV6LENGTH - target)
        cur = self.network_address._ip
        end = self.broadcast_address._ip
        while cur <= end:
            yield IPv6Network((cur, target), strict=True)
            cur += step


def ip_address(
    address: Union[int, str, bytes, IPv4Address, IPv6Address]
) -> Union[IPv4Address, IPv6Address]:
    """Take an IP string/int/bytes and return an object of the correct type."""
    if isinstance(address, (IPv4Address, IPv6Address)):
        return address
    try:
        return IPv4Address(address)
    except (AddressValueError, NetmaskValueError):
        pass
    try:
        return IPv6Address(address)
    except (AddressValueError, NetmaskValueError):
        pass
    raise ValueError(f"{address!r} does not appear to be an IPv4 or IPv6 address")


def ip_network(
    address: Any,
    strict: bool = True,
) -> Union[IPv4Network, IPv6Network]:
    """Take an IP string/int/bytes and return an object of the correct type."""
    try:
        return IPv4Network(address, strict=strict)
    except (AddressValueError, NetmaskValueError):
        pass
    try:
        return IPv6Network(address, strict=strict)
    except (AddressValueError, NetmaskValueError):
        pass
    raise ValueError(f"{address!r} does not appear to be an IPv4 or IPv6 network")


__all__ = [
    "AddressValueError",
    "IPv4Address",
    "IPv4Network",
    "IPv6Address",
    "IPv6Network",
    "NetmaskValueError",
    "ip_address",
    "ip_network",
]
