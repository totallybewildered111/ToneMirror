# 语镜 ToneMirror

> 文本语用风险分析与表达优化系统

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

## Mock 模式说明

语镜默认运行在 **Mock 模式**（`APP_MODE=mock`），无需配置任何 LLM API 即可完整体验所有功能。

### 内置示例用例

Mock 模式包含 **4 个精心设计的示例用例**，涵盖不同风险等级和场景：

| 用例 | 文本前缀 | 风险等级 | 主要风险类型 |
|------|---------|---------|------------|
| 案例 1 | "这些外地人就是没素质..." | 高 (68) | 群体归因、人格攻击 |
| 案例 2 | "这么简单的东西你都做不好..." | 高 (62) | 能力否定、情绪升级 |
| 案例 3 | "他三个小时不回消息..." | 中 (42) | 意图推断、情绪升级 |
| 案例 4 | "这个视频为了流量..." | 低 (18) | 动机推断（合理批评） |

在前端输入框中输入以上文本前缀，即可获得完整的分析结果和改写建议。

### 其他文本

对于未匹配示例用例的任意文本，Mock 模式会返回通用的中等风险分析结果。

## LLM 模式配置

如需使用真实的大语言模型进行分析，需要切换到 LLM 模式：

1. 编辑 `backend/.env` 文件
2. 修改以下配置：

```env
APP_MODE=llm

# 支持任何 OpenAI 兼容的 API（如 OpenAI、DeepSeek、通义千问、智谱等）
LLM_BASE_URL=https://api.openai.com/v1
LLM_API_KEY=sk-your-api-key-here
LLM_MODEL=gpt-4o
LLM_TIMEOUT=60
```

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

```powershell
# 进入后端目录并激活虚拟环境
cd backend
.\venv\Scripts\Activate.ps1

# 运行测试
pytest

# 运行测试并显示详细信息
pytest -v

# 运行特定测试文件
pytest tests/test_analyze.py -v
```

## 隐私说明

语镜在设计上优先考虑用户隐私：

- **不存储用户文本**：默认配置下不保存用户提交的原文
- **不记录完整文本**：日志中仅记录文本长度等元数据，不记录文本内容
- **不用于训练**：用户输入的文本不会被用于任何模型训练
- **本地运行**：Mock 模式下所有分析在本地完成，文本不会发送到任何外部服务

详细隐私政策见 [docs/privacy.md](docs/privacy.md)。

## 已知限制

当前为 MVP 版本，存在以下已知限制：

- **中文支持**：目前仅支持中文文本分析，英文和其他语言暂不支持
- **规则覆盖**：规则引擎的词库和模式有限，可能存在漏检或误报
- **Mock 改写质量**：Mock 模式下的改写为预定义模板，无法处理任意文本的精确改写
- **LLM 依赖**：LLM 模式下的分析质量取决于所选模型的能力
- **场景理解**：对复杂上下文（如讽刺、反语）的理解能力有限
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
