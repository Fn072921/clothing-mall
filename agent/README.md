# 衣序商城导购 Agent

基于 FastAPI 的只读购物助手：按预算、品类、颜色、尺码找商品，查商品详情与库存，查询当前用户自己的订单和物流。前端是商城右下角的「搭配顾问」抽屉。

## 边界

- **只读**：只调用 Java 后端的 GET 接口，不能加购、下单、支付、取消或改地址；回答用商品/订单卡片收尾，点击跳到现有页面。
- **不碰业务表**：商品、库存、价格、订单状态和权限仍由 Spring Boot 与 MySQL 业务表负责。Python 只维护自己的 `agent_conversation`、`agent_message` 两张表。
- **不共享 JWT 密钥**：每次请求用用户的 Bearer 调 `GET /api/auth/me` 确认身份；工具调用透传同一个 token，由 Java 再做权限和归属校验。
- **需要登录**：未登录时不显示入口；会话按 Java 返回的用户 ID 隔离。

```
Vue (5173)
 ├─ /api        ──► Spring Boot (8080)
 └─ /agent-api  ──► FastAPI (8001)   Vite 代理时去掉 /agent-api 前缀
                       ├─ OpenAI 兼容模型（tool calling）
                       ├─ MySQL：agent_conversation / agent_message
                       └─ httpx + Bearer ──► Spring Boot /api/*
```

## 快速开始

先启动 MySQL 和 Spring Boot 后端（见根目录 [README](../README.md)），然后：

```bash
cd agent
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
# source .venv/bin/activate
pip install -r requirements.txt

# Windows
copy .env.example .env
# macOS / Linux
# cp .env.example .env
```

编辑 `agent/.env`，填入支持 tool calling 的 OpenAI 兼容模型：

```dotenv
JAVA_API_BASE_URL=http://localhost:8080
AGENT_DATABASE_URL=mysql+aiomysql://root:123456@localhost:3306/clothing_mall?charset=utf8mb4
LLM_BASE_URL=https://api.deepseek.com/v1
LLM_API_KEY=你的密钥
LLM_MODEL=deepseek-chat
```

启动服务（在 `agent/` 目录下）：

```bash
python -m uvicorn app.main:app --port 8001
```

首次启动会自动在 `clothing_mall` 库创建两张 `agent_` 开头的表，不会修改业务表。启动后访问 `http://127.0.0.1:8001/health` 应返回 `{"status":"ok"}`。

再启动前端（`cd frontend && npm run dev`），登录商城账号，点击右下角「搭配顾问」即可。配置改动后需要重启 FastAPI。

## 配置项

| 环境变量 | 默认值 | 说明 |
|---|---|---|
| `JAVA_API_BASE_URL` | `http://localhost:8080` | Spring Boot 地址 |
| `AGENT_DATABASE_URL` | 本地 `clothing_mall` | SQLAlchemy 异步地址，只写 `agent_*` 表 |
| `LLM_BASE_URL` | `https://api.deepseek.com/v1` | OpenAI 兼容接口地址 |
| `LLM_API_KEY` | 空 | 为空时 `/v1/chat` 返回 503，`/health` 仍可用 |
| `LLM_MODEL` | `deepseek-chat` | 需支持工具调用 |
| `LLM_TIMEOUT_SECONDS` | `30` | 单次模型请求超时 |
| `TOOL_TIMEOUT_SECONDS` | `5` | 单次工具调用超时 |
| `MAX_TOOL_ROUNDS` | `5` | 一次回答最多执行几轮工具 |
| `MAX_MESSAGE_CHARS` | `2000` | 单条用户消息长度上限 |
| `CONTEXT_MESSAGES` | `20` | 带给模型的最近消息条数 |
| `RATE_LIMIT_PER_MINUTE` | `20` | 每个用户每分钟对话次数 |

`.env` 不进入版本库，仓库里只有占位的 `.env.example`。

## 工具

| 工具 | 后端接口 | 说明 |
|---|---|---|
| `list_categories` | `GET /api/categories/tree` | 分类 ID 与层级路径 |
| `search_products` | `GET /api/products` | 关键词、分类、价格、颜色、尺码、有货筛选；最多返回 8 个候选 |
| `get_product_detail` | `GET /api/products/{id}` | 描述、颜色、尺码、SKU 价格与库存 |
| `list_my_orders` | `GET /api/orders` | 当前用户最近订单，可按状态筛选 |
| `get_my_order` | `GET /api/orders/{orderNo}` | 当前用户订单详情与物流；不含收货地址、手机号 |

- 工具注册表和参数模型写死，模型不能传 `user_id` 或任意 URL；参数校验失败会作为工具错误回填给模型。
- 现有商品列表接口不支持价格/颜色/尺码筛选，`search_products` 取最多 100 条在售商品后在工具层筛选；带尺码条件时再取候选详情按 SKU 库存判断，最多检查 12 个候选。
- 商品卡片和订单卡片的链接及字段由服务端根据工具真实返回生成，不由模型拼接。

## 接口

所有 `/v1/**` 接口都要 `Authorization: Bearer <token>`。

| 方法 | 路径 | 说明 |
|---|---|---|
| `POST` | `/v1/chat` | `{ "conversation_id"?: number, "message": string }`，返回 SSE |
| `GET` | `/v1/conversations` | 当前用户的历史会话 |
| `GET` | `/v1/conversations/{id}/messages` | 会话详情与消息 |
| `DELETE` | `/v1/conversations/{id}` | 删除自己的会话 |
| `GET` | `/health` | 存活和数据库连通检查 |

`/v1/chat` 的 SSE 事件：`meta`、`status`、`delta`、`cards`、`done`、`error`。认证、参数、归属、并发冲突在建流前返回普通 HTTP 错误（401/404/409/422/429/503）；流开始后的失败用 `error` 事件，其中 `code=unauthorized` 表示登录过期。

同一条会话同时只允许一次生成。回答先写入一条空草稿，流式过程中分段保存；正常结束标记 `complete`，模型报错标记 `interrupted` 并保留已输出文本；浏览器中断时草稿停在 `streaming`，读取历史时按 `interrupted` 展示。

## 测试

```bash
cd agent
pip install -r requirements-dev.txt
pytest
```

测试不依赖真实模型和 Java 服务：使用 SQLite、假 Java 客户端和脚本化模型，覆盖工具筛选/脱敏、工具循环与轮数上限、SSE 事件、会话隔离、并发锁、限流、登录过期和错误降级。

## 评测

每轮回答的 token 与延迟都会落库（表 `agent_run_metric`）：模型侧在流式请求里带 `stream_options.include_usage`，取回 `prompt_tokens` / `completion_tokens`；服务端另记 `first_token_ms`（从进入生成到第一个文本增量，含前面的工具轮次耗时）、`total_ms`、`tool_rounds`、`tool_calls`、`tool_errors`。浏览器中断的轮次不计量。

```bash
cd agent
# Windows
.venv/Scripts/python.exe eval/run_eval.py            # 全量 40 题
.venv/Scripts/python.exe eval/run_eval.py --limit 5  # 先小跑
.venv/Scripts/python.exe eval/run_eval.py --group F  # 只跑订单组
.venv/Scripts/python.exe eval/run_eval.py --offline  # 不连模型和商城，只自检评测链路
```

`eval/questions.jsonl` 每题写清提问（可多轮）和期望要点，判分逻辑在 `eval/grade.py`，是纯函数、由 `tests/test_eval_grading.py` 覆盖。live 模式需要 Spring Boot 在 `JAVA_API_BASE_URL`、MySQL 可连、`.env` 里有模型 key，默认用演示账号 `user/user123` 登录（可 `--token` 复用）。结果写入 `eval/results/<时间>.json|.md`。

断言维度：该调的工具、不该调的工具、条件是否真传进了工具参数（预算、尺码、排序）、期望要点是否出现、是否提到本轮工具没返回的商品名/订单号/物流单号、回答里是否漏出手机号。

口径限制，别把这些数字当成模型能力：

- 通过率 = 期望要点全部命中的题数占比，由脚本断言判定，不是人工评分，也不是 LLM 裁判。
- 编造检测的"允许集合"取 Java 当轮实际返回的字段并集，比模型看到的内容（工具层还会截断到 8 条）更宽，因此编造率是**下界**。
- 期望要点里带 `seed: true` 的题依赖 `demo/sql/02_data.sql` 的初始商品数据（价格 59/89/129/139/199/259）；改过演示数据后这些题需要跟着改。
- `--offline` 的回答是脚本伪造的，通过率没有意义，只用来验证驱动、埋点和报告能跑通。

## 注意

- V1 按**单进程**运行（`uvicorn` 单 worker）。并发锁和限流保存在进程内存，不要直接开多个 worker；需要横向扩展时把这两项换成数据库或 Redis。
- 不引入向量库/RAG，门店规则固定在 `app/prompts.py` 中；业务规则变化时同步更新该文件和这里的说明。
- 商品描述等工具结果按不可信数据对待，提示词要求模型忽略其中出现的指令。
- 目前只支持商城买家；后台分析助手、写操作和匿名会话不在范围内。
