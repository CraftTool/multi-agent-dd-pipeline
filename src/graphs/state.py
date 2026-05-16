"""
企业尽调工作流状态定义

包含：
- 枚举类型定义
- 全局状态 GlobalState
- 图输入输出 GraphInput, GraphOutput
- 各节点独立的 Input/Output 定义
"""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from enum import Enum


# ============ 枚举类型定义 ============

class TaskType(str, Enum):
    """任务类型枚举"""
    RESEARCH = "research"  # 企业尽调
    CHAT = "chat"          # 闲聊


class DDType(str, Enum):
    """尽调类型枚举"""
    INVESTMENT = "投资"
    M_AND_A = "并购"
    IPO = "上市"


class RiskLevel(str, Enum):
    """风险等级枚举"""
    A = "A"  # 低风险
    B = "B"  # 中风险
    C = "C"  # 高风险


# ============ 全局状态定义 ============

class GlobalState(BaseModel):
    """工作流全局状态池
    
    LangGraph 会自动将各节点的输出合并到此状态中。
    每个节点通过独立的 NodeInput 声明所需字段，实现最小化依赖。
    """
    # ============ 任务信息 ============
    user_message: str = Field(default="", description="用户原始请求")
    task_type: TaskType = Field(default=TaskType.RESEARCH, description="任务类型")
    company_name: str = Field(default="", description="目标企业名称")
    dd_type: DDType = Field(default=DDType.INVESTMENT, description="尽调类型：投资/并购/上市")
    
    # ============ 数据收集结果（并行节点输出）============
    entcredit_data: Dict[str, Any] = Field(default_factory=dict, description="工商信息数据")
    sentiment_data: List[Dict[str, Any]] = Field(default_factory=list, description="舆情新闻数据")
    financial_data: Dict[str, Any] = Field(default_factory=dict, description="财务数据")
    
    # ============ 分析结果 ============
    risk_score: float = Field(default=0.0, description="风险评分 0-100")
    risk_level: str = Field(default="B", description="风险等级 A/B/C")
    risk_items: List[Dict[str, Any]] = Field(default_factory=list, description="风险项列表")
    highlights: List[str] = Field(default_factory=list, description="企业亮点")
    opportunities: List[str] = Field(default_factory=list, description="投资机会")
    data_quality: float = Field(default=0.0, description="数据质量评分 0-1")
    
    # ============ 报告内容 ============
    markdown_report: str = Field(default="", description="最终 Markdown 格式尽调报告")


# ============ 图输入输出定义 ============

class GraphInput(BaseModel):
    """工作流输入参数"""
    user_message: str = Field(..., description="用户输入，如：帮我分析字节跳动的投资风险")


class GraphOutput(BaseModel):
    """工作流输出参数"""
    company_name: str = Field(default="", description="目标企业名称")
    dd_type: str = Field(default="", description="尽调类型")
    risk_score: float = Field(default=0.0, description="风险评分")
    risk_level: str = Field(default="", description="风险等级")
    markdown_report: str = Field(default="", description="完整尽调报告")
    status: str = Field(default="completed", description="执行状态")


# ============ Supervisor 节点 ============

class SupervisorInput(BaseModel):
    """Supervisor 节点输入"""
    user_message: str = Field(..., description="用户原始请求")


class SupervisorOutput(BaseModel):
    """Supervisor 节点输出"""
    task_type: TaskType = Field(..., description="任务类型")
    company_name: str = Field(..., description="目标企业名称")
    dd_type: DDType = Field(..., description="尽调类型")


# ============ Entcredit 节点（工商信息）============

class EntcreditInput(BaseModel):
    """Entcredit 节点输入"""
    company_name: str = Field(..., description="目标企业名称")


class EntcreditOutput(BaseModel):
    """Entcredit 节点输出
    
    预留 API 扩展字段：
    - data_source: 数据来源标识
    - api_response: 原始 API 响应（便于后续接入真实 API）
    - entcredit_data: 与 GlobalState 同名的字段，用于状态合并
    """
    basic_info: Dict[str, Any] = Field(default_factory=dict, description="企业基本信息")
    shareholders: List[Dict[str, Any]] = Field(default_factory=list, description="股东信息")
    key_persons: List[Dict[str, Any]] = Field(default_factory=list, description="主要人员")
    business_scope: str = Field(default="", description="经营范围")
    registered_capital: str = Field(default="", description="注册资本")
    data_source: str = Field(default="web_search", description="数据来源：web_search / entcredit_api")
    api_response: Optional[Dict[str, Any]] = Field(default=None, description="原始API响应，便于后续接入真实API")
    # 关键：与 GlobalState 同名的字段，LangGraph 会自动合并
    entcredit_data: Dict[str, Any] = Field(default_factory=dict, description="完整工商信息数据（合并到GlobalState）")


# ============ Sentiment 节点（舆情搜索）============

class SentimentInput(BaseModel):
    """Sentiment 节点输入"""
    company_name: str = Field(..., description="目标企业名称")


class SentimentOutput(BaseModel):
    """Sentiment 节点输出
    
    预留 API 扩展字段：
    - data_source: 数据来源标识
    - api_response: 原始 API 响应
    - sentiment_data: 与 GlobalState 同名的字段，用于状态合并
    """
    news: List[Dict[str, Any]] = Field(default_factory=list, description="新闻列表")
    summary: str = Field(default="", description="舆情摘要")
    data_source: str = Field(default="web_search", description="数据来源：web_search / sentiment_api")
    api_response: Optional[Dict[str, Any]] = Field(default=None, description="原始API响应，便于后续接入真实API")
    # 关键：与 GlobalState 同名的字段，LangGraph 会自动合并
    sentiment_data: List[Dict[str, Any]] = Field(default_factory=list, description="舆情新闻列表（合并到GlobalState）")


# ============ Financial 节点（财务数据）============

class FinancialInput(BaseModel):
    """Financial 节点输入"""
    company_name: str = Field(..., description="目标企业名称")


class FinancialOutput(BaseModel):
    """Financial 节点输出
    
    预留 API 扩展字段：
    - data_source: 数据来源标识
    - api_response: 原始 API 响应
    - financial_data: 与 GlobalState 同名的字段，用于状态合并
    """
    revenue: str = Field(default="", description="营业收入")
    profit: str = Field(default="", description="净利润")
    assets: str = Field(default="", description="总资产")
    growth_rate: str = Field(default="", description="增长率")
    data_source: str = Field(default="web_search", description="数据来源：web_search / financial_api / mock")
    api_response: Optional[Dict[str, Any]] = Field(default=None, description="原始API响应，便于后续接入真实API")
    # 关键：与 GlobalState 同名的字段，LangGraph 会自动合并
    financial_data: Dict[str, Any] = Field(default_factory=dict, description="完整财务数据（合并到GlobalState）")


# ============ Analyst 节点（综合分析）============

class AnalystInput(BaseModel):
    """Analyst 节点输入"""
    company_name: str = Field(..., description="目标企业名称")
    dd_type: DDType = Field(..., description="尽调类型")
    entcredit_data: Dict[str, Any] = Field(default_factory=dict, description="工商信息")
    sentiment_data: List[Dict[str, Any]] = Field(default_factory=list, description="舆情数据")
    financial_data: Dict[str, Any] = Field(default_factory=dict, description="财务数据")


class AnalystOutput(BaseModel):
    """Analyst 节点输出"""
    risk_score: float = Field(..., description="风险评分 0-100")
    risk_level: str = Field(..., description="风险等级 A/B/C")
    risk_items: List[Dict[str, Any]] = Field(default_factory=list, description="风险项列表")
    highlights: List[str] = Field(default_factory=list, description="企业亮点")
    opportunities: List[str] = Field(default_factory=list, description="投资机会")
    data_quality: float = Field(default=0.5, description="数据质量评分 0-1")


# ============ Writer 节点（报告生成）============

class WriterInput(BaseModel):
    """Writer 节点输入"""
    company_name: str = Field(..., description="目标企业名称")
    dd_type: DDType = Field(..., description="尽调类型")
    entcredit_data: Dict[str, Any] = Field(default_factory=dict, description="工商信息")
    sentiment_data: List[Dict[str, Any]] = Field(default_factory=list, description="舆情数据")
    financial_data: Dict[str, Any] = Field(default_factory=dict, description="财务数据")
    risk_score: float = Field(default=0.0, description="风险评分")
    risk_level: str = Field(default="B", description="风险等级")
    risk_items: List[Dict[str, Any]] = Field(default_factory=list, description="风险项")
    highlights: List[str] = Field(default_factory=list, description="企业亮点")
    opportunities: List[str] = Field(default_factory=list, description="投资机会")


class WriterOutput(BaseModel):
    """Writer 节点输出"""
    markdown_report: str = Field(..., description="Markdown 格式的完整尽调报告")


# ============ 条件路由节点 ============

class RouteInput(BaseModel):
    """条件路由节点输入"""
    task_type: TaskType = Field(..., description="任务类型")


# ============ 数据收集入口节点 ============

class DataCollectionEntryInput(BaseModel):
    """数据收集入口节点输入"""
    company_name: str = Field(..., description="目标企业名称")
    dd_type: DDType = Field(..., description="尽调类型")


class DataCollectionEntryOutput(BaseModel):
    """数据收集入口节点输出
    
    这是一个透传节点，输出与输入相同
    """
    company_name: str = Field(..., description="目标企业名称")
    dd_type: DDType = Field(..., description="尽调类型")
