---
author: ai
ai_editable: true
summary: '从 Langfuse UI 点 Run experiment 经 Webhook 触发 Agent Server 的完整链路，含 host.docker.internal 白名单、签名回调与 fastapi 自定义路由配置。'
refs:
  pages:
    - 【实战】实验与回归测试
  raw:
    - path: raw/langfuse/17. 线上实验入口.md
      sha256: fc220569a12d192031f03e23d7156f3f23d9c0c39dc61d0db1d5f394e6d4e874
updated_by: ai
updated: 2026-12-16
---

前面几种实验都是从代码里启动的。如果想让不懂代码的人也能在 Langfuse 界面上点一下就发起一次 Agent 实验，就需要打通 UI 到 Agent Server 的链路。

![](https://picgo-1300696809.cos.ap-beijing.myqcloud.com/obsidian/1797388280571_20260918104615380.png)

## 1. 完整链路

![](https://picgo-1300696809.cos.ap-beijing.myqcloud.com/obsidian/1797388280563_langfuse-ui-experiment-webhook.svg)

关键点先说清楚：**Webhook 只负责触发**。Langfuse 不会替我们运行这个 Python Agent，也不会因为回调返回 `202` 就自动产生实验结果。真正干活的是 Agent Server，它收到通知后在后台跑 [[【实战】实验与回归测试]] 里那套 Benchmark。

## 2. Langfuse 对 Webhook 的要求

- Webhook 地址的端口号必须是 `80` 或 `443`。
- Webhook 的域名必须在白名单中。

难点在白名单。本地开发时 Langfuse 在容器里，Agent Server 在宿主机上；容器访问宿主机可以用特殊域名 `host.docker.internal`，所以必须把这个域名加进白名单：

1. 在 **Langfuse 工程**（不是 Agent Server 工程）的 `.env` 中加入：

   ```
   LANGFUSE_WEBHOOK_WHITELISTED_HOST=host.docker.internal
   ```

2. 覆盖 `docker-compose.yml` 文件，让环境变量注入容器。

3. 重启服务：

   ```
   docker compose up -d --no-deps --force-recreate langfuse-web langfuse-worker
   ```

4. 验证环境变量是否真的注入：

   ```
   docker compose exec langfuse-web printenv LANGFUSE_WEBHOOK_WHITELISTED_HOST
   docker compose exec langfuse-worker printenv LANGFUSE_WEBHOOK_WHITELISTED_HOST
   ```

## 3. 配置实验回调

1. 点击 `Run experiment`，选择 `via Webhook`，选一个数据集，点击 `Configure`。
2. 配置回调：
   - URL 填 `http://host.docker.internal/api/webhooks/langfuse/experiments`。
   - 启用 `Sign requests`。
   - 把生成的 `secret` 保存到 Agent Server 工程的环境变量中。

签名的作用是让 Agent Server 能验证请求确实来自 Langfuse；和 [[【实战】告警]] 里的 Webhook 签名校验是同一套思路。

## 4. 为 Agent Server 添加自定义地址

LangGraph 服务默认没有这个回调路由，需要挂一个 FastAPI 自定义路由：

1. 在 `langgraph.json` 中加入：

   ```json
   {
     "http": {
       "app": "ai_eval.app.main:app",
       "enable_custom_route_auth": false
     }
   }
   ```

2. 安装 `fastapi`：

   ```shell
   uv add fastapi
   # 此工程使用
   uv sync
   ```

3. 完成模块 `ai_eval.app.main`，在里面实现 `/api/webhooks/langfuse/experiments`：校验签名、返回 `202`，然后把真正跑 Benchmark 的任务放到后台执行。

配好之后，界面上点一下实验，Agent Server 就会收到通知并开始跑；结果仍然通过 SDK 上报回 Langfuse，在看板里查看。
