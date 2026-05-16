# 企业尽调报告生成工作流

## 项目概述
- **名称**: Multi-Agent DD Pipeline
- **功能**: 企业尽职调查报告自动化生成，支持投资/并购/上市等场景

## 节点清单

| 节点名 | 文件位置 | 类型 | 功能描述 | 分支逻辑 | 配置文件 |
|--------|----------|------|----------|----------|----------|
| supervisor | `graphs/nodes/supervisor_node.py` | agent | 意图识别、提取企业名称、确定尽调类型 | 尽调→data_collection_entry, 闲聊→END | `config/pipeline/supervisor_llm_cfg.json` |
| data_collection_entry | `graphs/graph.py` | task | 数据收集阶段入口节点（透传） | - | - |
| entcredit | `graphs/nodes/entcredit_node.py` | task | 工商信息收集（联网搜索） | - | - |
| sentiment | `graphs/nodes/sentiment_node.py` | task | 舆情新闻搜索 | - | - |
| financial | `graphs/nodes/financial_node.py` | task | 财务数据收集（联网搜索） | - | - |
| analyst | `graphs/nodes/analyst_node.py` | agent | 风险评估、亮点提取、投资建议 | - | `config/pipeline/analyst_llm_cfg.json` |
| writer | `graphs/nodes/writer_node.py` | agent | Markdown格式尽调报告生成 | - | `config/pipeline/writer_llm_cfg.json` |
| route_by_task_type | `graphs/graph.py` | condition | 根据task_type路由 | "尽调"→data_collection_entry, "闲聊"→END | - |

**类型说明**: task(工具节点) / agent(大模型) / condition(条件分支)

## 工作流架构

```
用户输入 → Supervisor（意图识别）
                ↓
         ┌──────┴──────┐
         ↓             ↓
    [尽调分支]      [闲聊→END]
         ↓
    data_collection_entry（入口）
         ↓
    ┌────┼────┬────┐（并行）
    ↓    ↓    ↓
entcredit sentiment financial
    └────┼────┴────┘
         ↓
      Analyst（风险分析）
         ↓
      Writer（报告生成）
         ↓
       END
```

## 技能使用

| 节点 | 技能 | 用途 |
|------|------|------|
| supervisor | 大语言模型 | 意图识别、信息提取 |
| entcredit | 网页搜索 | 企业工商信息搜索 |
| sentiment | 网页搜索 | 舆情新闻搜索 |
| financial | 网页搜索 | 财务数据搜索 |
| analyst | 大语言模型 | 风险评估、投资分析 |
| writer | 大语言模型 | 报告生成 |

## 状态流转

### GraphInput（工作流输入）
- `user_message`: 用户请求，如"帮我分析字节跳动的投资风险"

### GraphOutput（工作流输出）
- `company_name`: 目标企业名称
- `dd_type`: 尽调类型（投资/并购/上市）
- `risk_score`: 风险评分（0-100）
- `risk_level`: 风险等级（A/B/C）
- `markdown_report`: 完整尽调报告

### GlobalState（全局状态池）
- 所有节点输出自动合并到全局状态
- 下游节点通过独立 Input 声明所需字段

## API 扩展预留

以下节点预留了 API 扩展接口，便于后续接入真实数据源：

1. **entcredit_node**: 预留 `query_entcredit_api()` 函数接口，可通过企业信息API获取工商数据
2. **sentiment_node**: 预留舆情监测 API 接口，可接入专业舆情监测服务
3. **financial_node**: 预留财务数据 API 接口，可接入 westock-data 或上市公司财报接口

扩展方式：在节点代码中找到 `# ============ API 扩展接口预留 ============` 注释块，取消注释并实现真实 API 调用逻辑。

## 配置文件说明

所有 Agent 节点配置文件位于 `config/pipeline/` 目录：

```json
{
    "config": {
        "model": "doubao-seed-2-0-mini-260215",
        "temperature": 0.3,
        "max_completion_tokens": 1000
    },
    "tools": [],
    "sp": "系统提示词...",
    "up": "用户提示词模板..."
}
```

## 测试示例

```python
# 输入
{"user_message": "帮我分析字节跳动的投资风险"}

# 输出
{
    "company_name": "字节跳动",
    "dd_type": "投资",
    "risk_score": 52.0,
    "risk_level": "B",
    "markdown_report": "# 字节跳动投资尽职调查报告\n..."
}
```
