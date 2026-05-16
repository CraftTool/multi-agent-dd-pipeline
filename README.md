# 企业尽调报告生成 Multi-Agent Pipeline

基于 LangGraph 的企业尽职调查报告自动生成工作流，通过多 Agent 协作实现智能化的企业信息收集、风险分析和报告生成。

## ✨ 功能特性

- **🎯 智能意图识别**：自动解析用户请求，提取企业名称和尽调类型
- **⚡ 并行数据收集**：工商信息、舆情新闻、财务数据三路并行，提升效率
- **📊 专业风险分析**：基于多维度数据进行风险评估和投资建议
- **📝 结构化报告输出**：生成 Markdown 格式的完整尽调报告
- **🔌 易于扩展**：预留 API 接口，便于接入真实企业信息数据源

## 🏗️ 架构设计

```
用户输入 "帮我分析字节跳动的投资风险"
              │
              ▼
┌─────────────────────────────────┐
│      Supervisor (Agent)          │
│  意图识别 → 提取企业名称 → 分发任务 │
└───────────────┬─────────────────┘
                ▼
    ┌───────────┴───────────┐
    ▼           ▼           ▼
┌───────┐  ┌─────────┐  ┌─────────┐
│工商信息│  │舆情搜索 │  │财务数据 │
│(搜索) │  │(Web搜索)│  │(搜索)   │
└───┬───┘  └────┬────┘  └────┬────┘
    └───────────┼───────────┘
                ▼
┌─────────────────────────────────┐
│       Analyst (Agent)            │
│  风险评估 → 亮点提取 → 投资建议   │
└───────────────┬─────────────────┘
                ▼
┌─────────────────────────────────┐
│        Writer (Agent)            │
│     生成 Markdown 尽调报告        │
└─────────────────────────────────┘
```

## 🚀 快速开始

### 环境要求

- Python 3.11+
- uv 包管理器

### 本地运行

```bash
# 运行完整工作流
bash scripts/local_run.sh -m flow

# 运行单个节点（调试用）
bash scripts/local_run.sh -m node -n node_name
```

### 启动 HTTP 服务

```bash
bash scripts/http_run.sh -m http -p 5000
```

### 调用示例

```python
# 工作流输入
{
    "user_message": "帮我分析字节跳动的投资风险"
}

# 工作流输出
{
    "company_name": "字节跳动",
    "dd_type": "投资",
    "risk_score": 52.0,
    "risk_level": "B",
    "markdown_report": "# 字节跳动投资尽职调查报告\n\n..."
}
```

## 📁 项目结构

```
.
├── config/
│   └── pipeline/                 # Agent LLM 配置文件
│       ├── supervisor_llm_cfg.json
│       ├── analyst_llm_cfg.json
│       └── writer_llm_cfg.json
├── src/
│   └── graphs/
│       ├── state.py              # 全局状态 & 节点 Input/Output 定义
│       ├── graph.py              # 主图编排
│       └── nodes/                # 节点实现
│           ├── supervisor_node.py    # 意图识别
│           ├── entcredit_node.py     # 工商信息收集
│           ├── sentiment_node.py     # 舆情搜索
│           ├── financial_node.py     # 财务数据收集
│           ├── analyst_node.py       # 风险分析
│           └── writer_node.py        # 报告生成
├── AGENTS.md                     # 项目索引文档
└── README.md
```

## ⚙️ 配置说明

### 模型配置

项目使用 **doubao-seed-2-0-mini** 模型，配置文件位于 `config/pipeline/`：

| 配置文件 | 用途 | 最大输出 Token |
|---------|------|---------------|
| supervisor_llm_cfg.json | 意图识别 | 1,000 |
| analyst_llm_cfg.json | 风险分析 | 3,000 |
| writer_llm_cfg.json | 报告生成 | 8,000 |

### 切换模型

修改配置文件中的 `model` 字段：

```json
{
  "config": {
    "model": "doubao-seed-2-0-mini-260215",
    ...
  }
}
```

可用模型列表：
- `doubao-seed-2-0-pro-260215` - 旗舰级，复杂任务
- `doubao-seed-2-0-lite-260215` - 均衡型
- `doubao-seed-2-0-mini-260215` - 轻量型，高性价比
- `deepseek-v3-2-251201` - DeepSeek
- `kimi-k2-5-260127` - Kimi

## 🔌 扩展开发

### 接入真实企业 API

数据收集节点已预留 API 扩展接口，修改对应节点即可：

```python
# src/graphs/nodes/entcredit_node.py

def entcredit_node(state: EntcreditInput, config: RunnableConfig, runtime: Runtime[Context]) -> EntcreditOutput:
    """
    title: 工商信息收集
    desc: 收集企业工商注册信息（支持API扩展）
    integrations: 
    """
    ctx = runtime.context
    company_name = state.company_name
    
    # 方式1: 使用联网搜索（当前实现）
    search_result = _search_entcredit_info(company_name, ctx)
    
    # 方式2: 接入真实 API（取消注释并配置）
    # api_result = _call_entcredit_api(company_name, api_key="YOUR_API_KEY")
    
    return EntcreditOutput(entcredit_data=search_result)
```

### 添加新的数据源

1. 在 `state.py` 中定义新的状态字段
2. 创建新节点文件 `src/graphs/nodes/xxx_node.py`
3. 在 `graph.py` 中添加节点和边

## 📊 资源消耗

单次执行大致消耗：

| 资源 | 消耗量 |
|-----|-------|
| LLM 调用 | 3 次 |
| 输出 Token | ~12,000 |
| Web 搜索 | 3 次 |

## 📄 License

MIT License

## 🤝 Contributing

欢迎提交 Issue 和 Pull Request！
