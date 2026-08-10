"""
Code Review Agent - 基于 LangGraph 状态机

主要思路：
1. 分析代码类型和结构
2. 多维度审查（语法、安全、可读性、性能）
3. 生成修复建议
4. 支持对话历史记忆

状态流转：
analyze -> syntax_check -> review -> (fix) -> format -> END
"""
import os
from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, END
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv

from ..memory.history import ConversationMemory
from .nodes import (
    analyze_code,
    syntax_check,
    security_check,
    review_code,
    generate_fix,
    format_code,
    should_fix,
)
from .edges import route_next

load_dotenv()

# 定义 Agent 状态
class AgentState(TypedDict):
    messages: Annotated[list, lambda x, y: x + y]
    code: str
    language: str
    issues: list
    fixed_code: str
    output: str
    history: dict  # 记忆上下文
    need_fix: bool
    llm_error: str


class CodeReviewAgent:
    """代码审查 Agent，基于 LangGraph 状态机编排工具调用"""

    def __init__(self, model: str = "gpt-4o-mini", provider: str = "openai"):
        self.memory = ConversationMemory(max_history=10)
        self.model = model
        self.provider = provider
        self._llm = None
        self._graph = None
        self._build_graph()

    @property
    def llm(self):
        """懒加载 LLM"""
        if self._llm is None:
            if self.provider == "deepseek":
                api_key = os.getenv("DEEPSEEK_API_KEY")
                if not api_key:
                    raise ValueError("缺少 DEEPSEEK_API_KEY，请在 .env 中配置后重试")
                model_name = self.model.removeprefix("deepseek/")
                self._llm = ChatOpenAI(
                    model=model_name,
                    api_key=api_key,
                    base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
                    temperature=0.1,
                )
            else:
                self._llm = ChatOpenAI(
                    model=self.model,
                    temperature=0.1,
                )
        return self._llm

    def _build_graph(self):
        """构建状态机图"""
        graph = StateGraph(AgentState)

        # 注册节点
        graph.add_node("analyze", lambda state: analyze_code(state, None))
        graph.add_node("syntax_check", lambda state: syntax_check(state, None))
        graph.add_node("security_check", lambda state: security_check(state, None))
        graph.add_node("review", self._run_review_node)
        graph.add_node("fix", self._run_fix_node)
        graph.add_node("format", lambda state: format_code(state, None))

        # 起点
        graph.set_entry_point("analyze")

        graph.add_edge("analyze", "syntax_check")

        # 条件边
        graph.add_conditional_edges(
            "syntax_check",
            route_next,
            {
                "security": "security_check",
                "fix": "fix",
            }
        )

        graph.add_conditional_edges(
            "review",
            should_fix,
            {
                "fix": "fix",
                "format": "format",
            }
        )

        # 固定边
        graph.add_edge("security_check", "review")
        graph.add_edge("fix", "format")
        graph.add_edge("format", END)

        self._graph = graph.compile()

    def _run_review_node(self, state: AgentState) -> dict:
        try:
            llm = self.llm
        except Exception as exc:
            return {
                **state,
                "review_output": "",
                "llm_error": f"LLM 初始化不可用: {exc}",
            }
        return review_code(state, llm)

    def _run_fix_node(self, state: AgentState) -> dict:
        try:
            llm = self.llm
        except Exception as exc:
            return {
                **state,
                "fixed_code": state.get("code", ""),
                "llm_error": f"LLM 初始化不可用: {exc}",
            }
        return generate_fix(state, llm)

    def review(self, code: str, need_fix: bool = True) -> dict:
        """
        审查代码

        Args:
            code: 待审查的代码
            need_fix: 是否需要生成修复代码

        Returns:
            dict: 包含 issues、fixed_code、output 等
        """
        # 获取历史上下文
        history_context = self.memory.get_context()

        # 初始化状态
        initial_state = {
            "messages": [],
            "code": code,
            "language": self._detect_language(code),
            "issues": [],
            "fixed_code": "",
            "output": "",
            "history": {"context": history_context},
            "need_fix": need_fix,
            "llm_error": "",
        }

        # 执行图
        result = self._graph.invoke(initial_state)

        # 更新记忆
        self.memory.add(
            user_msg=f"审查代码 (语言: {result.get('language', 'unknown')})",
            assistant_msg=result.get("output", "")
        )

        return {
            "language": result.get("language"),
            "issues": result.get("issues", []),
            "fixed_code": result.get("fixed_code", ""),
            "output": result.get("output", ""),
        }

    def _detect_language(self, code: str) -> str:
        """简单检测代码语言"""
        code_lower = code.lower()
        if "import " in code_lower or "def " in code_lower:
            return "python"
        if "function" in code_lower or "const " in code_lower or "let " in code_lower:
            return "javascript"
        if "public class" in code_lower or "package " in code_lower:
            return "java"
        if "fn main" in code_lower or "println!" in code_lower:
            return "rust"
        return "unknown"

    def chat(self, user_input: str) -> str:
        """支持多轮对话"""
        history = self.memory.get_context()
        response = self.llm.invoke(
            f"历史上下文：\n{history}\n\n用户：{user_input}"
        )
        self.memory.add(user_input, response.content)
        return response.content


# 快捷函数
def quick_review(code: str, model: str = "gpt-4o-mini") -> dict:
    """快速审查代码"""
    agent = CodeReviewAgent(model=model)
    return agent.review(code)
