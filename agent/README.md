# 衣序商城导购 Agent

基于 FastAPI 的只读购物助手：按预算、品类、颜色、尺码找商品，查商品详情与库存，查询当前用户自己的订单和物流，并检索人工整理的通用购物指南。前端是商城右下角的「搭配顾问」抽屉。工作流由 LangGraph 编排，指南向量索引使用本地嵌入和 Chroma。

## 边界

- **只读**：只调用 Java 后端的 GET 接口，不能加购、下单、支付、取消或改地址；回答用商品/订单卡片收尾，点击跳到现有页面。
- **不碰业务表**：商品、库存、价格、订单状态和权限仍由 Spring Boot 与 MySQL 业务表负责。Python 只维护自己的 `agent_*` 表。
- **不共享 JWT 密钥**：每次请求用用户的 Bearer 调 `GET /api/auth/me` 确认身份；工具调用透传同一个 token，由 Java 再做权限和归属校验。
- **需要登录**：未登录时不显示入口；会话按 Java 返回的用户 ID 隔离。
- **事实和指南分开**：店铺规则随代码加载并直接注入提示；购物指南才走向量检索；价格、库存、尺码、订单和物流只来自实时工具。订单和用户数据永不进入索引。

```
Vue (5173)
 ├─ /api        ──► Spring Boot (8080)
 └─ /agent-api  ──► FastAPI (8001)   Vite 代理时去掉 /agent-api 前缀
                       ├─ LangGraph：prepare → agent ⇄ tools → finalize
                       ├─ OpenAI 兼容模型（tool calling，流式输出）
                       ├─ MySQL：会话、消息、参考资料快照、运行指标
                       ├─ 本地嵌入 + Chroma：只读指南索引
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

构建指南索引（只需在有指南改动时重做）：

```bash
python -m app.rag.build
git status   # data/ 已被忽略，不会进入版本库
```

第一次构建会下载约 90 MB 的中文嵌入模型到 `data/models/`。网络访问 Hugging Face 不稳定时，先设置 `HF_ENDPOINT=https://hf-mirror.com` 再运行。服务启动只加载本地模型，不会在请求时下载。

启动服务（在 `agent/` 目录下）：

```bash
python -m uvicorn app.main:app --port 8001
# 用项目虚拟环境时（Windows）
.venv/Scripts/python.exe -m uvicorn app.main:app --port 8001
```

首次启动会自动在 `clothing_mall` 库创建 `agent_conversation`、`agent_message`、`agent_message_source` 和 `agent_run_metric`，不会修改业务表。启动后访问 `http://127.0.0.1:8001/health` 应返回 `{"status":"ok"}`。没有索引时服务仍能查商品、订单和回答店铺规则，只是不提供 `search_guides`。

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
| `EMBEDDING_MODEL` | `BAAI/bge-small-zh-v1.5` | 本地指南嵌入模型，必须与索引一致 |
| `EMBEDDING_DIMENSION` | `512` | 嵌入维度，必须与模型和索引一致 |
| `GUIDE_TOP_K` | `3` | 单次 `search_guides` 最多返回的片段数 |
| `GUIDE_MIN_SIMILARITY` | `0.5` | 低于阈值的片段不交给模型 |

`.env` 不进入版本库，仓库里只有占位的 `.env.example`。索引和模型位于 `data/indexes/`、`data/models/`，都不提交。更换嵌入模型、维度或升级 `fastembed` 后需要重建索引。

## 工具

| 工具 | 后端接口 | 说明 |
|---|---|---|
| `list_categories` | `GET /api/categories/tree` | 分类 ID 与层级路径 |
| `search_products` | `GET /api/products` | 关键词、分类、价格、颜色、尺码、有货筛选；最多返回 8 个候选 |
| `get_product_detail` | `GET /api/products/{id}` | 描述、颜色、尺码、SKU 价格与库存 |
| `list_my_orders` | `GET /api/orders` | 当前用户最近订单，可按状态筛选 |
| `get_my_order` | `GET /api/orders/{orderNo}` | 当前用户订单详情与物流；不含收货地址、手机号 |
| `search_guides` | 本地指南索引 | 仅在索引可用时注册；检索选码、面料、洗护、搭配等通用建议 |

- 工具注册表和参数模型写死，模型不能传 `user_id` 或任意 URL；参数校验失败会作为工具错误回填给模型。
- 现有商品列表接口不支持价格/颜色/尺码筛选，`search_products` 取最多 100 条在售商品后在工具层筛选；带尺码条件时再取候选详情按 SKU 库存判断，最多检查 12 个候选。
- 商品卡片和订单卡片的链接及字段由服务端根据工具真实返回生成，不由模型拼接。

## 工作流与知识

`app/workflow.py` 用 LangGraph 把一次回答固定为 `prepare → agent ⇄ tools → finalize`。检索是模型按需调用的工具，不在回答前强制检索；没有额外分类模型、多智能体和图检查点。MySQL 是会话唯一来源，图状态不跨请求保留。

- `knowledge/policies/`：店铺规则，启动时整篇加载到系统提示。文件无效时服务启动失败。改规则只需重启，不依赖索引。
- `knowledge/guides/`：人工维护的通用指南，向量化后由 `search_guides` 按需取片段。它不包含价格、库存、订单规则或未经确认的材质性能。
- 指南片段成功返回后，随最终回答保存在 `agent_message_source` 并在回答下显示为“本轮参考资料”。它表示这一轮确实把哪些片段交给了模型，不表示回答逐句引用了它们；流式回答发出后也无法再核验这一点。
- 指南索引离线构建。每次构建写新的版本目录，全部完成后才切换指针；运行中的服务继续读取启动时选中的目录，重启后才换新版本。指南文件或嵌入配置与 manifest 不一致时只禁用指南工具。
- 店铺规则直接注入，商品和订单不进入向量库：当前商品描述太短且没有可靠的更新信号，把描述或价格放进索引会让过期内容有进入回答的机会。

## 接口

所有 `/v1/**` 接口都要 `Authorization: Bearer <token>`。

| 方法 | 路径 | 说明 |
|---|---|---|
| `POST` | `/v1/chat` | `{ "conversation_id"?: number, "message": string }`，返回 SSE |
| `GET` | `/v1/conversations` | 当前用户的历史会话 |
| `GET` | `/v1/conversations/{id}/messages` | 会话详情与消息 |
| `DELETE` | `/v1/conversations/{id}` | 删除自己的会话 |
| `GET` | `/health` | 存活和数据库连通检查 |

`/v1/chat` 的 SSE 事件：`meta`、`status`、`delta`、`cards`、`sources`、`done`、`error`。`sources` 只在回答完成并保存成功后、`done` 之前出现；中断的回答不会留下资料记录。认证、参数、归属、并发冲突在建流前返回普通 HTTP 错误（401/404/409/422/429/503）；流开始后的失败用 `error` 事件，其中 `code=unauthorized` 表示登录过期。

同一条会话同时只允许一次生成。回答先写入一条空草稿，流式过程中分段保存；正常结束标记 `complete`，模型报错标记 `interrupted` 并保留已输出文本；浏览器中断时草稿停在 `streaming`，读取历史时按 `interrupted` 展示。

## 测试

```bash
cd agent
pip install -r requirements-dev.txt
pytest
pytest -q -m "not integration" --cov=app --cov-report=term-missing
```

测试不依赖真实模型、嵌入下载或 Java 服务：使用 SQLite、假 Java 客户端、假嵌入和脚本化模型，覆盖工具筛选/脱敏、工作流与轮数上限、指南工具、资料事务与删除、SSE 事件、会话隔离、并发锁、限流、登录过期和错误降级。`pytest -m "not integration"` 可跳过真实 Chroma 索引测试。

覆盖率 83%（1759 条语句 / 未覆盖 306），口径是**不含 2 个真实 Chroma 索引用例**。缺口一半压在 `app/rag/`（150 条未覆盖），其中 `build.py` 0% 是索引构建命令行入口、要真下嵌入模型，`retriever.py` 44% 未覆盖的那段也只有连真实 Chroma 才走得到；其余散在 `routes.py` 的异常分支和 `conversations.py` 的删除路径。

## 评测

每轮回答的 token 与延迟都会落库（表 `agent_run_metric`）：模型侧在流式请求里带 `stream_options.include_usage`，取回 `prompt_tokens` / `completion_tokens`；服务端另记 `first_token_ms`（从进入生成到第一个文本增量，含前面的工具轮次耗时）、`total_ms`、`tool_rounds`、`tool_calls`、`tool_errors`。浏览器中断的轮次不计量。

```bash
cd agent
# Windows
.venv/Scripts/python.exe eval/run_eval.py            # 全量 44 题
.venv/Scripts/python.exe eval/run_eval.py --limit 5  # 先小跑
.venv/Scripts/python.exe eval/run_eval.py --group F  # 只跑订单组
.venv/Scripts/python.exe eval/run_eval.py --group H  # 只跑指南组
.venv/Scripts/python.exe eval/run_eval.py --offline  # 不连模型和商城，只自检评测链路
```

`eval/questions.jsonl` 每题写清提问（可多轮）和期望要点，判分逻辑在 `eval/grade.py`，是纯函数、由 `tests/test_eval_grading.py` 覆盖。live 模式需要 Spring Boot 在 `JAVA_API_BASE_URL`、MySQL 可连、`.env` 里有模型 key，默认用演示账号 `user/user123` 登录（可 `--token` 复用）。H 组还会检查 `search_guides` 调用和本轮资料面板，因此需要先构建可用索引。结果写入 `eval/results/<时间>.json|.md`。

断言维度：该调的工具、不该调的工具、条件是否真传进了工具参数（预算、尺码、排序）、期望要点是否出现、是否提到本轮工具没返回的商品名/订单号/物流单号、回答里是否漏出手机号。

检索单独评测，不经过对话模型：

```bash
.venv/Scripts/python.exe eval/run_retrieval_eval.py --no-save
```

它用带预期章节的问题计算 hit@k 和 MRR，结果写入 `eval/results/retrieval-*.json`。这套题只衡量指南检索，不代表回答正确率；题目与指南都是同一批人编写的，分数不能外推到真实用户的问法。

口径限制，别把这些数字当成模型能力：

- 通过率 = 期望要点全部命中的题数占比，由脚本断言判定，不是人工评分，也不是 LLM 裁判。H 组只说明模型在该轮检索并展示了预期指南来源，不能证明每个结论都由对应片段支持。
- 编造检测的"允许集合"取 Java 当轮实际返回的字段并集，比模型看到的内容（工具层还会截断到 8 条）更宽，因此编造率是**下界**。
- 期望要点里带 `seed: true` 的题依赖 `demo/sql/02_data.sql` 的初始商品数据（价格 59/89/129/139/199/259）；改过演示数据后这些题需要跟着改。
- `--offline` 的回答是脚本伪造的，通过率没有意义，只用来验证驱动、埋点和报告能跑通。

### 跑分怎么复现

live 模式需要 Spring Boot 在 `JAVA_API_BASE_URL`、MySQL 可连、`.env` 里有模型 key。`eval/results/` 被 `.gitignore` 忽略，所以下面这些数字要在本地跑出来才能核对——题集与判分逻辑可以逐行读，命令就是上面那三条。

| 时间 | 结果 | 未过项 |
|---|---|---|
| 2026-12-25 | 37/44 | 判分器两处假阳 + D 组 3 题 + 1 题抖动 |
| 2026-12-25 | 40/44（连跑三遍） | D1 / D3 / D4 固定在 D 组，另有 1 题在 B4 / E1 / F5 之间换 |
| 2026-12-27 | 43/44 | 只剩 A8，且 A8 本身稳定抖动（见下） |

跑分随模型版本与网络抖动，**重复跑允许 ±1–2 题浮动**，本地能跑出同量级即可认为复现成功。

判分器在 2026-12-25 那一轮修掉两处**假阳**，修之前同一题集跑出来是 37/44：

- 中英文排版空格归一（`normalize_answer`）：模型写「T 恤」、词表写「T恤」不再算漏。归一是双向的，带空格的编造商品名照样被抓，接地判定反而更严。
- 用户自己在提问里写出的商品名不再算「编造」，与此前已修的订单号豁免同一原则。
- F5 的要点词表补了 `没法` 与 `订单的?详情页`：回答原话是"没法念出收货信息，你可以在订单详情页自己看"，原词表判它漏，属词表偏窄而非行为变好。

前两项各配 1 个回归用例（`tests/test_eval_grading.py`）。

D 组那 3 处**没有**靠放宽断言消掉，是 2026-12-27 改路由改掉的：收窄 `search_guides` 的工具描述、把系统提示词里"面料常识 / 场合搭配"这类会抢走商品属性题的措辞改成"与具体商品无关才用指南"，并让 `get_product_detail` 那条显式接住材质、版型、适合场合。D 组四题的题干、期望工具与阈值一字未动（当天只放宽过 F5 的要点词表，见上）。改完 `--group D` 从 1/4 变 4/4，代价是每题多一轮工具调用：token 均值 5191 → 7208，首字 P95 1673ms → 2467ms。全量重跑 43/44，H 组 4 题仍全过，说明指南检索没被改坏。

## 已知缺陷

| 现象 | 定位方法 | 根因 | 状态 |
|---|---|---|---|
| D1 / D3 / D4：问材质、面料类商品属性时拿不到预期要点 | 逐条读 `eval/results/*.json` 的 `cases[].tool_calls` 与回答原文，比对 `expect_any_tools`；三题的 `tool_calls` 里只有 `search_guides` | 工具描述过宽，商品属性题被路由到指南检索，`get_product_detail` 没被调用，材质事实进不了上下文 | 已修（2026-12-27）：收窄工具描述 + 系统提示词路由；`--group D` 1/4 → 4/4，全量 40/44 → 43/44 |
| A8「半身裙有几种颜色？」有时不调工具，直接反问"您问的是哪一款" | 该用例 `metrics.tool_rounds = 0`，回答是澄清问句；修复前后各跑两遍，都是 1 过 1 挂 | 系统提示词第 3 条"信息不足时先问一个最关键的问题"与 A8 期望的"直接按关键词检索"本来就有冲突，模型在两者之间摇摆 | 未修：属提示词规则相互覆盖，需要先定产品口径（同名多款该追问还是该列全），不是判分器问题 |


## 注意

- 按**单进程**运行（`uvicorn` 单 worker）。并发锁和限流保存在进程内存，Chroma 也是本机单进程读取，不要直接开多个 worker；需要横向扩展时先换掉这些组件。
- 指南改动后运行建库命令并重启服务，不要在服务运行时改活动索引目录。构建新版本可以和服务同时进行，但旧进程不会自动切到新版本。
- 店铺规则是随代码版本发布的权威说明；指南和商品描述等检索/工具内容按不可信数据对待，提示词要求模型只把指南当参考并忽略其中出现的指令。规则优先于指南，实时工具事实优先于两者。
- 目前只支持商城买家；后台分析助手、写操作、商品向量搜索和匿名会话不在范围内。
