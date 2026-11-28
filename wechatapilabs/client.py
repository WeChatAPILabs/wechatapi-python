import time
from typing import Any, Dict, Iterator, List, Optional

import requests

DEFAULT_BASE_URL = "https://api.wechatapilabs.com"


class WeChatAPIError(Exception):
    """接口返回非 0 的 code 或 HTTP 错误时抛出。"""

    def __init__(self, message: str, code: Optional[int] = None, request_id: Optional[str] = None,
                 status: Optional[int] = None, retry_after: Optional[float] = None, data: Any = None):
        super().__init__(message)
        self.code = code
        self.request_id = request_id
        self.status = status
        self.retry_after = retry_after
        self.data = data

    def __str__(self) -> str:
        return f"[{self.code}] {self.args[0]} (request_id={self.request_id})"


def _clean(d: Dict[str, Any]) -> Dict[str, Any]:
    return {k: v for k, v in d.items() if v is not None}


class _Group:
    def __init__(self, c: "WeChatAPI"):
        self._c = c


class Account(_Group):
    def login_qrcode(self, type: str, callback_url: Optional[str] = None):
        return self._c.request("POST", "/v1/account/login_qrcode", _clean({"type": type, "callback_url": callback_url}))

    def status(self, account_id: str):
        return self._c.request("GET", "/v1/account/status", {"account_id": account_id})


class Message(_Group):
    def send_text(self, account_id: str, to: str, content: str, at: Optional[List[str]] = None):
        return self._c.request("POST", "/v1/message/send_text",
                               _clean({"account_id": account_id, "to": to, "content": content, "at": at}))

    def send_image(self, account_id: str, to: str, image_url: Optional[str] = None, image_base64: Optional[str] = None):
        if not (image_url or image_base64):
            raise ValueError("image_url 和 image_base64 必须填一个")
        return self._c.request("POST", "/v1/message/send_image", _clean(
            {"account_id": account_id, "to": to, "image_url": image_url, "image_base64": image_base64}))

    def send_file(self, account_id: str, to: str, file_url: str, file_name: str):
        return self._c.request("POST", "/v1/message/send_file",
                               {"account_id": account_id, "to": to, "file_url": file_url, "file_name": file_name})

    def send_link(self, account_id: str, to: str, title: str, url: str, desc: Optional[str] = None,
                  thumb_url: Optional[str] = None):
        return self._c.request("POST", "/v1/message/send_link", _clean(
            {"account_id": account_id, "to": to, "title": title, "url": url, "desc": desc, "thumb_url": thumb_url}))

    def revoke(self, account_id: str, msg_id: str):
        return self._c.request("POST", "/v1/message/revoke", {"account_id": account_id, "msg_id": msg_id})


class Contact(_Group):
    def friends(self, account_id: str, cursor: Optional[str] = None, limit: Optional[int] = None):
        return self._c.request("GET", "/v1/contact/friends",
                               _clean({"account_id": account_id, "cursor": cursor, "limit": limit}))

    def iter_friends(self, account_id: str, limit: int = 100) -> Iterator[Dict[str, Any]]:
        cursor = None
        while True:
            page = self.friends(account_id, cursor=cursor, limit=limit)
            for item in page.get("items") or []:
                yield item
            cursor = page.get("next_cursor")
            if not cursor:
                return

    def accept(self, account_id: str, ticket: str, remark: Optional[str] = None):
        return self._c.request("POST", "/v1/contact/accept",
                               _clean({"account_id": account_id, "ticket": ticket, "remark": remark}))

    def remark(self, account_id: str, wxid: str, remark: Optional[str] = None, tags: Optional[List[str]] = None):
        return self._c.request("POST", "/v1/contact/remark",
                               _clean({"account_id": account_id, "wxid": wxid, "remark": remark, "tags": tags}))


class Group(_Group):
    def create(self, account_id: str, members: List[str], name: Optional[str] = None):
        return self._c.request("POST", "/v1/group/create", _clean({"account_id": account_id, "members": members, "name": name}))

    def invite(self, account_id: str, group_id: str, members: List[str]):
        return self._c.request("POST", "/v1/group/invite", {"account_id": account_id, "group_id": group_id, "members": members})

    def remove(self, account_id: str, group_id: str, members: List[str]):
        return self._c.request("POST", "/v1/group/remove", {"account_id": account_id, "group_id": group_id, "members": members})

    def notice(self, account_id: str, group_id: str, content: str):
        return self._c.request("POST", "/v1/group/notice", {"account_id": account_id, "group_id": group_id, "content": content})

    def members(self, account_id: str, group_id: str):
        return self._c.request("GET", "/v1/group/members", {"account_id": account_id, "group_id": group_id})


class Moment(_Group):
    def post(self, account_id: str, content: Optional[str] = None, images: Optional[List[str]] = None,
             visible_tags: Optional[List[str]] = None):
        return self._c.request("POST", "/v1/moment/post", _clean(
            {"account_id": account_id, "content": content, "images": images, "visible_tags": visible_tags}))


class WeCom(_Group):
    def group_send(self, account_id: str, group_id: str, type: str, payload: Dict[str, Any],
                   at: Optional[List[str]] = None):
        return self._c.request("POST", "/v1/wecom/group/send", _clean(
            {"account_id": account_id, "group_id": group_id, "type": type, "payload": payload, "at": at}))

    def customers(self, account_id: str, cursor: Optional[str] = None, limit: Optional[int] = None):
        return self._c.request("GET", "/v1/wecom/customers",
                               _clean({"account_id": account_id, "cursor": cursor, "limit": limit}))




class WeChatAPI:
    """https://api.wechatapilabs.com 的客户端，方法返回响应里的 `data` 字段。"""

    def __init__(self, api_key: str, base_url: str = DEFAULT_BASE_URL, timeout: float = 10,
                 max_retries: int = 2, session: Optional[requests.Session] = None):
        if not api_key:
            raise ValueError("缺少 api_key")
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.max_retries = max_retries
        self.session = session or requests.Session()
        self.session.headers.update({"Authorization": f"Bearer {api_key}", "Accept": "application/json"})
        self.account = Account(self)
        self.message = Message(self)
        self.contact = Contact(self)
        self.group = Group(self)
        self.moment = Moment(self)
        self.wecom = WeCom(self)

    def request(self, method: str, path: str, params: Optional[Dict[str, Any]] = None) -> Any:
        url = self.base_url + path
        params = params or {}
        attempt = 0
        while True:
            if method == "GET":
                resp = self.session.get(url, params=params, timeout=self.timeout)
            else:
                resp = self.session.request(method, url, json=params, timeout=self.timeout)
            try:
                body = resp.json()
            except ValueError:
                body = None
            code = body.get("code") if isinstance(body, dict) else None
            if resp.ok and code == 0:
                return body.get("data")

            data = body.get("data") if isinstance(body, dict) else None
            retry_after = None
            if isinstance(data, dict) and data.get("retry_after") is not None:
                retry_after = float(data["retry_after"])
            elif resp.headers.get("Retry-After"):
                try:
                    retry_after = float(resp.headers["Retry-After"])
                except ValueError:
                    pass
            if (code == 45009 or resp.status_code >= 500) and attempt < self.max_retries:
                time.sleep(retry_after if retry_after is not None else 2 ** attempt)
                attempt += 1
                continue
            raise WeChatAPIError(
                (body or {}).get("message") or f"HTTP {resp.status_code}", code=code,
                request_id=(body or {}).get("request_id"), status=resp.status_code,
                retry_after=retry_after, data=data)
