from __future__ import annotations

import struct
from collections import OrderedDict
from dataclasses import dataclass, field


@dataclass
class Variant:
    type_id: int
    value: object


@dataclass
class ValueTree:
    type: str
    attributes: OrderedDict[str, Variant] = field(default_factory=OrderedDict)
    children: list["ValueTree"] = field(default_factory=list)

    def child(self, type_name: str) -> "ValueTree":
        return next(item for item in self.children if item.type == type_name)


class _Reader:
    def __init__(self, data: bytes):
        self.data = data
        self.position = 0

    def read(self, size: int) -> bytes:
        end = self.position + size
        if end > len(self.data):
            raise ValueError("Truncated JUCE ValueTree data")
        value = self.data[self.position:end]
        self.position = end
        return value

    def byte(self) -> int:
        return self.read(1)[0]

    def compressed_int(self) -> int:
        size = self.byte()
        if size > 4:
            raise ValueError("Invalid JUCE compressed integer")
        return int.from_bytes(self.read(size), "little", signed=False) if size else 0

    def string(self) -> str:
        end = self.data.find(b"\0", self.position)
        if end < 0:
            raise ValueError("Unterminated JUCE string")
        raw = self.data[self.position:end]
        self.position = end + 1
        return raw.decode("utf-8")


def _compressed_int(value: int) -> bytes:
    if value < 0:
        raise ValueError("JUCE compressed integers must be non-negative")
    if value == 0:
        return b"\0"
    size = max(1, (value.bit_length() + 7) // 8)
    return bytes((size,)) + value.to_bytes(size, "little")


def _string(value: str) -> bytes:
    return value.encode("utf-8") + b"\0"


def _parse_variant(reader: _Reader) -> Variant:
    payload_size = reader.compressed_int()
    payload = _Reader(reader.read(payload_size))
    type_id = payload.byte()
    if type_id == 1:
        value: object = struct.unpack("<i", payload.read(4))[0]
    elif type_id == 2:
        value = True
    elif type_id == 3:
        value = False
    elif type_id == 4:
        value = struct.unpack("<d", payload.read(8))[0]
    elif type_id == 5:
        value = payload.string()
    elif type_id == 6:
        value = struct.unpack("<q", payload.read(8))[0]
    elif type_id == 7:
        value = [_parse_variant(payload) for _ in range(payload.compressed_int())]
    elif type_id == 8:
        value = payload.read(len(payload.data) - payload.position)
    elif type_id == 9:
        value = None
    else:
        raise ValueError(f"Unsupported JUCE variant type {type_id}")
    if payload.position != len(payload.data):
        raise ValueError("Unexpected trailing JUCE variant data")
    return Variant(type_id, value)


def _dump_variant(variant: Variant) -> bytes:
    type_id, value = variant.type_id, variant.value
    if type_id == 1:
        body = struct.pack("<i", int(value))
    elif type_id in (2, 3, 9):
        body = b""
    elif type_id == 4:
        body = struct.pack("<d", float(value))
    elif type_id == 5:
        body = _string(str(value))
    elif type_id == 6:
        body = struct.pack("<q", int(value))
    elif type_id == 7:
        items = list(value)  # type: ignore[arg-type]
        body = _compressed_int(len(items)) + b"".join(_dump_variant(item) for item in items)
    elif type_id == 8:
        body = bytes(value)  # type: ignore[arg-type]
    else:
        raise ValueError(f"Unsupported JUCE variant type {type_id}")
    payload = bytes((type_id,)) + body
    return _compressed_int(len(payload)) + payload


def _parse_tree(reader: _Reader) -> ValueTree:
    tree = ValueTree(reader.string())
    for _ in range(reader.compressed_int()):
        name = reader.string()
        tree.attributes[name] = _parse_variant(reader)
    tree.children = [_parse_tree(reader) for _ in range(reader.compressed_int())]
    return tree


def parse_value_tree(data: bytes) -> ValueTree:
    reader = _Reader(data)
    tree = _parse_tree(reader)
    if reader.position != len(data):
        raise ValueError("Unexpected trailing JUCE ValueTree data")
    return tree


def dump_value_tree(tree: ValueTree) -> bytes:
    result = bytearray(_string(tree.type))
    result.extend(_compressed_int(len(tree.attributes)))
    for name, value in tree.attributes.items():
        result.extend(_string(name))
        result.extend(_dump_variant(value))
    result.extend(_compressed_int(len(tree.children)))
    for child in tree.children:
        result.extend(dump_value_tree(child))
    return bytes(result)


def integer(value: int) -> Variant:
    return Variant(1, int(value))


def double(value: float) -> Variant:
    return Variant(4, float(value))


def string(value: str) -> Variant:
    return Variant(5, str(value))


def binary(value: bytes) -> Variant:
    return Variant(8, bytes(value))
