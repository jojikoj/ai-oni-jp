"""公開確認と送信処理の単体テスト。外部に通信しない。"""
from io import BytesIO
import json
import sys
from pathlib import Path
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from aioni import indexnow

host = "https://ai-oni.jp"
value = "0123456789abcdef"


def response(data=b"", status=200):
    f = BytesIO(data)
    f.status = status
    f.geturl = lambda: host + "/" + value + ".txt"
    return f


class Ownership(unittest.TestCase):
    @patch.object(indexnow, "KEY", "")
    def test_no_key_no_request(self):
        with patch("urllib.request.urlopen") as fetch:
            self.assertFalse(indexnow.submit([host+"/"])[0])
            fetch.assert_not_called()

    @patch.object(indexnow, "KEY", value)
    def test_wrong_site_and_wrong_file(self):
        with patch("urllib.request.urlopen", return_value=response(b"different")) as fetch:
            self.assertFalse(indexnow.submit(["https://example.com/test/"])[0])
            fetch.assert_not_called()
            self.assertFalse(indexnow.submit([host + "/lab/"])[0])
            self.assertEqual(fetch.call_count, 1)

    @patch.object(indexnow, "KEY", value)
    def test_accepted_and_pending(self):
        pages = [host + "/lab/",host + "/pilot/"]
        for code in (200, 202):
            with patch("urllib.request.urlopen", side_effect=[response(value.encode()),response(status=code)]) as fetch:
                accepted, reason = indexnow.submit(pages)
                self.assertTrue(accepted)
                self.assertIn(str(code), reason)
                self.assertNotIn(value, reason)
                self.assertEqual(json.loads(fetch.call_args_list[1].args[0].data),
                                 {"key":value,"host":"ai-oni.jp","urlList":pages})

    @patch.object(indexnow, "KEY", value)
    def test_unauthorized_is_not_accepted(self):
        error = HTTPError(indexnow.ENDPOINT,403,"Forbidden",None,BytesIO(b'{"errorCode":"KeyNotFound"}'))
        with patch("urllib.request.urlopen", side_effect=[response(value.encode()),error]):
            ok, msg=indexnow.submit([host + "/"])
            self.assertFalse(ok)
            self.assertIn("403", msg)


if __name__ == "__main__":
    unittest.main()
