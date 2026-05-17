# CodeEvolver Agent

基于 Multi-Agent 架构的**增量式代码演进与技术债治理系统**。

## 系统架构

```
┌─────────────────────────────────────────────────────────┐
│                    Orchestrator                          │
│              (任务调度与流程编排)                          │
├──────────┬──────────┬───────────┬───────────────────────┤
│ Planning │ Context  │ Refactor  │     Validation        │
│  Agent   │  Agent   │  Agent    │      Agent            │
│          │          │           │                       │
│ 任务拆解  │ 上下文    │ 重构方案   │ 测试/类型检查/Lint     │
│ 风险评估  │ 记忆检索  │ 代码生成   │ 回归验证/依赖分析      │
└──────────┴──────────┴───────────┴───────────────────────┘
        │                              │
        ▼                              ▼
   Git History                   Unit Tests
   PR Reviews                    Type Check
   Error Logs                    Lint Rules
   Call Chains                   Dep Analysis
```

## 核心模块

| 模块 | 职责 |
|------|------|
| `PlanningAgent` | 根据仓库结构自动拆解治理任务，评估改动风险 |
| `ContextAgent` | 动态检索历史 PR、编码规范、相似模块，构建长期上下文 |
| `RefactorAgent` | 基于 CoT 生成重构方案：解耦、抽象、去重 |
| `ValidationAgent` | 执行测试、类型检查、Lint、依赖冲突分析、回归验证 |
| `Orchestrator` | 协调各 Agent，管理任务队列，拆分可回滚 PR |
| `VectorIndex` | 分层向量索引，模块级语义切片，RAG 动态检索 |
| `SummaryCache` | 代码摘要缓存，降低重复分析的 token 消耗 |

## 快速开始

```bash
# 安装依赖
pip install -r requirements.txt

# 配置
cp config.example.yaml config.yaml
# 编辑 config.yaml 填入 LLM API Key 等配置

# 运行
python -m code_evolver run --repo /path/to/your/repo

# 仅分析（不自动提交）
python -m code_evolver analyze --repo /path/to/your/repo --report report.json
```

## 配置说明

```yaml
llm:
  provider: openai          # openai / anthropic / custom
  api_key: ${LLM_API_KEY}
  model: gpt-4o
  max_tokens: 4096

agents:
  planning:
    max_tasks_per_run: 10
    risk_threshold: 0.7
  context:
    index_backend: faiss
    cache_ttl_hours: 24
    max_context_tokens: 128000
  refactor:
    strategy: incremental   # incremental / batch
    max_files_per_pr: 5
    chain_of_thought: true
  validation:
    run_tests: true
    run_lint: true
    run_type_check: true
    timeout_seconds: 300

git:
  auto_commit: false
  branch_prefix: "evolver/"
  pr_auto_create: true

vector:
  backend: faiss
  embedding_model: text-embedding-3-small
  chunk_size: 512
  overlap: 64
```

## 项目结构

```
code-evolver-agent/
├── README.md
├── requirements.txt
├── config.example.yaml
├── setup.py
├── code_evolver/
│   ├── __init__.py
│   ├── __main__.py
│   ├── orchestrator.py        # 任务调度与流程编排
│   ├── config.py              # 配置加载
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── base.py            # Agent 基类
│   │   ├── planning.py        # Planning Agent
│   │   ├── context.py         # Context Agent
│   │   ├── refactor.py        # Refactor Agent
│   │   └── validation.py      # Validation Agent
│   ├── index/
│   │   ├── __init__.py
│   │   ├── vector_store.py    # 分层向量索引
│   │   ├── summarizer.py      # 代码摘要生成
│   │   └── chunker.py         # 语义切片
│   ├── analysis/
│   │   ├── __init__.py
│   │   ├── git_history.py     # Git 历史分析
│   │   ├── code_health.py     # 代码健康度建模
│   │   ├── dependency.py      # 依赖分析
│   │   └── coupling.py        # 耦合度分析
│   ├── output/
│   │   ├── __init__.py
│   │   ├── pr_generator.py    # PR 自动生成
│   │   └── report.py          # 分析报告生成
│   └── utils/
│       ├── __init__.py
│       ├── llm_client.py      # LLM 调用封装
│       ├── git_client.py      # Git 操作封装
│       └── logger.py          # 日志
└── tests/
    ├── __init__.py
    ├── test_planning.py
    ├── test_context.py
    ├── test_refactor.py
    └── test_validation.py
```

## 技术特点

- **增量分析**：基于 Git diff，仅分析变更文件及其影响范围
- **长上下文记忆**：分层向量索引 + 摘要缓存，解决大仓库上下文丢失
- **可回滚 PR**：自动拆分为小型 PR，每个 PR 独立可回滚
- **多维验证**：测试 + 类型检查 + Lint + 依赖冲突 + 回归验证
- **Token 优化**：智能缓存与摘要机制，日均 token 消耗可控

## License

MIT
