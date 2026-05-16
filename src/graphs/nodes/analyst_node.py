"""
Analyst 节点：综合分析

职责：
1. 基于收集的数据进行风险评估
2. 提取企业亮点
3. 生成投资建议
4. 评估数据质量
"""

import os
import json
import logging
from typing import Any, Dict

from langchain_core.runnables import RunnableConfig
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.runtime import Runtime
from coze_coding_dev_sdk import LLMClient
from coze_coding_utils.runtime_ctx.context import Context

from graphs.state import (
    AnalystInput,
    AnalystOutput,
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


def _parse_analysis_response(response_text: str) -> Dict[str, Any]:
    """解析分析结果 JSON"""
    try:
        return json.loads(response_text)
    except json.JSONDecodeError:
        import re
        # 尝试提取 JSON 块
        json_match = re.search(r'\{[\s\S]*\}', response_text)
        if json_match:
            try:
                return json.loads(json_match.group())
            except json.JSONDecodeError:
                pass
        logging.warning(f"Failed to parse analysis response")
        return {}


def analyst_node(
    state: AnalystInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> AnalystOutput:
    """
    综合分析节点
    
    基于工商信息、舆情数据、财务数据进行风险评估和投资分析。
    
    title: 风险分析
    desc: 综合分析企业风险，评估投资价值，提取企业亮点和投资机会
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
    
    # 构建数据上下文
    data_context = f"""
## 企业名称
{state.company_name}

## 尽调类型
{state.dd_type.value}

## 工商信息
{json.dumps(state.entcredit_data, ensure_ascii=False, indent=2) if state.entcredit_data else "暂无数据"}

## 舆情新闻
{json.dumps(state.sentiment_data[:5], ensure_ascii=False, indent=2) if state.sentiment_data else "暂无数据"}

## 财务数据
{json.dumps(state.financial_data, ensure_ascii=False, indent=2) if state.financial_data else "暂无数据"}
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
        temperature=model_config.get("temperature", 0.5),
        max_completion_tokens=model_config.get("max_completion_tokens", 3000)
    )
    
    # 提取响应内容
    response_text = _get_text_content(response.content)
    logging.info(f"Analyst LLM response length: {len(response_text)}")
    
    # 解析分析结果
    result = _parse_analysis_response(response_text)
    
    # 构建输出
    risk_score = float(result.get("risk_score", 50))
    risk_level = result.get("risk_level", "B")
    
    # 确保风险等级合法
    if risk_level not in ["A", "B", "C"]:
        if risk_score < 40:
            risk_level = "A"
        elif risk_score < 70:
            risk_level = "B"
        else:
            risk_level = "C"
    
    # 数据质量评估
    has_entcredit = bool(state.entcredit_data and state.entcredit_data.get("basic_info"))
    has_sentiment = bool(state.sentiment_data)
    has_financial = bool(state.financial_data and state.financial_data.get("revenue") != "暂无数据")
    
    data_quality = (has_entcredit * 0.4 + has_sentiment * 0.3 + has_financial * 0.3)
    
    logging.info(f"Analyst result: risk_score={risk_score}, risk_level={risk_level}, data_quality={data_quality}")
    
    return AnalystOutput(
        risk_score=risk_score,
        risk_level=risk_level,
        risk_items=result.get("risk_items", []),
        highlights=result.get("highlights", []),
        opportunities=result.get("opportunities", []),
        data_quality=data_quality
    )
