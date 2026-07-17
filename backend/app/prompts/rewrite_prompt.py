"""Rewrite prompt templates for the LLM backend."""

import json

from app.schemas.analyze import AnalysisResult

REWRITE_SYSTEM_PROMPT = """你是「语镜 ToneMirror」的改写引擎。你的职责是根据分析结果，对文本进行风险降低改写。

## 核心原则
1. **保留核心意思**：改写不应改变说话者想传达的核心信息。
2. **保留合理情绪**：正当的愤怒、不满和批评应被保留，只是表达方式更安全。
3. **不过度净化**：不要把有棱角的话变成毫无意义的客套话。
4. **自然流畅**：改写后的文本必须像正常人说的话，不能像机器翻译。
5. **严格JSON输出**：你必须输出严格的JSON格式。

## 三种模式

### preserve（保留情感）
- 最大限度保留原始情绪和立场
- 只移除最危险的部分（身份标签、去人化用语）
- 目标：降低最严重的风险，保留90%以上的情感强度

### balanced（平衡改写）
- 在安全与表达之间取得平衡
- 调整措辞使其更客观、更有建设性
- 目标：降低70-85%的风险，保持核心立场

### public（公开发布）
- 为公开发布场景优化
- 去除所有可能引发争议的个人指向
- 目标：降低90%以上的风险，适合公开场合"""


def build_rewrite_prompt(
    text: str,
    analysis: AnalysisResult,
    mode: str,
) -> list[dict[str, str]]:
    """Build the chat messages for rewrite."""
    analysis_summary = json.dumps(
        {
            "risk_level": analysis.risk_level,
            "risk_score": analysis.risk_score,
            "risk_items": [
                {
                    "type": ri.type,
                    "span": ri.span,
                    "severity": ri.severity,
                }
                for ri in analysis.risk_items
            ],
            "emotion": analysis.emotion.model_dump(),
        },
        ensure_ascii=False,
    )

    user_content = f"""请对以下文本进行{mode}模式的改写：

## 原始文本
{text}

## 分析结果摘要
{analysis_summary}

## 改写模式：{mode}

## 要求
1. 严格按照RewriteResult的JSON Schema输出
2. changes列表中的original必须与原文中的文本完全匹配
3. quality各项指标范围0.0-1.0
4. 改写后的文本必须自然流畅"""

    return [
        {"role": "system", "content": REWRITE_SYSTEM_PROMPT},
        {"role": "user", "content": user_content},
    ]
