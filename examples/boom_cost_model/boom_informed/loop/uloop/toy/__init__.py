"""Core-owned toy/fake plugin set. Registered by registry.load_builtin()."""
from . import fake_target, qemu_toy  # noqa: F401

fake_target.register()
qemu_toy.register()
