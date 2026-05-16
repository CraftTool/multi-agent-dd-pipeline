"""
Writer 节点：报告生成

职责：
1. 整合所有数据和分析结果
2. 生成结构化的 Markdown 格式尽调报告
"""

import os
import json
import logging
from datetime import datetime
from typing import Any, Dict

from langchain_core.runnables import RunnableConfig
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.runtime import Runtime
from coze_coding_dev_sdk import LLMClient
from coze_coding_utils.runtime_ctx.context import Context

from graphs.state import (
    WriterInput,
    WriterOutput,
    DDType
)


def _get_text_content(content: Any) -> str:
    """安全提取 LLM 响应中的文本内容"""
    if isinstance(content, str):
        return content
    elif isinstance(content, list):
        if content and isinstance(content[0], str):
            return " ".join(content)
        else:
            return " ".join(
                item.get("text", "") 
                for item in content 
                if isinstance(item, dict) and item.get("type") == "text"
            )
    return str(content)


def writer_node(
    state: WriterInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> WriterOutput:
    """
    报告生成节点
    
    整合所有数据和分析结果，生成结构化的 Markdown 格式尽调报告。
    
    title: 报告生成
    desc: 整合数据和分析结果，生成完整的 Markdown 格式尽调报告
    integrations: 大语言模型
    """
    ctx: Context = runtime.context
    
    # 读取 LLM 配置
    cfg_path = config.get("metadata", {}).get("llm_cfg", "")
    if not cfg_path:
        raise ValueError("Missing llm_cfg in config metadata")
    
    full_cfg_path = os.path.join(os.getenv("COZE_WORKSPACE_PATH", ""), cfg_path)
    
    with open(full_cfg_path, "r", encoding="utf-8") as f:
        llm_cfg: Dict[str, Any] = json.load(f)
    
    model_config = llm_cfg.get("config", {})
    sp_template = llm_cfg.get("sp", "")
    up_template = llm_cfg.get("up", "")
    
    # 渲染提示词
    sp_content = sp_template
    up_content = up_template.replace("{{company_name}}", state.company_name)
    up_content = up_content.replace("{{dd_type}}", state.dd_type.value)
    up_content = up_content.replace("{{risk_score}}", str(state.risk_score))
    up_content = up_content.replace("{{risk_level}}", state.risk_level)
    up_content = up_content.replace("{{current_date}}", datetime.now().strftime("%Y-%m-%d"))
    
    # 构建数据上下文
    data_context = f"""
## 企业基本信息
{json.dumps(state.entcredit_data.get("basic_info", {}), ensure_ascii=False, indent=2) if state.entcredit_data else "暂无数据"}

## 舆情新闻摘要
{json.dumps(state.sentiment_data[:5], ensure_ascii=False, indent=2) if state.sentiment_data else "暂无数据"}

## 财务数据
{json.dumps(state.financial_data, ensure_ascii=False, indent=2) if state.financial_data else "暂无数据"}

## 风险评估
- 风险评分: {state.risk_score}/100
- 风险等级: {state.risk_level}
- 主要风险项: {json.dumps(state.risk_items, ensure_ascii=False, indent=2)}

## 企业亮点
{json.dumps(state.highlights, ensure_ascii=False, indent=2)}

## 投资机会
{json.dumps(state.opportunities, ensure_ascii=False, indent=2)}
"""
    
    up_content = up_content.replace("{{data_context}}", data_context)
    
    # 初始化 LLM 客户端
    client = LLMClient(ctx=ctx)
    
    # 构建消息
    messages = [
        SystemMessage(content=sp_content),
        HumanMessage(content=up_content)
    ]
    
    # 调用 LLM
    response = client.invoke(
        messages=messages,
        model=model_config.get("model", "doubao-seed-2-0-mini-260215"),
        temperature=model_config.get("temperature", 0.7),
        max_completion_tokens=model_config.get("max_completion_tokens", 8000)
    )
    
    # 提取报告内容
    markdown_report = _get_text_content(response.content)
    
    logging.info(f"Writer generated report, length: {len(markdown_report)}")
    
    return WriterOutput(
        markdown_report=markdown_report
    )
