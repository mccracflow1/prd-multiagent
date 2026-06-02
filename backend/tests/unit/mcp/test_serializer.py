"""Unit tests for mcp/serializer.py — _ser utility."""
import datetime
import enum
import logging
import uuid
import unittest
from unittest.mock import patch


class MockEnum(enum.Enum):
    VALUE_ONE = "value_one"
    VALUE_TWO = "value_two"


class ObjWithPrivateAttrs:
    def __init__(self):
        self.public_attr = "public"
        self._private_attr = "private"
        self.__sa_instance_state = "should_be_excluded"


class ObjWithProblematicAttr:
    def __init__(self):
        self.good_attr = "good"

    @property
    def bad_attr(self):
        raise RuntimeError("intentional error")

    @property
    def another_bad(self):
        raise ValueError("another error")


class TestSerPrimitives(unittest.TestCase):
    def test_ser_none(self):
        from backend.mcp_server.serializer import _ser
        self.assertIsNone(_ser(None))

    def test_ser_str(self):
        from backend.mcp_server.serializer import _ser
        self.assertEqual(_ser("hello"), "hello")

    def test_ser_int(self):
        from backend.mcp_server.serializer import _ser
        self.assertEqual(_ser(42), 42)

    def test_ser_float(self):
        from backend.mcp_server.serializer import _ser
        self.assertEqual(_ser(3.14), 3.14)

    def test_ser_bool(self):
        from backend.mcp_server.serializer import _ser
        self.assertEqual(_ser(True), True)
        self.assertEqual(_ser(False), False)


class TestSerSpecialTypes(unittest.TestCase):
    def test_ser_uuid(self):
        from backend.mcp_server.serializer import _ser
        test_uuid = uuid.uuid4()
        result = _ser(test_uuid)
        self.assertIsInstance(result, str)
        self.assertEqual(result, str(test_uuid))

    def test_ser_datetime(self):
        from backend.mcp_server.serializer import _ser
        dt = datetime.datetime(2024, 1, 15, 10, 30, 0)
        result = _ser(dt)
        self.assertIsInstance(result, str)
        self.assertEqual(result, "2024-01-15T10:30:00")

    def test_ser_enum(self):
        from backend.mcp_server.serializer import _ser
        result = _ser(MockEnum.VALUE_ONE)
        self.assertEqual(result, "value_one")


class TestSerCollections(unittest.TestCase):
    def test_ser_list_empty(self):
        from backend.mcp_server.serializer import _ser
        self.assertEqual(_ser([]), [])

    def test_ser_list_with_uuid(self):
        from backend.mcp_server.serializer import _ser
        test_uuid = uuid.uuid4()
        result = _ser([test_uuid, "text", 123])
        self.assertEqual(result, [str(test_uuid), "text", 123])

    def test_ser_dict(self):
        from backend.mcp_server.serializer import _ser
        result = _ser({"key": "value", "num": 42})
        self.assertEqual(result, {"key": "value", "num": 42})

    def test_ser_dict_nested(self):
        from backend.mcp_server.serializer import _ser
        test_uuid = uuid.uuid4()
        result = _ser({
            "outer": {
                "inner": [test_uuid, {"nested_key": True}]
            }
        })
        self.assertEqual(result["outer"]["inner"][0], str(test_uuid))
        self.assertEqual(result["outer"]["inner"][1]["nested_key"], True)


class TestSerObjects(unittest.TestCase):
    def test_ser_object_with_private_attrs(self):
        from backend.mcp_server.serializer import _ser
        obj = ObjWithPrivateAttrs()
        result = _ser(obj)
        self.assertEqual(result, {"public_attr": "public"})
        self.assertNotIn("_private_attr", result)
        self.assertNotIn("_sa_instance_state", result)

    def test_ser_object_with_problematic_attr(self):
        from backend.mcp_server.serializer import _ser
        obj = ObjWithProblematicAttr()
        # _ser uses vars(obj) which only iterates __dict__, not @property descriptors.
        # Therefore bad_attr/another_bad are never accessed and no warning is emitted.
        result = _ser(obj)
        self.assertEqual(result, {"good_attr": "good"})
        self.assertNotIn("bad_attr", result)
        self.assertNotIn("another_bad", result)


if __name__ == "__main__":
    unittest.main()
