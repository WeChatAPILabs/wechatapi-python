import os

from wechatapilabs import WeChatAPI

client = WeChatAPI(os.environ["WECHATAPI_KEY"])
res = client.message.send_text(
    account_id=os.environ["ACCOUNT_ID"],  # 例如 acc_123
    to=os.environ["TO"],                   # 好友 ID，或以 @chatroom 结尾的群 ID
    content="来自 wechatapi-python 的测试消息",
)
print("已发送，msg_id =", res["msg_id"])
