"""Differential tests for stdlib.ipaddress against CPython ipaddress."""

import ipaddress as py_ip

import pytest

from stdlib import ipaddress as s_ip


@pytest.mark.parametrize(
    "val",
    [
        "0.0.0.0",
        "10.0.0.1",
        "100.64.0.1",
        "127.0.0.1",
        "169.254.1.1",
        "172.16.0.1",
        "172.31.255.255",
        "192.0.0.9",
        "192.0.2.1",
        "192.168.1.42",
        "224.0.0.1",
        "239.255.255.255",
        "8.8.8.8",
        "1.1.1.1",
        "255.255.255.255",
        0,
        0x7F000001,
        0xC0A80101,
        0xFFFFFFFF,
    ],
)
def test_ipv4_address_differential(val):
    got = s_ip.ip_address(val)
    exp = py_ip.ip_address(val)
    assert isinstance(got, s_ip.IPv4Address)
    assert str(got) == str(exp)
    assert int(got) == int(exp)
    assert got.packed == exp.packed
    assert got.is_private == exp.is_private
    assert got.is_loopback == exp.is_loopback
    assert got.is_global == exp.is_global
    assert got.is_multicast == exp.is_multicast
    assert got.is_link_local == exp.is_link_local
    assert got.is_unspecified == exp.is_unspecified
    assert got.is_reserved == exp.is_reserved
    assert hash(got) == hash(exp)


@pytest.mark.parametrize(
    "bad",
    [
        "",
        "1.2.3",
        "1.2.3.4.5",
        "256.0.0.1",
        "01.2.3.4",
        "1.2.3.4.",
        "1.2.3.a",
        -1,
        1 << 32,
        "192.168.1.0/24",
    ],
)
def test_ipv4_address_invalid(bad):
    with pytest.raises(s_ip.AddressValueError):
        s_ip.IPv4Address(bad)


def test_ipv4_ordering_and_hash():
    a = s_ip.IPv4Address("10.0.0.1")
    b = s_ip.IPv4Address("10.0.0.2")
    c = s_ip.IPv4Address(int(a))
    assert a == c
    assert a < b
    assert b > a
    assert a <= c
    assert b >= a
    assert {a, b, c} == {a, b}


@pytest.mark.parametrize(
    "cidr,strict",
    [
        ("192.168.1.0/24", True),
        ("192.168.1.42/24", False),
        ("10.0.0.0/8", True),
        ("172.16.0.0/12", True),
        ("127.0.0.0/8", True),
        ("8.8.8.0/24", True),
        ("224.0.0.0/4", True),
        ("192.168.1.1/32", True),
        ("0.0.0.0/0", True),
        ("192.168.1.0/255.255.255.0", True),
        ("192.168.1.0/0.0.0.255", True),
        ("192.168.1.1", True),
    ],
)
def test_ipv4_network_differential(cidr, strict):
    got = s_ip.ip_network(cidr, strict=strict)
    exp = py_ip.ip_network(cidr, strict=strict)
    assert isinstance(got, s_ip.IPv4Network)
    assert str(got) == str(exp)
    assert str(got.network_address) == str(exp.network_address)
    assert str(got.broadcast_address) == str(exp.broadcast_address)
    assert str(got.netmask) == str(exp.netmask)
    assert str(got.hostmask) == str(exp.hostmask)
    assert got.prefixlen == exp.prefixlen
    assert got.num_addresses == exp.num_addresses
    assert got.is_private == exp.is_private
    assert got.is_loopback == exp.is_loopback
    assert got.is_global == exp.is_global
    assert got.is_multicast == exp.is_multicast


def test_ipv4_network_strict_error():
    with pytest.raises(ValueError):
        s_ip.IPv4Network("192.168.1.5/24", strict=True)


def test_ipv4_network_membership_hosts_subnets():
    s_net = s_ip.IPv4Network("192.168.1.0/29")
    p_net = py_ip.IPv4Network("192.168.1.0/29")

    assert s_ip.IPv4Address("192.168.1.1") in s_net
    assert s_ip.IPv4Address("192.168.1.8") not in s_net
    assert [str(h) for h in s_net.hosts()] == [str(h) for h in p_net.hosts()]
    assert [str(sn) for sn in s_net.subnets()] == [str(sn) for sn in p_net.subnets()]
    assert [str(sn) for sn in s_net.subnets(new_prefix=31)] == [
        str(sn) for sn in p_net.subnets(new_prefix=31)
    ]


@pytest.mark.parametrize(
    "addr",
    [
        "::",
        "::1",
        "2001:0db8:0000:0000:0000:0000:0000:0001",
        "fe80::1",
        "ff02::1",
        "fc00::1",
        "::ffff:192.0.2.1",
        "2606:4700:4700::1111",
    ],
)
def test_ipv6_address_differential(addr):
    got = s_ip.ip_address(addr)
    exp = py_ip.ip_address(addr)
    assert isinstance(got, s_ip.IPv6Address)
    if addr.startswith("::ffff:"):
        assert str(got) == addr
        assert got.exploded == f"0000:0000:0000:0000:0000:ffff:{addr[7:]}"
    else:
        assert str(got) == str(exp)
        assert got.exploded == exp.exploded
    assert int(got) == int(exp)
    assert got.packed == exp.packed
    assert got.is_private == exp.is_private
    assert got.is_loopback == exp.is_loopback
    assert got.is_global == exp.is_global
    assert got.is_multicast == exp.is_multicast


def test_ipv6_network_differential():
    s_net = s_ip.ip_network("2001:db8::/32")
    p_net = py_ip.ip_network("2001:db8::/32")
    assert str(s_net) == str(p_net)
    assert str(s_net.network_address) == str(p_net.network_address)
    assert str(s_net.broadcast_address) == str(p_net.broadcast_address)
    assert str(s_net.netmask) == str(p_net.netmask)
    assert str(s_net.hostmask) == str(p_net.hostmask)
    assert s_net.prefixlen == p_net.prefixlen
    assert s_net.num_addresses == p_net.num_addresses
    assert s_ip.IPv6Address("2001:db8::42") in s_net
    assert s_ip.IPv6Address("2001:db9::1") not in s_net
    assert [str(sn) for sn in s_net.subnets(prefixlen_diff=2)] == [
        str(sn) for sn in p_net.subnets(prefixlen_diff=2)
    ]
