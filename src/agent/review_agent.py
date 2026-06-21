"""CodeReviewAgent：编排审查→记忆→修复的完整流程。"""
from langchain.agents import create_tool_calling_agent, AgentExecutor
from langchain.prompts import ChatPromptTemplate
from langchain_community.chat_models import ChatOllama

from src.tools.claude_review_tool import claude_review_code
from src.tools.codex_tool import codex_fix_code
from src.memory.chroma_store import CodeReviewMemory


class CodeReviewAgent:
    """代码审查与修复 Agent。"""

    def __init__(self, model: str = "qwen2.5:7b"):
        self.llm = ChatOllama(model=model, temperature=0.1)
        self.memory = CodeReviewMemory()
        self.tools = [claude_review_code, codex_fix_code]
        self.agent = self._build_agent()

    def _build_agent(self):
        prompt = ChatPromptTemplate.from_messages([
            ("system", "你是代码审查助手。按顺序：先用 claude_review_code 审查代码，"
                       "再用 codex_fix_code 根据审查结果修复代码。最后给出总结。"),
            ("human", "{input}"),
            ("placeholder", "{agent_scratchpad}"),
        ])
        agent = create_tool_calling_agent(self.llm, self.tools, prompt)
        return AgentExecutor(agent=agent, tools=self.tools, verbose=True)

    def review_and_fix(self, code: str) -> dict:
        """对一段代码执行审查→修复流程。"""
        # 先查历史相似错误
        similar = self.memory.query_similar_errors(code)
        history_hint = ""
        if similar:
            history_hint = "历史相似错误提醒：\n" + "\n".join(
                f"- [{e['error_type']}] {e['suggestion']}" for e in similar
            )

        result = self.agent.invoke({
            "input": f"{history_hint}\n\n待审查代码：\n{code}" if history_hint else f"待审查代码：\n{code}"
        })
        return result
