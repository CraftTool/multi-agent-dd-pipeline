"""
Sentiment 节点：舆情新闻搜索

职责：
1. 通过联网搜索获取企业相关舆情新闻
2. 预留 API 扩展接口

数据来源：
- 当前：web_search 联网搜索
- 预留：舆情监测 API
"""

import logging
from typing import Any, Dict, List

from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_dev_sdk import SearchClient
from coze_coding_utils.runtime_ctx.context import Context

from graphs.state import SentimentInput, SentimentOutput


def _format_news_item(item: Any) -> Dict[str, Any]:
    """格式化新闻项
    
    Args:
        item: 搜索结果项
        
    Returns:
        格式化的新闻字典
    """
    return {
        "title": item.title if hasattr(item, "title") else "",
        "snippet": item.snippet if hasattr(item, "snippet") else "",
        "source": item.site_name if hasattr(item, "site_name") else "",
        "url": item.url if hasattr(item, "url") else "",
        "publish_time": item.publish_time if hasattr(item, "publish_time") else ""
    }


def sentiment_node(
    state: SentimentInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> SentimentOutput:
    """
    舆情新闻搜索节点
    
    通过联网搜索获取企业相关舆情新闻和报道。
    
    title: 舆情新闻搜索
    desc: 搜索企业相关的新闻、报道、舆论信息
    integrations: 网页搜索
    """
    ctx: Context = runtime.context
    
    # 初始化搜索客户端
    client = SearchClient(ctx=ctx)
    
    # 构建搜索查询 - 包含多个相关关键词
    queries = [
        f"{state.company_name} 新闻 动态",
        f"{state.company_name} 负面 风险",
        f"{state.company_name} 融资 发展"
    ]
    
    all_news: List[Dict[str, Any]] = []
    seen_urls: set = set()  # 用于去重
    
    try:
        for query in queries:
            logging.info(f"Sentiment searching for: {query}")
            
            response = client.web_search(
                query=query,
                count=5,
                need_summary=True
            )
            
            if response.web_items:
                for item in response.web_items:
                    # 去重
                    item_url = item.url if hasattr(item, "url") else ""
                    if item_url and item_url not in seen_urls:
                        seen_urls.add(item_url)
                        all_news.append(_format_news_item(item))
        
        # 获取综合摘要
        summary_query = f"{state.company_name} 企业概况 最新动态"
        summary_response = client.web_search_with_summary(
            query=summary_query,
            count=3
        )
        
        summary = summary_response.summary if hasattr(summary_response, "summary") and summary_response.summary else ""
        
        logging.info(f"Sentiment found {len(all_news)} unique news items for {state.company_name}")
        
        return SentimentOutput(
            news=all_news,
            summary=summary,
            data_source="web_search",
            api_response=None,
            # 关键：添加与 GlobalState 同名的字段
            sentiment_data=all_news
        )
        
    except Exception as e:
        logging.error(f"Sentiment search failed for {state.company_name}: {e}")
        return SentimentOutput(
            news=[],
            summary="",
            data_source="error",
            api_response=None,
            sentiment_data=[]
        )


# ============ API 扩展接口预留 ============
#
# 后续接入舆情监测 API 时，可实现以下函数：
#
# def query_sentiment_api(company_name: str, api_key: str, ctx: Context) -> Dict[str, Any]:
#     """调用舆情监测 API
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
#     pass
