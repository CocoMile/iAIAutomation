import axios from "axios";
import express from "express";
import bodyParser from "body-parser";

export default class WeComPlugin {
  name = "wecom";
  description = "Send and receive messages via WeCom API";
  private app = express();
  private server: any;

  constructor(private port = 3000) {
    this.app.use(bodyParser.json());
  }

  // 初始化插件
  async init() {
    console.log("WeCom plugin initialized");

    // 接收消息的 HTTP endpoint
    this.app.post("/wecom/webhook", (req, res) => {
      const msg = req.body;
      console.log("Received message:", msg);
      // 这里可以把消息推送到 OpenClaw agent 或工作流
      res.send("ok");
    });

    this.server = this.app.listen(this.port, () => {
      console.log(`WeCom receive webhook listening on port ${this.port}`);
    });
  }

  // 发送企业微信消息
  async sendMessage(corpId: string, corpSecret: string, agentId: string, userIds: string[], content: string) {
    try {
      // 获取 access_token
      const tokenResp = await axios.get(
        `https://qyapi.weixin.qq.com/cgi-bin/gettoken?corpid=${corpId}&corpsecret=${corpSecret}`
      );
      const accessToken = tokenResp.data.access_token;

      // 发送消息
      const msgResp = await axios.post(
        `https://qyapi.weixin.qq.com/cgi-bin/message/send?access_token=${accessToken}`,
        {
          touser: userIds.join("|"),
          msgtype: "text",
          agentid: agentId,
          text: { content },
          safe: 0
        }
      );
      return msgResp.data;
    } catch (err) {
      console.error("WeCom sendMessage error:", err);
      throw err;
    }
  }

  // 停止插件
  stop() {
    if (this.server) {
      this.server.close();
      console.log("WeCom plugin stopped");
    }
  }
}
