# ikuai 部署

iKuai 路由器统一管理平台的部署仓：Docker Compose 单机部署、分支侧 agent 模板、K8s Kustomize 清单。

组件（代码分别在各自仓库）：

| 组件 | 说明 | 端口 |
|------|------|------|
| ikuai-tools-service | 中心服务：HTTP API + Kitex AgentGateway + 指标 | 9997 / 9898 / 9100 |
| ikuai-frontend | Web 管理界面（nginx 静态 + API 反代） | 80 |
| ikuai-agent | 分支网络边缘代理（连接 AgentGateway） | — |
| Nacos（可选） | 服务注册发现 + 远程配置（oekit registry/nacos） | 8848 / 9848 |

## 部署顺序

```mermaid
flowchart LR
    A["1. 密钥/配置准备"] --> B["2. Nacos（可选）"]
    B --> C["3. 数据库/Redis"]
    C --> D["4. ikuai-tools-service"]
    D --> E["5. 健康检查 + 注册验证"]
    E --> F["6. ikuai-frontend"]
    F --> G["7. 生成配对令牌"]
    G --> H["8. ikuai-agent（边缘）"]
```

核心原则：**配置源（Nacos）→ 有状态依赖（DB/Redis）→ 中心服务 → 前端 → 边缘 agent**。

### 1. 密钥与配置准备（不启服务）

```bash
openssl rand -base64 32   # IKUAI_MASTER_KEY：路由器凭据加密密钥，丢失=凭据不可恢复
openssl rand -hex 32      # auth.api_key：server.mode=release 时必填，否则拒绝启动
cp .env.example .env      # 填入密钥；配置模板在 configs/server.yaml
```

### 2. Nacos（可选；用了 `nacos.data_id` 就必须先起）

```bash
docker run -d --name nacos -p 8848:8848 -p 9848:9848 \
  -e MODE=standalone nacos/nacos-server:v2.3.2
curl http://localhost:8848/nacos/v1/console/health/readiness   # OK
```

在 Nacos 发布远程配置（dataId 对上 `nacos.data_id`）。**顺序硬约束**：配了
`data_id` 时服务启动会拉取合并远程配置，拉不到就中止启动；只有 `nacos.addr`
没有 `data_id` 是软依赖（注册失败仅告警）。gRPC 端口是 `8848+1000=9848`，需一并放行。

### 3. 数据与缓存

- SQLite 开箱即用（数据落 `/app/data`）；多副本/HA 切 `database.driver` 到 MySQL/PostgreSQL（先建库）。
- Redis 可选（`redis.enabled`），起不来不影响启动（降级告警继续跑）。

### 4. ikuai-tools-service

```bash
docker compose up -d ikuai-tools-service
```

### 5. 启动后验证（不要跳过）

```bash
curl http://127.0.0.1:9997/health                    # status:ok；nacos 异常会是 degraded（不摘流）
curl http://127.0.0.1:9997/api/v1/auth/status        # auth_enabled 应为 true
curl "http://localhost:8848/nacos/v1/ns/service/list?pageNo=1&pageSize=10"
# 启用 Nacos 时应看到 ikuai-tools-service 与 ikuai-agent-gateway
```

### 6. ikuai-frontend

```bash
docker compose up -d ikuai-frontend   # compose 已配 depends_on: service 健康后起
```

浏览器打开 `http://<host>:8080`，用 api_key 登录。

### 7. 生成 agent 配对令牌

Web UI「跨网络 Agents → 生成注册令牌」（或 `POST /api/v1/agents/enrollment-tokens`）。
令牌一次性，必须先起中心服务。

### 8. ikuai-agent（每台分支主机）

```bash
cp deploy/agent/agent.yaml.example deploy/agent/agent.yaml
# 填 server_addr（或 nacos.addr + 发现）、enrollment_token、本地路由器凭据
docker compose --profile with-agent up -d   # 侧车联调
# 或 systemd：deploy/agent/ikuai-agent.service
```

日志出现配对成功 / `nacos service discovery enabled` 即接入完成。agent 自带重连与
离线缓冲，晚起不丢数据（首次配对除外）。

## 多环境

- **Docker Compose**：`.env`（镜像 tag、端口、密钥）+ `configs/server.yaml`。
- **K8s（`deploy/k8s/`）**：namespace → secret（`ikuai-secrets`：master-key、api-key、可选 `nacos-*`）
  → configmap → server → frontend → ingress；探针已接 `/ready`、`/health`，
  Nacos 注册异常只报 degraded 不摘流。镜像 tag 在各 deployment 中固定。
- **配置覆盖**：所有配置项均可用环境变量覆盖（env 优先于文件），如 `NACOS_ADDR`、
  `IKUAI_MASTER_KEY`、`AGENT_SERVER_ADDR`、`IKUAI_ROUTER_BASE_URL`。

## 快速检查清单

1. `IKUAI_MASTER_KEY` 已设置且已备份
2. release 模式下 `auth.api_key` 非空
3. `data_id` 模式下 Nacos 先于服务启动
4. `/health` 全绿、`auth_enabled:true`
5. Nacos 服务列表有两项（如启用）
6. agent 日志出现配对成功

一句话版本：**先密钥、再 Nacos、再数据，然后服务（验证）、前端，最后拿着令牌发 agent。**
