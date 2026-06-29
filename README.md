# Code Review Agent 🤖

写代码的时候，最烦的就是切来切去看报错。

干脆写了个 Agent，丢给它文件，它帮你把问题找出来，严重的顺手修了。

## 能干啥

- 🔍 **语法检查** - 基础的语法错误不用等 IDE 提示
- 🛡️ **安全扫描** - 扫一眼有没有硬编码密码、SQL 注入这种
- 📝 **代码审查** - 从可读性、性能、最佳实践角度挑毛病
- 🔧 **生成修复** - 有问题的话直接给你改好的代码
- 💬 **多轮对话** - 问它"这个函数能不能优化"之类的

## 快速跑起来

```bash
# 克隆
git clone https://github.com/AikingChoice/code-review-agent.git
cd code-review-agent

# 安装依赖
pip install -r requirements.txt

# 配置 API Key
cp .env.example .env
# 打开 .env，填入 DEEPSEEK_API_KEY

# 跑一下试试
python examples/demo.py
```

或者审查自己的代码：

```bash
# 审查文件
python src/main.py your_code.py

# 审查代码片段
python src/main.py --code "def foo(x): return x+1"
```

## 效果长这样

```
⏳ 审查中...

## 审查报告

**语言**: python
**问题统计**: ❌ 1 个错误 | ⚠️ 2 个警告

### 问题详情

1. ❌ **第5行** [syntax] print 缺少括号 (Python 3 语法)
2. ⚠️ **第12行** [security] 硬编码密码 → 使用环境变量
3. ⚠️ **第15行** [style] SQL f-string 拼接 → 使用参数化查询

---
### 修复后代码

```python
import os

def calc(a, b):
    result = a + b
    print(f"结果是: {result}")  # 已修复
    return result
...
```
```

## 踩过的坑

**LangChain → LangGraph**

一开始用的是 LangChain 的 Agent，发现状态管理太黑盒。后来看到 LangGraph 的状态机，把工具调用拆成节点，调试的时候能直接看到走到哪一步了，改起来舒服多了。

**API 选择**

试过 Claude Code 和 OpenAI Code Review，效果都不错。但调用成本太高，后来切到 DeepSeek，便宜够用，适合自己练手。

**Python 语法检查**

用 AST 检查语法错误，比正则靠谱。但还是要做兜底，不然 LLM 返回格式错了会崩。

## 技术栈

| 用途 | 技术 |
|------|------|
| Agent 框架 | LangGraph |
| LLM 调用 | LangChain OpenAI |
| 模型 | DeepSeek / GPT-4o-mini |

## 面试能聊的点

- **状态机设计**：为什么用 LangGraph 而不是直接 if-else
- **工具编排**：每个工具职责单一，通过状态流转组合
- **记忆管理**：短期记忆用 list 存，长期记忆还没做（留的坑）
- **安全扫描**：正则匹配 + LLM 双层检查

## TODO

- [ ] MCP 协议支持
- [ ] 支持 JavaScript/TypeScript
- [ ] Web 界面（Streamlit/Gradio）
- [ ] CI/CD 集成

---

有问题或者想法欢迎提 Issue 👋