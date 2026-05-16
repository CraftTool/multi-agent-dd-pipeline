"""
Supervisor 节点：意图识别 + 任务分类 + 路由分发

职责：
1. 识别用户意图（尽调/闲聊）
2. 提取企业名称
3. 确定尽调类型（投资/并购/上市）
"""

import os
import json
import logging
from jinja2 import Template
from typing import Any, Dict

from langchain_core.runnables import RunnableConfig
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.runtime import Runtime
from coze_coding_dev_sdk import LLMClient
from coze_coding_utils.runtime_ctx.context import Context

from graphs.state import (
    SupervisorInput,
    SupervisorOutput,
    TaskType,
    DDType
)


def _get_text_content(content: Any) -> str:
    """安全提取 LLM 响应中的文本内容
    
    Args:
        content: LLM 响应内容，可能是 str 或 list
        
    Returns:
        提取的文本字符串
    """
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


def _parse_llm_json_response(response_text: str) -> Dict[str, Any]:
    """解析 LLM 返回的 JSON 响应
    
    Args:
        response_text: LLM 返回的文本
        
    Returns:
        解析后的字典
    """
    try:
        # 尝试直接解析
        return json.loads(response_text)
    except json.JSONDecodeError:
        # 尝试提取 JSON 块
        import re
        json_match = re.search(r'\{[^{}]*\}', response_text, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group())
            except json.JSONDecodeError:
                pass
        logging.warning(f"Failed to parse JSON response: {response_text[:200]}")
        return {}


def supervisor_node(
    state: SupervisorInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> SupervisorOutput:
    """
    意图识别节点
    
    分析用户请求，提取任务类型、企业名称和尽调类型。
    
    title: 意图识别
    desc: 分析用户请求，识别任务类型（尽调/闲聊），提取企业名称和尽调类型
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
    
    # 渲染提示词模板
    sp_content = Template(sp_template).render()
    up_content = Template(up_template).render({
        "user_message": state.user_message
    })
    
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
        temperature=model_config.get("temperature", 0.3),
        max_completion_tokens=model_config.get("max_completion_tokens", 1000)
    )
    
    # 提取响应内容
    response_text = _get_text_content(response.content)
    logging.info(f"Supervisor LLM response: {response_text}")
    
    # 解析 JSON 响应
    result = _parse_llm_json_response(response_text)
    
    # 解析任务类型
    task_type_str = result.get("task_type", "research").lower()
    try:
        task_type = TaskType(task_type_str)
    except ValueError:
        task_type = TaskType.RESEARCH
    
    # 解析尽调类型
    dd_type_str = result.get("dd_type", "投资")
    try:
        dd_type = DDType(dd_type_str)
    except ValueError:
        dd_type = DDType.INVESTMENT
    
    # 提取企业名称
    company_name = result.get("company_name", "")
    if not company_name and task_type == TaskType.RESEARCH:
        # 尝试从用户消息中提取企业名称
        logging.warning("No company name extracted, using default")
        company_name = "未知企业"
    
    logging.info(f"Supervisor parsed: task_type={task_type}, company_name={company_name}, dd_type={dd_type}")
    
    return SupervisorOutput(
        task_type=task_type,
        company_name=company_name,
        dd_type=dd_type
    )
