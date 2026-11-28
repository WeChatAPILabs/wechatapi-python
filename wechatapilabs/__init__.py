"""WeChatAPI Labs 接口的 Python SDK。文档：https://wechatapilabs.com/zh/docs/"""
from .client import WeChatAPI, WeChatAPIError, DEFAULT_BASE_URL
from .webhook import verify_webhook

__all__ = ["WeChatAPI", "WeChatAPIError", "DEFAULT_BASE_URL", "verify_webhook"]
__version__ = "0.1.0"
