"""Vocabulary-only adapter for the pinned llama.cpp b12024 Windows ABI.

The supervised caller must establish runtime/model identity, exact Job
membership and resource admission before entering. This module does not
grant authority, create a context, evaluate tokens or start a server.
"""
import ctypes as C
import os
from collections.abc import Callable
from pathlib import Path
from types import TracebackType
from typing import Any

from core.chunking.protected_unit import require

VOCABULARY_SIZE = 248320
MAX_PROMPT_BYTES = 8192
TOKEN_BUFFER = 4096


def token_capacity(prompt_bytes: int) -> int:
    """Keep the usual buffer, allowing byte fallback plus BOS/EOS on long probes."""
    require(0 < prompt_bytes <= MAX_PROMPT_BYTES, "native prompt byte bound")
    return max(TOKEN_BUFFER, prompt_bytes + 2)


class ModelParams(C.Structure):
    """llama_model_params from the historical pinned llama.h ddf48f85c."""
    _fields_ = [
        ("devices", C.c_void_p), ("tensor_buft_overrides", C.c_void_p),
        ("n_gpu_layers", C.c_int32), ("split_mode", C.c_int),
        ("load_mode", C.c_int), ("lazy_mode", C.c_int), ("main_gpu", C.c_int32),
        ("tensor_split", C.c_void_p), ("progress_callback", C.c_void_p),
        ("progress_callback_user_data", C.c_void_p), ("kv_overrides", C.c_void_p),
        *((name, C.c_bool) for name in ("vocab_only", "check_tensors", "use_extra_bufts",
                                      "no_host", "no_alloc", "load_mtp")),
    ]


def abi_contract() -> None:
    expected = {"devices": 0, "tensor_buft_overrides": 8, "n_gpu_layers": 16,
                "split_mode": 20, "load_mode": 24, "lazy_mode": 28, "main_gpu": 32,
                "tensor_split": 40, "progress_callback": 48,
                "progress_callback_user_data": 56, "kv_overrides": 64,
                "vocab_only": 72, "check_tensors": 73, "use_extra_bufts": 74,
                "no_host": 75, "no_alloc": 76, "load_mtp": 77}
    require(C.sizeof(C.c_void_p) == 8 and C.sizeof(C.c_int) == 4
            and C.sizeof(C.c_bool) == 1 and C.sizeof(ModelParams) == 80
            and all(getattr(ModelParams, k).offset == v for k, v in expected.items()),
            "native vocabulary ABI layout mismatch")


def _load_library(binroot: Path) -> Any:
    require(os.name == "nt", "native vocabulary requires Windows")
    abi_contract()
    dll = C.CDLL(str(binroot / "llama.dll"), winmode=0x900)
    for name, args, result in (
        ("llama_backend_init", [], None),
        ("llama_backend_free", [], None),
        ("llama_model_default_params", [], ModelParams),
        ("llama_model_load_from_file", [C.c_char_p, ModelParams], C.c_void_p),
        ("llama_model_free", [C.c_void_p], None),
        ("llama_model_get_vocab", [C.c_void_p], C.c_void_p),
        ("llama_vocab_n_tokens", [C.c_void_p], C.c_int32),
        ("llama_tokenize", [C.c_void_p, C.c_char_p, C.c_int32, C.POINTER(C.c_int32),
                            C.c_int32, C.c_bool, C.c_bool], C.c_int32),
    ):
        function = getattr(dll, name)
        function.argtypes, function.restype = args, result
    return dll


class NativeVocabulary:
    """One admitted vocabulary lifetime; never automatically reload or retry."""

    def __init__(self, binroot: Path, model: Path, check: Callable[[], None]) -> None:
        require(binroot.is_absolute() and model.is_absolute(), "absolute native resource paths required")
        self._binroot = binroot
        self._path = model
        self._check = check
        self._dll: Any = None
        self._model: int | None = None
        self._vocab: int | None = None
        self._initialized = False
        self._used = False

    def __enter__(self) -> "NativeVocabulary":
        require(not self._used, "vocabulary lifetime already used")
        self._used = True
        try:
            self._check()
            self._dll = _load_library(self._binroot)
            self._check()
            self._dll.llama_backend_init()
            self._initialized = True
            params = self._dll.llama_model_default_params()
            require(not params.vocab_only, "unexpected native default params")
            params.vocab_only = True
            params.n_gpu_layers = 0
            self._check()
            self._model = self._dll.llama_model_load_from_file(str(self._path).encode("utf-8"), params)
            require(bool(self._model), "native vocabulary load failed")
            self._check()
            self._vocab = self._dll.llama_model_get_vocab(self._model)
            require(bool(self._vocab), "no native vocabulary")
            require(self._dll.llama_vocab_n_tokens(self._vocab) == VOCABULARY_SIZE,
                    "native vocabulary size differs")
            self._check()
            return self
        except BaseException:
            self.__exit__(None, None, None)
            raise

    def __exit__(self, exc_type: type[BaseException] | None, exc: BaseException | None,
                 traceback: TracebackType | None) -> None:
        model, initialized = self._model, self._initialized
        self._model = self._vocab = None
        self._initialized = False
        try:
            if model:
                self._dll.llama_model_free(model)
        finally:
            if initialized:
                self._dll.llama_backend_free()

    def tokenize(self, prompt: bytes) -> list[int]:
        require(bool(self._vocab), "native vocabulary not active")
        require(isinstance(prompt, bytes) and 0 < len(prompt) <= MAX_PROMPT_BYTES,
                "native prompt byte bound")
        self._check()
        out = (C.c_int32 * token_capacity(len(prompt)))()
        n = self._dll.llama_tokenize(self._vocab, prompt, len(prompt), out, len(out), True, True)
        self._check()
        require(type(n) is int and 0 < n <= len(out), "native tokenization failed or exceeds buffer")
        return list(out[:n])
