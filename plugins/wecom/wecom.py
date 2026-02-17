# wecom.py
from flask import Flask, request
from wechatpy.enterprise.crypto import WeChatCrypto
import threading
import subprocess
import xml.etree.ElementTree as ET
import requests
import time

# ----------------------------
# 企业微信配置
# ----------------------------
CORP_ID = "ww96f46de003470f85"
TOKEN = "iu8UduTM8OVy9vFnLEmVXBPybsUW"
ENCODING_AES_KEY = "MFft3z1sGzKvoCsOAiaPxvYy31eBNQ4lXL5xZkG8GId"
AGENT_ID = 1000002   # 企业微信自建应用 ID

# 企业微信 API 访问令牌（异步发送消息需要）
CORP_SECRET = "eFiwq6tOvmzkBRguuGWBbtkoTPrrMsqMwSOb0Ay4-lk"  # 企业微信应用的 secret
CORP_ACCESS_TOKEN_URL = f"https://qyapi.weixin.qq.com/cgi-bin/gettoken?corpid={CORP_ID}&corpsecret={CORP_SECRET}"

# OpenClaw Agent 配置
AGENT_NAME = "main"

# ----------------------------
# CLI 推送函数（替代 HTTP）
# ----------------------------
def push_to_openclaw(msg_text: str) -> str:
    """调用 OpenClaw CLI 并返回 AI 回复文本"""
    try:
        result = subprocess.run(
            [
                "openclaw",
                "agent",
                "--agent", AGENT_NAME,
                "--message", msg_text
            ],
            capture_output=True,
            text=True,
            check=True
        )
        print("OpenClaw 推送成功:", result.stdout.strip())
        return result.stdout.strip()
    except subprocess.CalledProcessError as e:
        print("推送到 OpenClaw 失败:")
        print("stdout:", e.stdout)
        print("stderr:", e.stderr)
        return "AI 回复失败"
    except Exception as e:
        print("推送异常:", e)
        return "AI 回复失败"

def push_async(msg_text: str, from_user: str, to_user: str):
    """后台线程调用 OpenClaw 并发送 AI 回复给企业微信"""
    def worker():
        ai_reply = push_to_openclaw(msg_text)
        send_wechat_msg_async(from_user, ai_reply)
    threading.Thread(target=worker, daemon=True).start()

# ----------------------------
# 企业微信异步消息发送
# ----------------------------
def get_access_token():
    try:
        resp = requests.get(CORP_ACCESS_TOKEN_URL, timeout=5)
        data = resp.json()
        if data.get("errcode") == 0:
            return data["access_token"]
        else:
            print("获取 access_token 失败:", data)
            return None
    except Exception as e:
        print("获取 access_token 异常:", e)
        return None

def send_wechat_msg_async(to_user: str, content: str):
    """异步发送消息给企业微信用户"""
    access_token = get_access_token()
    if not access_token:
        print("无法发送消息，access_token 获取失败")
        return

    url = f"https://qyapi.weixin.qq.com/cgi-bin/message/send?access_token={access_token}"
    payload = {
        "touser": to_user,
        "msgtype": "text",
        "agentid": AGENT_ID,
        "text": {"content": content},
        "safe": 0
    }

    def worker():
        try:
            resp = requests.post(url, json=payload, timeout=5)
            print("企业微信消息发送结果:", resp.json())
        except Exception as e:
            print("发送企业微信消息异常:", e)

    threading.Thread(target=worker, daemon=True).start()

# ----------------------------
# Flask 企业微信 Webhook
# ----------------------------
class WeComPlugin:
    def __init__(self, corp_id, token, encoding_aes_key, port=3000):
        self.corp_id = corp_id
        self.token = token
        self.encoding_aes_key = encoding_aes_key
        self.port = port

        self.crypto = WeChatCrypto(token, encoding_aes_key, corp_id)
        self.app = Flask("wecom_plugin")

        @self.app.route("/", methods=["GET"])
        def index():
            return "WeCom plugin running"

        @self.app.route("/wecom/webhook", methods=["GET", "POST"])
        def webhook():
            signature = request.args.get("msg_signature")
            timestamp = request.args.get("timestamp")
            nonce = request.args.get("nonce")

            if request.method == "GET":
                echo_str = request.args.get("echostr")
                try:
                    real_echo_str = self.crypto.check_signature(signature, timestamp, nonce, echo_str)
                    return real_echo_str
                except Exception as e:
                    print("URL 验证失败:", e)
                    return "Invalid", 403

            if request.method == "POST":
                try:
                    msg_xml = self.crypto.decrypt_message(request.data, signature, timestamp, nonce)
                    print("收到企业微信加密消息:", msg_xml)

                    root = ET.fromstring(msg_xml)
                    content_node = root.find("Content")
                    from_user = root.find("FromUserName").text
                    to_user = root.find("ToUserName").text

                    if content_node is not None:
                        content = content_node.text
                        # 异步推送给 OpenClaw 并回发微信
                        push_async(content, from_user, to_user)

                    # 立即返回 success 避免微信超时
                    return "success"
                except Exception as e:
                    print("POST 处理失败:", e)
                    return "fail", 500

    def run(self):
        print(f"WeCom plugin listening on port {self.port}")
        self.app.run(host="0.0.0.0", port=self.port)

# ----------------------------
# 启动
# ----------------------------
if __name__ == "__main__":
    plugin = WeComPlugin(CORP_ID, TOKEN, ENCODING_AES_KEY, port=3000)
    plugin.run()
