import hashlib
import hmac
import json
import unittest
from unittest import mock

from wechatapilabs import WeChatAPI, WeChatAPIError, verify_webhook


class FakeResp:
    def __init__(self, body, status=200):
        self._body, self.status_code, self.headers = body, status, {}
        self.ok = status < 400

    def json(self):
        return self._body


class ClientTest(unittest.TestCase):
    def make(self, *bodies):
        c = WeChatAPI("k", max_retries=2)
        resps = [FakeResp(b) for b in bodies]
        c.session.request = mock.Mock(side_effect=resps)
        c.session.get = mock.Mock(side_effect=resps)
        return c

    def test_send_text(self):
        c = self.make({"code": 0, "data": {"msg_id": "m1"}})
        self.assertEqual(c.message.send_text("acc", "wxid_a", "hi"), {"msg_id": "m1"})
        args, kw = c.session.request.call_args
        self.assertEqual(args, ("POST", "https://api.wechatapilabs.com/v1/message/send_text"))
        self.assertEqual(kw["json"], {"account_id": "acc", "to": "wxid_a", "content": "hi"})
        self.assertEqual(c.session.headers["Authorization"], "Bearer k")

    def test_get_params(self):
        c = self.make({"code": 0, "data": {"online": True}})
        c.account.status("acc")
        self.assertEqual(c.session.get.call_args.kwargs["params"], {"account_id": "acc"})

    def test_retry_then_ok(self):
        c = self.make({"code": 45009, "message": "Rate limit", "data": {"retry_after": 0.01}}, {"code": 0, "data": {"ok": True}})
        self.assertEqual(c.group.notice("acc", "g", "x"), {"ok": True})

    def test_error(self):
        c = self.make({"code": 42001, "message": "Account offline", "request_id": "r1"})
        with self.assertRaises(WeChatAPIError) as cm:
            c.message.send_text("acc", "b", "c")
        self.assertEqual((cm.exception.code, cm.exception.request_id), (42001, "r1"))

    def test_iter_friends(self):
        c = self.make({"code": 0, "data": {"items": [{"wxid": "a"}], "next_cursor": "c2"}},
                      {"code": 0, "data": {"items": [{"wxid": "b"}], "next_cursor": None}})
        self.assertEqual([f["wxid"] for f in c.contact.iter_friends("acc")], ["a", "b"])

    def test_verify(self):
        body = json.dumps({"event": "message.received"}).encode()
        sig = hmac.new(b"s3cret", body, hashlib.sha256).hexdigest()
        self.assertTrue(verify_webhook(body, sig, "s3cret"))
        self.assertFalse(verify_webhook(body, sig, "nope"))
        self.assertFalse(verify_webhook(body, None, "s3cret"))


if __name__ == "__main__":
    unittest.main()
