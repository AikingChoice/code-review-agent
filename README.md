# Code Review Agent 🤖

基于 LangChain 的代码自动审查与修复 Agent。

## 架构

```
用户提交代码 → CodeReviewAgent
                   │
            ┌──────┴──────┐
            ▼              ▼
      ClaudeReviewTool  CodexFixTool
      (审查代码规范)    (执行代码修复)
            │              │
            └──────┬──────┘
                   ▼
            ChromaDB Memory
            (存储历史错误类型)
                   │
                   ▼
              审查报告 + 修复代码
```

## 快速开始

```bash
pip install -r requirements.txt
python examples/run_demo.py
```

## 项目结构

```
src/
├── agent/review_agent.py   # 主 Agent 编排逻辑
├── tools/
│   ├── codex_tool.py       # 封装 Codex CLI（执行代码修复）
│   └── claude_review_tool.py # 封装 Claude CLI（执行代码审查）
├── memory/chroma_store.py  # ChromaDB 向量记忆存储
└── main.py                 # 入口
```

## 使用场景

- 代码规范审查（PEP 8 / 自定义规范）
- 自动化代码修复建议
- 历史错误模式匹配与预防
