# OpenClaw WeCom Plugin

This plugin allows OpenClaw agents to send and receive messages via WeCom (企业微信) API.

## Usage

```ts
import WeComPlugin from "./index";

const plugin = new WeComPlugin(3000); // 接收消息端口
await plugin.init();

// 发送消息
await plugin.sendMessage(
  process.env.WECOM_CORP_ID,
  process.env.WECOM_CORP_SECRET,
  process.env.WECOM_AGENT_ID,
  ["userid1"],
  "Hello from OpenClaw!"
);

// 停止插件
plugin.stop();
