# medical-agent

《天宫医疗-智能体》—— 聚焦医疗领域的 Agent 业务构建平台。

## 项目定位

围绕医疗场景构建多个智能体，最终目标包括：

1. 智慧问诊 Agent
2. 报告解读 Agent
3. 药物 Agent
4. 知识文档 Agent
5. 运营数据 Agent

> 目前已完成底层基础设施、领域数据模型、以及带「短期记忆 + 长期记忆」能力的通用监督 Agent（详见下文「已实现功能」）。

## 技术栈

| 层 | 技术 |
|---|---|
| Web 框架 | FastAPI + Uvicorn |
| Agent 编排 | LangGraph + LangChain（`create_agent`） |
| 聊天模型 | DeepSeek（`deepseek-chat`） |
| 向量模型 | 硅基流动 SiliconFlow（`BAAI/bge-m3`，1024 维） |
| 结构化数据库 | PostgreSQL（SQLAlchemy 2.0 异步） |
| 缓存 / 短期记忆 | Redis Stack（业务缓存 + LangGraph checkpointer） |
| 向量库 / 长期记忆 | Milvus（语义检索 + 长期记忆 Store） |
| 对象存储 | MinIO |
| 图数据库 | Neo4j（医学知识图谱） |
| 配置 | pydantic-settings（`.env`） |
| 日志 | loguru |

## 已实现功能

### 1. 基础设施编排

`docker-compose.yaml` 一键拉起全部中间件：

| 服务 | 端口 | 说明 |
|---|---|---|
| PostgreSQL | 5432 | 结构化数据（疾病/药品/患者/问诊等） |
| Redis Stack | 6380 / 8001 | 缓存 + 短期记忆 checkpoint；8001 为 RedisInsight |
| MinIO | 9000 / 9001 | 对象存储；9001 为控制台 |
| Milvus | 19530 / 9091 | 向量库；依赖 etcd + MinIO |
| Neo4j | 7474 / 7687 | 图数据库；7474 为 Web UI |

### 2. FastAPI 应用骨架

- 生命周期管理（`lifespan`）：启动时初始化 MinIO / Milvus / Neo4j，关闭时释放连接
- 健康检查：`GET /health`、`GET /health/deps`（依赖可用性探测）
- CORS 中间件、请求日志中间件、统一异常处理
- loguru 日志

### 3. 医疗领域数据模型（SQLAlchemy）

`src/modules/medical/model.py` 定义了核心医疗实体：

- 科室（Department）、疾病（Disease）、症状（Symptom）
- 疾病-症状关联（DiseaseSymptom）、疾病-药品关联（DiseaseDrug）
- 药品（Drug）、药品详情（DrugDetail，说明书 RAG 用）
- 患者档案（Patient）、问诊记录（Consultation）

### 4. 通用仓储层

`src/core/base_repository.py` 提供泛型 `BaseRepository`：

- 通用 CRUD（get_by_id / get_all / create / update / delete）
- 分页 + 多字段模糊搜索（`get_page`）

### 5. 认证基础设施

`src/utils/jwt_utils.py` + `src/core/deps.py`：

- JWT 编码 / 校验（HS256，30 分钟过期）
- OAuth2 Bearer 提取 token、`get_current_user` 依赖注入

### 6. 监督 Agent（核心）

`src/agents/supervisor_agent.py` —— 基于 `create_agent` 构建的通用医疗助手：

- **聊天模型**：DeepSeek `deepseek-chat`
- **短期记忆**：Redis checkpointer，按 `thread_id = 用户:会话` 隔离会话上下文
- **长期记忆**：Milvus Store，跨会话持久化用户信息（`save_memory` / `search_memory` 工具）
- **会话压缩**：`SummarizationMiddleware`（token / 消息数超阈值自动摘要）
- **向量化**：SiliconFlow `BAAI/bge-m3`（1024 维，与 Milvus 集合维度一致）

### 7. 医学知识图谱问答（遗留）

`QASystemOnMedicalKG/` —— 基于 Neo4j 的医疗问答实现：问题分类、问题解析、答案搜索、图谱构建。

## 目录结构

```
.
├── docker-compose.yaml        # 基础设施编排
├── alembic/                   # 数据库迁移
├── scripts/
│   ├── init_postgres.py       # 初始化 PostgreSQL 数据
│   └── init_neo4j.py          # 初始化 Neo4j 图谱
├── QASystemOnMedicalKG/       # 医学知识图谱问答（遗留）
├── src/
│   ├── main.py                # FastAPI 入口
│   ├── agents/                # Agent 层（监督 Agent + 记忆工具）
│   ├── core/                  # 配置/异常/日志/依赖注入/基础仓储与模型
│   ├── infra/                 # 基础设施客户端（DB/Redis/MinIO/Milvus/Neo4j）
│   ├── middlewares/           # 中间件（日志）
│   ├── modules/               # 业务模块（medical 数据模型）
│   └── utils/                 # 工具（JWT / 密码）
└── test/                      # 测试
```

## 快速开始

### 1. 创建环境

```sh
conda create -n medical python=3.13
conda activate medical
pip install -r requirements.txt
```

### 2. 启动基础设施

```sh
docker compose up -d
```

### 3. 配置环境变量

```sh
cp .env.example .env
```

编辑 `.env`，至少填入：

```ini
# 聊天模型（DeepSeek）
DEEPSEEK_API_KEY=sk-xxxx

# 向量模型（硅基流动 SiliconFlow）
SILICONFLOW_API_KEY=sk-xxxx
```

### 4. 启动应用

```sh
uvicorn src.main:app --port 8080 --reload
```

启动后验证：

- `http://localhost:8080/health` —— 应用存活
- `http://localhost:8080/health/deps` —— 各中间件依赖可用性

## 测试

```sh
pytest
```

- `test_agent_memory`：验证短期记忆（同一会话上下文保持）
- `test_agent_store`：验证长期记忆（跨会话检索用户病史/过敏史）

## 待实现（Roadmap）

- [ ] 智慧问诊 / 报告解读 / 药物 / 知识文档 / 运营数据 五大专项 Agent
- [ ] 用户模块与登录注册（`src/core/deps.py` 已预留 `User` 依赖）
- [ ] 疾病百科 / 药品说明书 RAG 接入
- [ ] NL2SQL 运营数据查询
