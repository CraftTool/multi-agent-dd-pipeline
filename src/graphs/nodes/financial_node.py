"""
Financial 节点：财务数据收集

职责：
1. 通过联网搜索获取企业财务数据
2. 预留 API 扩展接口

数据来源：
- 当前：web_search 联网搜索
- 预留：财务数据 API、上市公司财报接口
"""

import logging
from typing import Any, Dict, List

from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_dev_sdk import SearchClient
from coze_coding_utils.runtime_ctx.context import Context

from graphs.state import FinancialInput, FinancialOutput


def financial_node(
    state: FinancialInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> FinancialOutput:
    """
    财务数据收集节点
    
    通过联网搜索获取企业财务数据（营收、利润、资产等）。
    
    title: 财务数据收集
    desc: 搜索企业的财务数据，包括营收、利润、资产规模等
    integrations: 网页搜索
    """
    ctx: Context = runtime.context
    
    # 初始化搜索客户端
    client = SearchClient(ctx=ctx)
    
    # 构建搜索查询
    query = f"{state.company_name} 财报 营收 利润 财务数据 年报"
    
    logging.info(f"Financial searching for: {query}")
    
    try:
        # 执行搜索
        response = client.web_search_with_summary(
            query=query,
            count=10
        )
        
        # 初始化财务数据
        revenue = ""
        profit = ""
        assets = ""
        growth_rate = ""
        
        # 从搜索结果和摘要中提取财务信息
        if hasattr(response, "summary") and response.summary:
            summary_lower = response.summary.lower()
            
            # 尝试提取营收信息（简化版，实际可使用 LLM 提取）
            import re
            
            # 匹配金额模式（如 "营收100亿元"）
            revenue_patterns = [
                r'营收[约]?(\d+\.?\d*[亿万]+元)',
                r'营业收入[约]?(\d+\.?\d*[亿万]+元)',
                r'收入[约]?(\d+\.?\d*[亿万]+元)'
            ]
            for pattern in revenue_patterns:
                match = re.search(pattern, response.summary)
                if match:
                    revenue = match.group(1)
                    break
            
            # 匹配利润信息
            profit_patterns = [
                r'净利润[约]?(\d+\.?\d*[亿万]+元)',
                r'利润[约]?(\d+\.?\d*[亿万]+元)'
            ]
            for pattern in profit_patterns:
                match = re.search(pattern, response.summary)
                if match:
                    profit = match.group(1)
                    break
            
            # 匹配资产信息
            assets_patterns = [
                r'总资产[约]?(\d+\.?\d*[亿万]+元)',
                r'资产规模[约]?(\d+\.?\d*[亿万]+元)'
            ]
            for pattern in assets_patterns:
                match = re.search(pattern, response.summary)
                if match:
                    assets = match.group(1)
                    break
            
            # 匹配增长率
            growth_patterns = [
                r'增长[约]?(\d+\.?\d*%)',
                r'增长率[约]?(\d+\.?\d*%)'
            ]
            for pattern in growth_patterns:
                match = re.search(pattern, response.summary)
                if match:
                    growth_rate = match.group(1)
                    break
        
        # 收集搜索结果作为补充信息
        search_results: List[Dict[str, Any]] = []
        if hasattr(response, "web_items") and response.web_items:
            for item in response.web_items[:5]:
                search_results.append({
                    "title": item.title if hasattr(item, "title") else "",
                    "snippet": item.snippet if hasattr(item, "snippet") else "",
                    "source": item.site_name if hasattr(item, "site_name") else "",
                    "url": item.url if hasattr(item, "url") else ""
                })
        
        logging.info(f"Financial found data for {state.company_name}: revenue={revenue}, profit={profit}")
        
        # 构建完整的财务数据（与 GlobalState.financial_data 对应）
        financial_data = {
            "revenue": revenue or "暂无数据",
            "profit": profit or "暂无数据",
            "assets": assets or "暂无数据",
            "growth_rate": growth_rate or "暂无数据",
            "summary": response.summary if hasattr(response, "summary") else "",
            "search_results": search_results,
            "data_source": "web_search"
        }
        
        return FinancialOutput(
            revenue=revenue or "暂无数据",
            profit=profit or "暂无数据",
            assets=assets or "暂无数据",
            growth_rate=growth_rate or "暂无数据",
            data_source="web_search",
            api_response={
                "summary": response.summary if hasattr(response, "summary") else "",
                "search_results": search_results
            },
            # 关键：添加与 GlobalState 同名的字段
            financial_data=financial_data
        )
        
    except Exception as e:
        logging.error(f"Financial search failed for {state.company_name}: {e}")
        return FinancialOutput(
            revenue="暂无数据",
            profit="暂无数据",
            assets="暂无数据",
            growth_rate="暂无数据",
            data_source="error",
            api_response={"error": str(e)},
            financial_data={"error": str(e), "revenue": "暂无数据"}
        )


# ============ API 扩展接口预留 ============
#
# 后续接入财务数据 API 时，可实现以下函数：
#
# def query_financial_api(company_name: str, api_key: str, ctx: Context) -> Dict[str, Any]:
#     """调用财务数据 API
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
#     # 例如：接入 westock-data、上市公司财报接口等
#     pass
