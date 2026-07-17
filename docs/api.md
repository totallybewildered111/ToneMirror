# 语镜 ToneMirror -- API 接口文档

> 基础路径：`http://localhost:8000/api`
>
> 启动后端后访问 `http://localhost:8000/docs` 可使用交互式 Swagger UI。

---

## 1. 健康检查

### `GET /api/health`

返回服务运行状态。

**请求参数**：无

**响应示例**：

```json
{
  "status": "ok",
  "mode": "mock",
  "version": "0.1.0"
}
```

**响应字段**：

| 字段 | 类型 | 说明 |
|------|------|------|
| status | string | 服务状态，固定为 `"ok"` |
| mode | string | 运行模式，`"mock"` 或 `"llm"` |
| version | string | 服务版本号 |

---

## 2. 语用风险分析

### `POST /api/analyze`

对中文文本进行语用风险分析，返回风险项、情绪、倾向等多维度结果。

**请求体 (AnalysisRequest)**：

```json
{
  "text": "这些外地人就是没素质，在公共场所大声喧哗真是丢人",
  "scene": "public_post",
  "audience": "general_public",
  "relationship": "unfamiliar",
  "preserve_emotion": true,
  "preserve_style": true
}
```

**请求字段**：

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| text | string | 是 | -- | 待分析文本，2-3000 字符 |
| scene | enum | 否 | `"general"` | 场景，见下方枚举值 |
| audience | enum | 否 | `"unknown"` | 受众，见下方枚举值 |
| relationship | enum | 否 | `"unknown"` | 关系，见下方枚举值 |
| preserve_emotion | bool | 否 | `true` | 改写时是否保留原始情绪 |
| preserve_style | bool | 否 | `true` | 改写时是否保留表达风格 |

**scene 枚举值**：

| 值 | 中文说明 |
|----|---------|
| `private_chat` | 私聊 |
| `workplace` | 职场 |
| `public_post` | 公开发布 |
| `customer_service` | 客服 |
| `complaint` | 投诉 |
| `academic` | 学术 |
| `general` | 通用 |

**audience 枚举值**：

| 值 | 中文说明 |
|----|---------|
| `specific_person` | 特定个人 |
| `colleague` | 同事 |
| `manager` | 上级 |
| `subordinate` | 下属 |
| `friend` | 朋友 |
| `partner` | 伴侣 |
| `general_public` | 公众 |
| `unknown` | 未知 |

**relationship 枚举值**：

| 值 | 中文说明 |
|----|---------|
| `close` | 亲密 |
| `equal` | 平等 |
| `power_higher` | 对方权力更高 |
| `power_lower` | 对方权力更低 |
| `unfamiliar` | 不熟悉 |
| `unknown` | 未知 |

**响应体 (AnalysisResult)**：

```json
{
  "analysis_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "risk_level": "high",
  "risk_score": 68,
  "confidence": 0.85,
  "summary": "文本存在将个体行为归因于整个地域群体的倾向...",
  "core_intent": "表达对某些人在公共场所行为的不满",
  "core_facts": ["有人在场所有大声喧哗的行为"],
  "user_position": "对公共场所不文明行为感到不满的旁观者",
  "emotion": {
    "primary": "愤怒",
    "secondary": "厌恶",
    "intensity": 4,
    "tone": "指责性"
  },
  "tendencies": {
    "fact_inference": 85,
    "behavior_personality": 80,
    "individual_group": 90,
    "cooperation_conflict": 70,
    "specific_abstract": 75,
    "solution_venting": 85,
    "open_judgment": 80
  },
  "risk_items": [
    {
      "id": "...",
      "type": "group_generalization",
      "label": "群体归因",
      "span": "外地人就是没素质",
      "start": 2,
      "end": 11,
      "severity": 4,
      "confidence": 0.9,
      "explanation": "将「没素质」这一负面评价归因于「外地人」整个群体...",
      "possible_effect": "可能引发地域歧视争议...",
      "recommended_tools": ["identity_neutralize", "scope_limiter"]
    }
  ],
  "audience_reactions": [
    {
      "audience": "被评价的外地人群体",
      "reaction": "感到被歧视和冒犯，可能引发强烈反弹",
      "likelihood": "high"
    }
  ],
  "conflict_path": [
    "个体不文明行为 → 归因于地域身份 → 群体标签化 → 地域歧视争议"
  ],
  "recommended_tools": [
    {
      "tool": "identity_neutralize",
      "label": "身份中立化",
      "description": "移除或替换指向特定群体的身份标签，聚焦具体行为而非身份。"
    }
  ]
}
```

**响应字段说明**：

| 字段 | 类型 | 说明 |
|------|------|------|
| analysis_id | string | 分析记录唯一标识 (UUID) |
| risk_level | string | 风险等级：`"low"` / `"moderate"` / `"high"` / `"critical"` |
| risk_score | int | 风险分数，0-100 |
| confidence | float | 分析置信度，0.0-1.0 |
| summary | string | 分析摘要 |
| core_intent | string | 识别出的核心表达意图 |
| core_facts | string[] | 识别出的核心事实列表 |
| user_position | string | 说话者的立场定位 |
| emotion | object | 情绪分析结果 |
| emotion.primary | string | 主要情绪 |
| emotion.secondary | string | 次要情绪 |
| emotion.intensity | int | 情绪强度，1-5 |
| emotion.tone | string | 语气风格 |
| tendencies | object | 7 维倾向分析（每项 0-100） |
| tendencies.fact_inference | int | 事实-推断倾向（越高越偏向推断） |
| tendencies.behavior_personality | int | 行为-人格倾向（越高越偏向人格评价） |
| tendencies.individual_group | int | 个体-群体倾向（越高越偏向群体归因） |
| tendencies.cooperation_conflict | int | 合作-冲突倾向（越高越偏向冲突） |
| tendencies.specific_abstract | int | 具体-抽象倾向（越高越偏向抽象概括） |
| tendencies.solution_venting | int | 解决-宣泄倾向（越高越偏向情绪宣泄） |
| tendencies.open_judgment | int | 开放-封闭倾向（越高越偏向封闭判断） |
| risk_items | object[] | 风险项列表 |
| risk_items[].id | string | 风险项唯一标识 |
| risk_items[].type | string | 风险类型标识符 |
| risk_items[].label | string | 风险类型中文标签 |
| risk_items[].span | string | 风险文本片段 |
| risk_items[].start | int | 片段起始位置（字符索引） |
| risk_items[].end | int | 片段结束位置（字符索引） |
| risk_items[].severity | int | 严重程度，1-5 |
| risk_items[].confidence | float | 置信度，0.0-1.0 |
| risk_items[].explanation | string | 风险说明 |
| risk_items[].possible_effect | string | 可能产生的影响 |
| risk_items[].recommended_tools | string[] | 推荐的优化工具标识符 |
| audience_reactions | object[] | 受众反应预测 |
| audience_reactions[].audience | string | 受众群体 |
| audience_reactions[].reaction | string | 预期反应 |
| audience_reactions[].likelihood | string | 发生概率：`"high"` / `"medium"` / `"low"` |
| conflict_path | string[] | 冲突演变路径 |
| recommended_tools | object[] | 全局推荐工具列表 |
| recommended_tools[].tool | string | 工具标识符 |
| recommended_tools[].label | string | 工具中文名称 |
| recommended_tools[].description | string | 工具说明 |

---

## 3. 文本改写

### `POST /api/rewrite`

根据分析结果，同时生成三种改写模式的文本。

**请求体 (RewriteRequest)**：

```json
{
  "text": "这些外地人就是没素质",
  "analysis_result": { ... },
  "mode": "balanced"
}
```

**请求字段**：

| 字段 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| text | string | 是 | -- | 待改写的原始文本 |
| analysis_result | AnalysisResult | 是 | -- | 上一步分析返回的完整结果 |
| mode | string | 否 | `"balanced"` | 改写模式（当前固定返回三种） |

**响应体 (RewriteAllResult)**：

```json
{
  "rewrites": [
    {
      "mode": "preserve",
      "label": "保留情感",
      "text": "有些人真的太过分了",
      "changes": [
        {
          "original": "这些外地人就是没素质",
          "replacement": "有些人真的太过分了",
          "reason": "移除地域身份标签「外地人」，改为泛指「有些人」，保留愤怒情绪。"
        }
      ],
      "quality": {
        "semantic_preservation": 0.85,
        "stance_preservation": 0.9,
        "emotion_preservation": 0.9,
        "risk_reduction": 0.65,
        "naturalness": 0.9
      }
    },
    {
      "mode": "balanced",
      "label": "平衡改写",
      "text": "...",
      "changes": [...],
      "quality": {...}
    },
    {
      "mode": "public",
      "label": "公开发布",
      "text": "...",
      "changes": [...],
      "quality": {...}
    }
  ]
}
```

**响应字段说明**：

| 字段 | 类型 | 说明 |
|------|------|------|
| rewrites | object[] | 固定返回 3 个改写结果 |
| rewrites[].mode | string | 模式标识：`"preserve"` / `"balanced"` / `"public"` |
| rewrites[].label | string | 模式中文名称 |
| rewrites[].text | string | 改写后的文本 |
| rewrites[].changes | object[] | 变更列表 |
| rewrites[].changes[].original | string | 原文片段 |
| rewrites[].changes[].replacement | string | 替换后的文本 |
| rewrites[].changes[].reason | string | 修改原因说明 |
| rewrites[].quality | object | 改写质量评估 |
| rewrites[].quality.semantic_preservation | float | 语义保留度，0.0-1.0 |
| rewrites[].quality.stance_preservation | float | 立场保留度，0.0-1.0 |
| rewrites[].quality.emotion_preservation | float | 情绪保留度，0.0-1.0 |
| rewrites[].quality.risk_reduction | float | 风险降低度，0.0-1.0 |
| rewrites[].quality.naturalness | float | 自然度，0.0-1.0 |

---

## 4. 文本转换（单一工具）

### `POST /api/transform`

对文本中的指定片段应用单一优化工具。

**请求体 (TransformRequest)**：

```json
{
  "text": "这些外地人就是没素质",
  "tool": "identity_neutralize",
  "span": "外地人",
  "start": 2,
  "end": 5
}
```

**请求字段**：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| text | string | 是 | 完整文本 |
| tool | string | 是 | 工具标识符 |
| span | string | 是 | 要转换的文本片段 |
| start | int | 是 | 片段起始位置 |
| end | int | 是 | 片段结束位置 |

**可用工具列表**：

| 工具标识符 | 中文名称 | 说明 |
|-----------|---------|------|
| `identity_neutralize` | 身份中立化 | 移除或替换指向特定群体的身份标签 |
| `scope_limiter` | 范围限定 | 将评价范围从整个群体缩小到具体个体 |
| `subjective_expression` | 主观化表达 | 将客观断言转为个人感受表达 |
| `degree_softener` | 程度弱化 | 减弱评价的绝对化程度 |
| `fact_description` | 事实描述 | 转为对可观察事实的客观描述 |
| `behavior_focus` | 行为聚焦 | 将批评聚焦于具体行为而非人格 |
| `perspective_switch` | 视角切换 | 考虑对方可能的合理原因 |
| `evidence_qualifier` | 证据限定 | 为事实性判断添加证据依据 |

**响应体 (TransformResult)**：

```json
{
  "original_text": "这些外地人就是没素质",
  "transformed_text": "有些人人就是没素质",
  "tool": "identity_neutralize",
  "changes": [
    {
      "original": "外地人",
      "replacement": "有些人",
      "reason": "使用身份中立化移除身份标签。"
    }
  ]
}
```

---

## 5. 文本对比

### `POST /api/compare`

对原文和改写文本进行逐段差异对比。

**请求体 (CompareRequest)**：

```json
{
  "original": "这些外地人就是没素质",
  "rewritten": "有些人在公共场合的行为确实让人难以接受"
}
```

**请求字段**：

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| original | string | 是 | 原始文本 |
| rewritten | string | 是 | 改写后的文本 |

**响应体 (CompareResult)**：

```json
{
  "original": "这些外地人就是没素质",
  "rewritten": "有些人在公共场合的行为确实让人难以接受",
  "segments": [
    {
      "type": "delete",
      "text": "这些外地人就是没素质",
      "start": 0,
      "end": 10
    },
    {
      "type": "insert",
      "text": "有些人在公共场合的行为确实让人难以接受",
      "start": null,
      "end": null
    }
  ]
}
```

**响应字段说明**：

| 字段 | 类型 | 说明 |
|------|------|------|
| original | string | 原始文本 |
| rewritten | string | 改写后文本 |
| segments | object[] | 差异段列表 |
| segments[].type | string | 差异类型：`"equal"` / `"delete"` / `"insert"` |
| segments[].text | string | 文本内容 |
| segments[].start | int / null | 在原文中的起始位置（仅 delete/equal 有值） |
| segments[].end | int / null | 在原文中的结束位置（仅 delete/equal 有值） |

---

## 错误响应格式

所有 API 错误均返回统一格式：

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "具体的错误描述信息",
    "request_id": null
  }
}
```

**错误码列表**：

| HTTP 状态码 | error.code | 说明 |
|------------|-----------|------|
| 422 | `VALIDATION_ERROR` | 请求参数验证失败（如文本过短/过长） |
| 500 | `INTERNAL_ERROR` | 服务器内部错误 |

**错误码 code 枚举值**：

| code | 说明 |
|------|------|
| `VALIDATION_ERROR` | 输入验证错误 |
| `INTERNAL_ERROR` | 未预期的服务器错误 |
