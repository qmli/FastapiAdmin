"""把已安装的 fastapi 暴露为 Orientaisapi。

PyPI 上没有 orientaisapi 这个发行版。业务代码统一从 orientaisapi 导入，
这里在进程内把同名包和子模块转到 fastapi，并把 FastAPI 类改名为 Orientaisapi。
"""

from __future__ import annotations

import importlib
import importlib.abc
import importlib.machinery
import importlib.util
import sys

import fastapi as _fastapi

_PREFIX = __name__
_SKIP = {
    "__name__",
    "__package__",
    "__path__",
    "__file__",
    "__loader__",
    "__spec__",
    "__cached__",
    "__builtins__",
}


def _export_fastapi_api() -> None:
    for name in dir(_fastapi):
        if name.startswith("_") or name in _SKIP:
            continue
        globals()[name] = getattr(_fastapi, name)
    globals()["Orientaisapi"] = _fastapi.FastAPI


class _AliasLoader(importlib.abc.Loader):
    def __init__(self, real_name: str) -> None:
        self.real_name = real_name

    def create_module(self, spec: importlib.machinery.ModuleSpec):
        return importlib.import_module(self.real_name)

    def exec_module(self, module: object) -> None:
        return None


class _FastAPIAliasFinder(importlib.abc.MetaPathFinder):
    def find_spec(
        self,
        fullname: str,
        path: object,
        target: object = None,
    ) -> importlib.machinery.ModuleSpec | None:
        if fullname == _PREFIX or not fullname.startswith(_PREFIX + "."):
            return None
        real_name = "fastapi" + fullname[len(_PREFIX) :]
        real_spec = importlib.util.find_spec(real_name)
        if real_spec is None or real_spec.loader is None:
            return None
        return importlib.util.spec_from_loader(
            fullname,
            _AliasLoader(real_name),
            origin=real_spec.origin,
            is_package=real_spec.submodule_search_locations is not None,
        )


def _install_finder() -> None:
    if any(isinstance(finder, _FastAPIAliasFinder) for finder in sys.meta_path):
        return
    sys.meta_path.insert(0, _FastAPIAliasFinder())


_export_fastapi_api()
_install_finder()
