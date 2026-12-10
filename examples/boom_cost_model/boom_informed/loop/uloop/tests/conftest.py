import os
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parents[2]
if str(CODE) not in sys.path:
    sys.path.insert(0, str(CODE))
SP = os.environ.get("ULOOP_CHIA_PATH")
if SP and SP not in sys.path:
    sys.path.append(SP)

import pytest  # noqa: E402

from uloop import registry  # noqa: E402

registry.load_builtin()


@pytest.fixture
def fake_arch():
    from uloop.config import load_arch
    return load_arch("fake")


def write_variant(tmp_path, name, patch: dict, base="fake"):
    """Write an arch variant YAML extending the packaged fake arch (patch is deep-merged by extends)."""
    import yaml
    from uloop.config import ARCH_DIRS
    p = tmp_path / f"{name}.yaml"
    doc = {"extends": str((ARCH_DIRS[0] / f"{base}.yaml").resolve()), **patch}
    p.write_text(yaml.safe_dump(doc))
    return p
