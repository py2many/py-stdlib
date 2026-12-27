import io
import os
import tempfile

from stdlib import logging as st_log


def _reset_root():
    for h in list(st_log.root.handlers):
        st_log.root.removeHandler(h)
    st_log.root.setLevel(st_log.WARNING)
    st_log.disable(st_log.NOTSET)


def test_level_constants_and_names():
    assert st_log.NOTSET == 0
    assert st_log.DEBUG == 10
    assert st_log.INFO == 20
    assert st_log.WARNING == 30
    assert st_log.ERROR == 40
    assert st_log.CRITICAL == 50
    assert st_log.getLevelName(10) == "DEBUG"
    assert st_log.getLevelName("info") == 20
    assert st_log.getLevelName("WARNING") == 30
    assert st_log.getLevelName("CRITICAL") == 50


def test_basic_config_and_module_level_funcs():
    _reset_root()
    buf = io.StringIO()
    st_log.basicConfig(
        level=st_log.INFO,
        stream=buf,
        format="%(levelname)s:%(name)s:%(message)s",
        force=True,
    )
    st_log.debug("hidden")
    st_log.info("hello %s", "world")
    st_log.warning("careful")
    st_log.error("oops %d", 42)
    st_log.critical("boom")
    lines = buf.getvalue().splitlines()
    assert lines == [
        "INFO:root:hello world",
        "WARNING:root:careful",
        "ERROR:root:oops 42",
        "CRITICAL:root:boom",
    ]
    _reset_root()


def test_hierarchy_and_propagation():
    _reset_root()
    buf = io.StringIO()
    hdlr = st_log.StreamHandler(buf)
    hdlr.setFormatter(st_log.Formatter("%(name)s|%(levelname)s|%(message)s"))

    child = st_log.getLogger("app.mod.sub")
    parent = st_log.getLogger("app")
    parent.setLevel(st_log.INFO)
    parent.addHandler(hdlr)
    parent.propagate = False

    assert child.parent is st_log.getLogger("app.mod")
    assert child.parent is not None
    assert child.parent.parent is parent
    assert child.getEffectiveLevel() == st_log.INFO

    child.debug("skip")
    child.info("emit1")
    child.error("emit2")
    assert buf.getvalue().splitlines() == [
        "app.mod.sub|INFO|emit1",
        "app.mod.sub|ERROR|emit2",
    ]

    # Disable propagation stops parent handler
    buf.seek(0)
    buf.truncate(0)
    child.propagate = False
    child.error("stopped")
    assert buf.getvalue() == ""
    child.propagate = True

    parent.removeHandler(hdlr)
    assert not parent.handlers
    _reset_root()


def test_formatter_brace_style_and_handler_level():
    buf = io.StringIO()
    h = st_log.StreamHandler(buf)
    h.setLevel(st_log.ERROR)
    h.setFormatter(st_log.Formatter("{levelname}:{message}", style="{"))
    lg = st_log.getLogger("fmt_test")
    lg.setLevel(st_log.DEBUG)
    lg.propagate = False
    lg.addHandler(h)
    lg.info("ignored by handler")
    lg.error("shown")
    assert buf.getvalue() == "ERROR:shown\n"
    lg.removeHandler(h)


def test_file_handler():
    with tempfile.TemporaryDirectory() as tmp:
        fp = os.path.join(tmp, "out.log")
        fh = st_log.FileHandler(fp, mode="w", encoding="utf-8")
        fh.setFormatter(st_log.Formatter("%(levelname)s %(message)s"))
        lg = st_log.getLogger("file_test")
        lg.setLevel(st_log.INFO)
        lg.propagate = False
        lg.addHandler(fh)
        lg.info("written to disk")
        lg.removeHandler(fh)
        fh.close()
        with open(fp, "r", encoding="utf-8") as f:
            assert f.read() == "INFO written to disk\n"
