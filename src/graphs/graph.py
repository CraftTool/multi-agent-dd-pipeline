"""
企业尽调工作流主图编排

架构：
1. Supervisor（意图识别）→ 条件路由
2. 尽调分支：进入数据收集阶段
3. 数据收集阶段：并行执行 Entcredit + Sentiment + Financial
4. Analyst（风险分析）
5. Writer（报告生成）

设计说明：
- 使用 data_collection_entry 节点作为并行数据收集的入口
- 这样条件路由和并行执行可以正确配合
"""

from langgraph.graph import StateGraph, END
from langchain_core.runnables import RunnableConfig
from langgraph.runtime import Runtime
from coze_coding_utils.runtime_ctx.context import Context

from graphs.state import (
    GlobalState,
    GraphInput,
    GraphOutput,
    RouteInput,
    TaskType,
    DataCollectionEntryInput,
    DataCollectionEntryOutput
)

# 导入节点函数
from graphs.nodes.supervisor_node import supervisor_node
from graphs.nodes.entcredit_node import entcredit_node
from graphs.nodes.sentiment_node import sentiment_node
from graphs.nodes.financial_node import financial_node
from graphs.nodes.analyst_node import analyst_node
from graphs.nodes.writer_node import writer_node


# ============ 条件路由函数 ============

def route_by_task_type(state: RouteInput) -> str:
    """
    根据任务类型进行路由分发
    
    title: 任务类型路由
    desc: 根据识别的任务类型决定执行尽调流程还是其他处理
    """
    if state.task_type == TaskType.CHAT:
        return "闲聊"
    return "尽调"


# ============ 数据收集入口节点 ============

def data_collection_entry_node(
    state: DataCollectionEntryInput,
    config: RunnableConfig,
    runtime: Runtime[Context]
) -> DataCollectionEntryOutput:
    """
    数据收集阶段入口节点
    
    这是一个透传节点，用于连接条件路由和并行数据收集。
    它接收企业名称和尽调类型，透传给下游的并行数据收集节点。
    
    title: 开始数据收集
    desc: 尽调流程的数据收集阶段入口，触发并行数据收集
    """
    # 透传状态，不做任何修改
    return DataCollectionEntryOutput(
        company_name=state.company_name,
        dd_type=state.dd_type
    )


# ============ 主图构建 ============

def build_dd_pipeline() -> StateGraph:
    """
    构建企业尽调工作流图
    
    流程：
    1. Supervisor 解析意图
    2. 条件路由：尽调分支 / 闲聊分支
    3. 尽调分支：进入数据收集入口
    4. 并行数据收集：Entcredit + Sentiment + Financial
    5. 汇聚到 Analyst
    6. Writer 生成报告
    """
    # 创建状态图，指定输入输出类型
    builder = StateGraph(
        GlobalState,
        input_schema=GraphInput,
        output_schema=GraphOutput
    )
    
    # ============ 添加节点 ============
    
    # Agent 节点：需要传入模型配置
    builder.add_node(
        "supervisor",
        supervisor_node,
        metadata={
            "type": "agent",
            "llm_cfg": "config/pipeline/supervisor_llm_cfg.json"
        }
    )
    
    builder.add_node(
        "analyst",
        analyst_node,
        metadata={
            "type": "agent",
            "llm_cfg": "config/pipeline/analyst_llm_cfg.json"
        }
    )
    
    builder.add_node(
        "writer",
        writer_node,
        metadata={
            "type": "agent",
            "llm_cfg": "config/pipeline/writer_llm_cfg.json"
        }
    )
    
    # 数据收集入口节点
    builder.add_node("data_collection_entry", data_collection_entry_node)
    
    # Tool 节点：数据收集（无需传入配置）
    builder.add_node("entcredit", entcredit_node)
    builder.add_node("sentiment", sentiment_node)
    builder.add_node("financial", financial_node)
    
    # ============ 设置入口点 ============
    builder.set_entry_point("supervisor")
    
    # ============ 条件路由 ============
    # 条件路由：闲聊直接结束，尽调进入数据收集入口
    builder.add_conditional_edges(
        source="supervisor",
        path=route_by_task_type,
        path_map={
            "尽调": "data_collection_entry",
            "闲聊": END
        }
    )
    
    # ============ 并行数据收集 ============
    # 从数据收集入口分发到三个并行节点
    builder.add_edge("data_collection_entry", "entcredit")
    builder.add_edge("data_collection_entry", "sentiment")
    builder.add_edge("data_collection_entry", "financial")
    
    # ============ 汇聚节点 ============
    # 等待所有数据收集节点完成后，进入分析节点
    builder.add_edge(["entcredit", "sentiment", "financial"], "analyst")
    
    # ============ 后续流程 ============
    builder.add_edge("analyst", "writer")
    builder.add_edge("writer", END)
    
    return builder


# ============ 编译主图 ============

# 构建并编译图
builder = build_dd_pipeline()
main_graph = builder.compile()
