"""
Entcredit 节点：工商信息收集

职责：
1. 通过联网搜索获取企业工商信息
2. 预留 API 扩展接口，便于后续接入真实企业 API

数据来源：
- 当前：web_search 联网搜索
- 预留：entcredit_api 企业信息 API
"""

import logging
from typing import Any, Dict, List

from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_dev_sdk import SearchClient
from coze_coding_utils.runtime_ctx.context import Context

from graphs.state import EntcreditInput, EntcreditOutput


def _extract_basic_info_from_search(search_result: Dict[str, Any]) -> Dict[str, Any]:
    """从搜索结果中提取企业基本信息
    
    Args:
        search_result: 搜索结果项
        
    Returns:
        企业基本信息字典
    """
    return {
        "title": search_result.get("title", ""),
        "snippet": search_result.get("snippet", ""),
        "source": search_result.get("source", ""),
        "url": search_result.get("url", "")
    }


def entcredit_node(
    state: EntcreditInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> EntcreditOutput:
    """
    工商信息收集节点
    
    通过联网搜索获取企业工商信息，预留 API 扩展接口。
    
    title: 工商信息收集
    desc: 通过联网搜索获取企业的工商注册信息、股东信息、主要人员等
    integrations: 网页搜索
    """
    ctx: Context = runtime.context
    
    # 初始化搜索客户端
    client = SearchClient(ctx=ctx)
    
    # 构建搜索查询
    query = f"{state.company_name} 工商信息 注册资本 股东 法人"
    
    logging.info(f"Entcredit searching for: {query}")
    
    try:
        # 执行搜索
        response = client.web_search(
            query=query,
            count=10,
            need_summary=True
        )
        
        # 提取搜索结果
        basic_info_list: List[Dict[str, Any]] = []
        shareholders: List[Dict[str, Any]] = []
        key_persons: List[Dict[str, Any]] = []
        
        if response.web_items:
            for item in response.web_items:
                basic_info_list.append({
                    "title": item.title if hasattr(item, "title") else "",
                    "snippet": item.snippet if hasattr(item, "snippet") else "",
                    "source": item.site_name if hasattr(item, "site_name") else "",
                    "url": item.url if hasattr(item, "url") else ""
                })
        
        # 整合基本信息
        basic_info: Dict[str, Any] = {
            "company_name": state.company_name,
            "search_results": basic_info_list,
            "summary": response.summary if hasattr(response, "summary") and response.summary else ""
        }
        
        logging.info(f"Entcredit found {len(basic_info_list)} results for {state.company_name}")
        
        # 构建完整的工商信息数据（与 GlobalState.entcredit_data 对应）
        entcredit_data = {
            "company_name": state.company_name,
            "basic_info": basic_info,
            "shareholders": shareholders,
            "key_persons": key_persons,
            "business_scope": "",
            "registered_capital": "",
            "data_source": "web_search"
        }
        
        return EntcreditOutput(
            basic_info=basic_info,
            shareholders=shareholders,
            key_persons=key_persons,
            business_scope="",
            registered_capital="",
            data_source="web_search",
            api_response=None,
            # 关键：添加与 GlobalState 同名的字段
            entcredit_data=entcredit_data
        )
        
    except Exception as e:
        logging.error(f"Entcredit search failed for {state.company_name}: {e}")
        return EntcreditOutput(
            basic_info={"error": str(e)},
            shareholders=[],
            key_persons=[],
            business_scope="",
            registered_capital="",
            data_source="error",
            api_response=None,
            entcredit_data={"error": str(e), "company_name": state.company_name}
        )


# ============ API 扩展接口预留 ============
#
# 后续接入真实企业 API 时，可实现以下函数：
#
# def query_entcredit_api(company_name: str, api_key: str, ctx: Context) -> Dict[str, Any]:
#     """调用企业信息 API 获取工商数据
#     
#     Args:
#         company_name: 企业名称
#         api_key: API 密钥
#         ctx: 请求上下文
#         
#     Returns:
#         API 响应数据
#     """
#     # TODO: 实现真实 API 调用
#     # response = requests.get(f"https://api.example.com/entcredit?name={company_name}")
#     # return response.json()
#     pass
