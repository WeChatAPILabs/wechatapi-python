"""回调服务示例：校验 X-Signature，5 秒内返回，在线程里处理业务。

pip install wechatapilabs flask
WECHATAPI_KEY=... WEBHOOK_SECRET=... python examples/flask_webhook.py
"""
import os
import threading

from flask import Flask, abort, request

from wechatapilabs import WeChatAPI, WeChatAPIError, verify_webhook

app = Flask(__name__)
client = WeChatAPI(os.environ["WECHATAPI_KEY"])
SECRET = os.environ["WEBHOOK_SECRET"]


def handle(evt):
    if evt.get("event") != "message.received":
        return
    d = evt["data"]
    if d.get("type") != "text":
        return
    if d.get("room_id") and not d.get("at_me"):
        return  # 群聊里只在被 @ 时回复
    try:
        client.message.send_text(evt["account_id"], d.get("room_id") or d["from"], f"你说的是：{d['content']}")
    except WeChatAPIError as e:
        app.logger.warning("发送失败：%s", e)


@app.post("/webhook")
def webhook():
    if not verify_webhook(request.get_data(), request.headers.get("X-Signature"), SECRET):
        abort(401)
    threading.Thread(target=handle, args=(request.get_json(),), daemon=True).start()
    return "ok"


if __name__ == "__main__":
    app.run(port=3000)
