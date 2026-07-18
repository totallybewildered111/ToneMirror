# 语镜 ToneMirror

> 文本语用风险分析与表达优化系统
>
> **当前版本：0.2.0**（Phase 2 — LLM 集成）

## 项目简介

**语镜 (ToneMirror)** 是一个面向中文文本的语用风险分析与表达优化系统。它帮助用户在发送文字之前，发现其中可能引发误解、冲突或伤害的表达方式，并提供多种改写建议。

## 核心理念

> "帮助用户把真正想说的话，说得更准确、更少误伤。"

语镜 **不是**：
- 政治正确过滤器 -- 不会把你的观点"和谐"成无害的废话
- 敏感词屏蔽器 -- 不做简单的关键词黑名单
- 审查工具 -- 不限制你表达任何观点

语镜 **是**：
- 一个帮你看到"对方可能怎么理解"的镜子
- 一个区分"事实"和"推断"的分析器
- 一个保留你真实情绪和立场的表达优化器

## 功能列表

### 11 大风险维度分析

| 风险类型 | 说明 |
|---------|------|
| 群体归因 (group_generalization) | 将个体行为归因于整个群体 |
| 身份归因 (identity_attribution) | 将负面特征归因于身份标签 |
| 人格攻击 (personality_attack) | 对他人人格的直接否定 |
| 无据意图推断 (unsupported_intent_inference) | 对他人意图的未经证实的推测 |
| 情绪升级 (emotional_escalation) | 表述逐步放大负面情绪 |
| 绝对化表述 (absolute_statement) | 使用"就是""都""永远"等绝对化词汇 |
| 行为-人格跳跃 (behavior_personality) | 从单次行为跳到人格评价 |
| 个体-群体混淆 (individual_group) | 个体问题上升为群体问题 |
| 事实-推断混淆 (fact_inference) | 将主观推断当作客观事实 |
| 解决方案-宣泄混淆 (solution_venting) | 用宣泄替代理性解决方案 |
| 封闭判断 (open_judgment) | 不留讨论余地的封闭式结论 |

### 3 种改写模式

| 模式 | 说明 |
|------|------|
| 保留情感 (preserve) | 最大程度保留原始情绪和语气 |
| 平衡改写 (balanced) | 在保留核心立场的同时降低风险 |
| 公开发布 (public) | 适合公开发布的最安全版本 |

### 其他功能

- **风险高亮**：在原文中高亮标注所有风险片段，用不同颜色对应风险等级
- **倾向分析雷达图**：7 维倾向分析可视化（事实-推断、行为-人格、个体-群体等）
- **冲突路径**：展示文本如何从客观事实一步步演变到潜在冲突
- **文本对比 (Text Diff)**：逐字对比原文与改写版本的差异
- **受众反应预测**：预测不同受众看到这段话后的可能反应
- **情绪分析**：识别文本中的主要情绪、次要情绪、强度和语气
- **推荐工具**：根据风险类型推荐对应的表达优化工具

### Phase 2 新增功能（v0.2.0）

- **真实 LLM API 集成**：支持任何 OpenAI 兼容 API（OpenAI、DeepSeek、通义千问、智谱等）
- **混合模式（Hybrid Mode）**：规则引擎 + LLM 双重分析，兼顾速度和深度
- **改写一致性审查**：LLM 改写后自动执行一致性审查，确保改写不偏离原意
- **自动降级（Auto-Fallback）**：LLM 不可用时自动回退到规则引擎，服务不会中断
- **Span 位置校验与自动修复**：检测并修复风险片段定位偏移，保证高亮显示准确
- **来源标记（Source Marking）**：每个风险项标注检测来源（`rule` / `llm` / `both`）

## 技术栈

### 后端
- **Python 3.12** -- 主要开发语言
- **FastAPI** -- 异步 Web 框架
- **Pydantic v2** -- 数据验证和序列化
- **SQLAlchemy 2.0** -- 异步 ORM
- **aiosqlite** -- 异步 SQLite 驱动
- **httpx** -- 异步 HTTP 客户端（用于调用 LLM API）

### 前端
- **Vue 3** -- 渐进式前端框架
- **TypeScript** -- 类型安全的 JavaScript
- **Vite** -- 快速开发构建工具
- **Pinia** -- 状态管理
- **Element Plus** -- UI 组件库
- **ECharts** -- 数据可视化（雷达图等）
- **diff** -- 文本差异对比

## 项目结构

```
ToneMirror/
├── backend/
│   ├── app/
│   │   ├── api/                    # API 路由层
│   │   │   ├── __init__.py
│   │   │   ├── router.py           # 路由聚合
│   │   │   ├── analyze.py          # 分析接口
│   │   │   ├── rewrite.py          # 改写接口
│   │   │   ├── compare.py          # 文本对比接口
│   │   │   └── health.py           # 健康检查
│   │   ├── database/               # 数据库层
│   │   │   ├── __init__.py
│   │   │   ├── base.py             # SQLAlchemy 基类
│   │   │   ├── models.py           # 数据模型
│   │   │   └── session.py          # 数据库会话管理
│   │   ├── prompts/                # LLM 提示词模板
│   │   │   ├── __init__.py
│   │   │   ├── analysis_prompt.py
│   │   │   ├── rewrite_prompt.py
│   │   │   └── review_prompt.py
│   │   ├── rules/                  # 规则引擎数据文件
│   │   │   ├── identity_terms.json # 身份标签词库
│   │   │   ├── insult_terms.json   # 攻击性词库
│   │   │   ├── absolute_terms.json # 绝对化词库
│   │   │   ├── inference_terms.json# 推断性词库
│   │   │   └── patterns.json       # 组合模式规则
│   │   ├── schemas/                # Pydantic 数据模型
│   │   │   ├── __init__.py
│   │   │   ├── common.py           # 通用模型和枚举
│   │   │   ├── analyze.py          # 分析请求/响应模型
│   │   │   ├── rewrite.py          # 改写请求/响应模型
│   │   │   └── compare.py          # 对比请求/响应模型
│   │   ├── services/               # 业务逻辑层
│   │   │   ├── __init__.py
│   │   │   ├── analysis_service.py # 分析服务
│   │   │   ├── rewrite_service.py  # 改写服务
│   │   │   ├── comparison_service.py# 对比服务
│   │   │   ├── mock_service.py     # Mock 数据服务
│   │   │   ├── rule_service.py     # 规则引擎服务
│   │   │   └── llm_service.py      # LLM 调用服务
│   │   ├── utils/                  # 工具函数
│   │   │   ├── __init__.py
│   │   │   ├── text_utils.py
│   │   │   ├── privacy_utils.py    # 隐私保护工具
│   │   │   └── json_utils.py
│   │   ├── __init__.py
│   │   ├── config.py               # 配置管理
│   │   ├── logging_config.py       # 日志配置
│   │   └── main.py                 # FastAPI 应用入口
│   ├── .env.example                # 后端环境变量模板
│   ├── requirements.txt            # Python 依赖
│   └── run_backend.ps1             # 后端启动脚本
├── frontend/
│   ├── src/
│   │   ├── api/                    # API 客户端
│   │   │   └── client.ts
│   │   ├── components/             # Vue 组件
│   │   │   ├── TextInputPanel.vue  # 文本输入面板
│   │   │   ├── SceneSelector.vue   # 场景选择器
│   │   │   ├── RiskSummary.vue     # 风险摘要
│   │   │   ├── HighlightedText.vue # 风险高亮文本
│   │   │   ├── RiskItemList.vue    # 风险项列表
│   │   │   ├── TendencyChart.vue   # 倾向分析雷达图
│   │   │   ├── EmotionPanel.vue    # 情绪分析面板
│   │   │   ├── AudienceReactions.vue# 受众反应
│   │   │   ├── ConflictPath.vue    # 冲突路径
│   │   │   ├── RewriteTabs.vue     # 改写选项卡
│   │   │   └── TextDiff.vue        # 文本对比
│   │   ├── router/                 # 路由配置
│   │   │   └── index.ts
│   │   ├── stores/                 # Pinia 状态管理
│   │   │   └── analysis.ts
│   │   ├── styles/                 # 全局样式
│   │   │   ├── variables.css
│   │   │   └── global.css
│   │   ├── types/                  # TypeScript 类型定义
│   │   │   └── analysis.ts
│   │   ├── views/                  # 页面视图
│   │   │   ├── HomeView.vue       # 首页
│   │   │   ├── AnalysisView.vue   # 分析页
│   │   │   └── AboutView.vue      # 关于页
│   │   ├── App.vue
│   │   └── main.ts
│   ├── .env.example                # 前端环境变量模板
│   ├── env.d.ts
│   ├── index.html
│   ├── package.json
│   ├── tsconfig.json
│   ├── vite.config.ts
│   └── run_frontend.ps1            # 前端启动脚本
├── docs/
│   ├── architecture.md             # 架构文档
│   ├── api.md                      # API 文档
│   └── privacy.md                  # 隐私政策
├── run_all.ps1                     # 一键启动脚本
└── README.md                       # 项目说明
```

## Windows 安装步骤

### 前置要求

- **Python 3.12+**：从 https://www.python.org/downloads/ 下载安装，安装时勾选 "Add Python to PATH"
- **Node.js 18+**：从 https://nodejs.org/ 下载安装 LTS 版本
- **Git**：从 https://git-scm.com/ 下载安装

### 克隆项目

```powershell
git clone <项目仓库地址>
cd ToneMirror
```

## 后端启动方法

```powershell
# 进入后端目录
cd backend

# 创建虚拟环境（首次运行）
python -m venv venv

# 激活虚拟环境
.\venv\Scripts\Activate.ps1

# 安装依赖
pip install -r requirements.txt

# 复制环境配置（首次运行）
Copy-Item .env.example .env

# 启动后端服务
uvicorn app.main:app --reload --port 8000
```

后端启动后访问 http://localhost:8000/docs 查看 API 文档。

## 前端启动方法

```powershell
# 进入前端目录（新开一个 PowerShell 窗口）
cd frontend

# 安装依赖（首次运行）
npm install

# 复制环境配置（首次运行）
Copy-Item .env.example .env

# 启动前端开发服务器
npm run dev
```

前端启动后访问 http://localhost:5173 打开应用。

## 一键启动

如果不想分别启动前后端，可以使用一键启动脚本：

```powershell
# 在项目根目录执行
.\run_all.ps1
```

该脚本会自动完成以下操作：
1. 检查 Python 和 Node.js 是否已安装
2. 检查并创建后端虚拟环境
3. 安装后端和前端依赖（如未安装）
4. 复制 `.env` 配置文件（如不存在）
5. 在新的 PowerShell 窗口中启动后端和前端服务
6. 打印访问地址

> **注意**：首次运行 PowerShell 脚本时，可能需要调整执行策略：
> ```powershell
> Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
> ```

## 运行模式

语镜支持三种运行模式，通过 `APP_MODE` 环境变量切换：

| 模式 | 环境变量 | 说明 | 是否需要 API Key |
|------|---------|------|-----------------|
| Mock 模式 | `APP_MODE=mock` | 默认模式，使用预定义示例数据，无需任何 API 配置 | 否 |
| LLM 模式 | `APP_MODE=llm` | 纯 LLM 驱动，所有分析和改写由大语言模型完成 | 是 |
| 混合模式 | `APP_MODE=hybrid` | 规则引擎 + LLM 协同工作（**推荐**） | 是 |

### Mock 模式（默认）

默认运行在 Mock 模式（`APP_MODE=mock`），无需配置任何 LLM API 即可完整体验所有功能。

#### 内置示例用例

Mock 模式包含 **4 个精心设计的示例用例**，涵盖不同风险等级和场景：

| 用例 | 文本前缀 | 风险等级 | 主要风险类型 |
|------|---------|---------|------------|
| 案例 1 | "这些外地人就是没素质..." | 高 (68) | 群体归因、人格攻击 |
| 案例 2 | "这么简单的东西你都做不好..." | 高 (62) | 能力否定、情绪升级 |
| 案例 3 | "他三个小时不回消息..." | 中 (42) | 意图推断、情绪升级 |
| 案例 4 | "这个视频为了流量..." | 低 (18) | 动机推断（合理批评） |

在前端输入框中输入以上文本前缀，即可获得完整的分析结果和改写建议。

对于未匹配示例用例的任意文本，Mock 模式会返回通用的中等风险分析结果。

### LLM 模式

设置 `APP_MODE=llm` 并配置 `LLM_BASE_URL`、`LLM_API_KEY`、`LLM_MODEL` 后，所有分析和改写将完全由大语言模型驱动。

### 混合模式（推荐）

设置 `APP_MODE=hybrid` 后，系统会先使用规则引擎快速识别已知风险模式，再由 LLM 进行深层语义分析和改写，兼顾速度与准确性。混合模式的特点：

- 规则引擎先跑，快速捕获已知模式
- LLM 补充语义理解，发现规则难以覆盖的隐性风险
- 改写结果标注来源（`rule` / `llm` / `both`）
- 改写后自动执行一致性审查

### 自动降级（Auto-Fallback）

当 `APP_MODE` 设置为 `llm` 或 `hybrid`，但 `LLM_API_KEY` 未配置或无效时，应用会自动进入 **降级模式（fallback）**，回退到纯规则引擎运行，不会中断服务。启动日志会输出降级提示。

## 环境变量配置

所有后端配置均通过 `backend/.env` 文件管理。

### 配置步骤

```powershell
cd backend
Copy-Item .env.example .env
notepad .env
```

### 完整环境变量说明

| 变量名 | 默认值 | 说明 |
|--------|--------|------|
| `APP_MODE` | `mock` | 运行模式：`mock` / `llm` / `hybrid` |
| `LLM_BASE_URL` | `https://api.openai.com/v1` | LLM API 基础地址（OpenAI 兼容格式） |
| `LLM_API_KEY` | _(空)_ | LLM API 密钥，未设置时自动降级 |
| `LLM_MODEL` | `gpt-4o` | 使用的模型名称 |
| `LLM_TIMEOUT` | `60` | LLM 请求超时时间（秒） |
| `LLM_API_STYLE` | `chat_completions` | API 调用风格，见下方说明 |
| `LOG_LEVEL` | `INFO` | 日志级别：`DEBUG` / `INFO` / `WARNING` / `ERROR` |
| `DATABASE_URL` | `sqlite+aiosqlite:///./tonemirror.db` | 数据库连接字符串 |

### API 调用风格（LLM_API_STYLE）

`LLM_API_STYLE` 控制后端如何调用 LLM API，支持两种风格：

| 风格 | 说明 | 适用场景 |
|------|------|---------|
| `chat_completions` | **默认**，标准 Chat Completions 格式（`POST /v1/chat/completions`） | 绝大多数 OpenAI 兼容服务（DeepSeek、通义千问、智谱等） |
| `responses` | OpenAI Responses API 格式（`POST /v1/responses`） | 使用新版 OpenAI Responses API 的服务 |

大部分情况下无需修改此选项，保持默认的 `chat_completions` 即可。

### 支持的 LLM 服务

任何兼容 OpenAI Chat Completions API 格式的服务均可使用：

| 服务商 | LLM_BASE_URL | LLM_MODEL 示例 |
|--------|-------------|----------------|
| OpenAI | `https://api.openai.com/v1` | `gpt-4o` |
| DeepSeek | `https://api.deepseek.com/v1` | `deepseek-chat` |
| 通义千问 | `https://dashscope.aliyuncs.com/compatible-mode/v1` | `qwen-plus` |
| 智谱 AI | `https://open.bigmodel.cn/api/paas/v4` | `glm-4` |

## API 说明

所有 API 接口均以 `/api` 为前缀。详细文档见 [docs/api.md](docs/api.md)。

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/health` | 健康检查，返回服务状态和运行模式 |
| POST | `/api/analyze` | 语用风险分析，返回完整分析结果 |
| POST | `/api/rewrite` | 三种模式的文本改写 |
| POST | `/api/transform` | 对指定文本片段应用单一优化工具 |
| POST | `/api/compare` | 原文与改写的逐字差异对比 |

启动后端后，访问 http://localhost:8000/docs 可查看交互式 API 文档（Swagger UI）。

## 测试方法

项目目前包含 **51 个测试用例**，覆盖规则引擎、LLM 客户端、Span 校验、风险评分等核心模块。

```powershell
# 进入后端目录并激活虚拟环境
cd backend
.\venv\Scripts\Activate.ps1

# 运行全部测试
pytest

# 运行测试并显示详细信息
pytest -v

# 运行特定测试文件
pytest tests/test_analyze.py -v
```

### 测试覆盖范围

| 测试模块 | 说明 |
|---------|------|
| 规则引擎测试 | 身份标签、攻击性词汇、绝对化表述等规则匹配 |
| 分析/改写/对比接口测试 | API 端点的请求验证和响应格式 |
| LLM 客户端测试 | 使用 Mock Transport 测试 LLM 调用、超时、重试和降级逻辑 |
| Span 位置校验测试 | 验证风险片段定位准确性及自动修复逻辑 |
| 风险评分计算测试 | 风险分数加权计算、归一化和边界条件 |

## 隐私说明

语镜在设计上优先考虑用户隐私：

- **不存储用户文本**：默认配置下不保存用户提交的原文
- **不记录完整文本**：日志中仅记录文本哈希前缀和长度等元数据，不记录文本内容
- **不用于训练**：用户输入的文本不会被用于任何模型训练
- **本地运行**：Mock 模式下所有分析在本地完成，文本不会发送到任何外部服务
- **API 密钥安全**：API 密钥仅存储在服务端环境变量中，不会被记录到日志或暴露给前端
- **健康端点脱敏**：`/api/health` 端点返回的运行状态会遮蔽敏感配置信息（如 API Key 仅显示是否已配置，不显示具体值）

详细隐私政策见 [docs/privacy.md](docs/privacy.md)。

## 已知限制

当前为 Phase 2（v0.2.0）版本，以下限制仍然存在：

- **中文支持**：目前仅支持中文文本分析，英文和其他语言暂不支持
- **规则覆盖**：规则引擎的词库和模式有限，可能存在漏检或误报
- **Mock 改写质量**：Mock 模式下的改写为预定义模板，无法处理任意文本的精确改写
- **LLM 依赖**：LLM/混合模式下的分析质量取决于所选模型的能力和上下文窗口大小
- **场景理解**：对复杂上下文（如讽刺、反语、多层嵌套）的理解能力有限
- **LLM 延迟**：LLM 模式下分析耗时受网络和模型响应速度影响，长文本可能需要数秒
- **Span 修复范围**：自动修复仅处理简单的偏移问题，极端情况下仍可能出现高亮不准
- **无用户系统**：当前版本没有用户认证，分析记录保存在本地 SQLite 中
- **单用户设计**：不支持多人协作或团队使用

## 后续规划

- **用户认证系统**：支持注册、登录，保存个人分析历史
- **浏览器插件**：在微博、微信网页版、知乎等平台直接分析文本
- **向量数据库**：存储历史分析结果，支持相似案例检索
- **本地模型支持**：集成 Ollama 等本地 LLM 方案，实现完全离线的智能分析
- **Word/PDF 解析**：支持上传 Word 和 PDF 文档进行批量分析
- **多语言支持**：扩展到英文和其他语言的语用分析
- **团队协作**：支持团队共享分析结果和改写建议
- **自定义规则**：允许用户添加自己的风险规则和词库
- **分析历史统计**：长期使用数据分析，展示用户的表达习惯变化趋势

## 许可证

本项目仅供学习和研究使用。
