"""Native vocabulary adapter witnesses; no real DLL, model or context."""
import ctypes as C

import pytest

from core.chunking.protected_unit import ProtectedUnitError
from infra.adapters import index_translate_vocabulary as native

pytestmark = pytest.mark.unit


class FakeLibrary:
    def __init__(self):
        self.calls = []
        self.count = native.VOCABULARY_SIZE
        self.pointer = 10
        self.n = 3
        self.bad_default = False

    def llama_backend_init(self):
        self.calls.append("init")

    def llama_backend_free(self):
        self.calls.append("free_backend")

    def llama_model_default_params(self):
        p = native.ModelParams()
        p.vocab_only = self.bad_default
        return p

    def llama_model_load_from_file(self, path, params):
        assert path.endswith(b"model.gguf")
        assert params.vocab_only is True and params.n_gpu_layers == 0
        self.calls.append("load")
        return self.pointer

    def llama_model_get_vocab(self, model):
        assert model == 10
        return 20

    def llama_vocab_n_tokens(self, vocab):
        assert vocab == 20
        return self.count

    def llama_model_free(self, model):
        assert model == 10
        self.calls.append("free_model")

    def llama_tokenize(self, vocab, prompt, size, out, capacity, special, parse):
        assert vocab == 20 and size == len(prompt) and capacity == 4096
        assert special is parse is True
        self.calls.append("tokenize")
        out[0], out[1], out[2] = 1, 2, 3
        return self.n


@pytest.fixture
def subject(monkeypatch, tmp_path):
    dll = FakeLibrary()
    guards = []
    monkeypatch.setattr(native, "_load_library", lambda root: dll)
    instance = native.NativeVocabulary(tmp_path, tmp_path / "model.gguf", lambda: guards.append(1))
    assert dll.calls == guards == []
    return instance, dll, guards


def test_abi_matches_historical_layout():
    native.abi_contract()
    assert C.sizeof(native.ModelParams) == 80
    assert native.ModelParams.vocab_only.offset == 72


def test_vocabulary_only_lifetime_and_flags(subject):
    instance, dll, guards = subject
    with pytest.raises(ProtectedUnitError, match="not active"):
        instance.tokenize(b"prompt")
    with instance as vocab:
        assert vocab.tokenize(b"prompt") == [1, 2, 3]
    assert dll.calls == ["init", "load", "tokenize", "free_model", "free_backend"]
    assert len(guards) == 7
    with pytest.raises(ProtectedUnitError, match="already used"):
        with instance:
            pytest.fail("must not reload")
    with pytest.raises(ProtectedUnitError, match="not active"):
        instance.tokenize(b"prompt")


@pytest.mark.parametrize("failure", ["count", "load", "default"])
def test_failed_entry_releases_resources(subject, failure):
    instance, dll, _ = subject
    if failure == "count":
        dll.count = 1
    elif failure == "load":
        dll.pointer = 0
    else:
        dll.bad_default = True
    with pytest.raises(ProtectedUnitError):
        with instance:
            pytest.fail("entry must fail")
    assert dll.calls[-1] == "free_backend"
    assert ("free_model" in dll.calls) == (failure == "count")


@pytest.mark.parametrize("n", [0, -10, 4097])
def test_native_tokenization_failure_closes_lifetime(subject, n):
    instance, dll, _ = subject
    dll.n = n
    with pytest.raises(ProtectedUnitError, match="tokenization failed"):
        with instance:
            instance.tokenize(b"prompt")
    assert dll.calls == ["init", "load", "tokenize", "free_model", "free_backend"]


@pytest.mark.parametrize("prompt", [b"", b"x" * 8193])
def test_byte_bound_before_native_call(subject, prompt):
    instance, dll, _ = subject
    with pytest.raises(ProtectedUnitError, match="byte bound"):
        with instance:
            instance.tokenize(prompt)
    assert dll.calls == ["init", "load", "free_model", "free_backend"]


def test_guard_failure_after_load_frees_model(subject):
    instance, dll, guards = subject

    def check():
        guards.append(1)
        if "load" in dll.calls:
            raise RuntimeError("guard failed")

    instance._check = check
    with pytest.raises(RuntimeError, match="guard failed"):
        with instance:
            pytest.fail("must not enter")
    assert dll.calls == ["init", "load", "free_model", "free_backend"]


@pytest.mark.parametrize("size, expected", [(4094, 4096), (4095, 4097), (8192, 8194)])
def test_bounded_long_probe_capacity(subject, monkeypatch, size, expected):
    instance, dll, _ = subject

    def tokenize(vocab, prompt, length, out, capacity, special, parse):
        assert vocab == 20 and length == len(prompt) == size and special is parse is True
        assert capacity == len(out) == expected
        return expected

    monkeypatch.setattr(dll, "llama_tokenize", tokenize)
    with instance:
        assert len(instance.tokenize(b"x"*size)) == expected
