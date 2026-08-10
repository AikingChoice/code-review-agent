"""单元测试"""
import pytest
from src.tools.syntax_check import syntax_check_tool, check_python, check_javascript
from src.tools.security_scan import security_scan_tool, scan_sensitive
from src.agent.review_agent import CodeReviewAgent
from src.memory.history import ConversationMemory


class FakeResponse:
    def __init__(self, content: str):
        self.content = content


class FakeLLM:
    def __init__(self, content: str = ""):
        self.content = content
        self.calls = 0

    def invoke(self, prompt):
        self.calls += 1
        return FakeResponse(self.content)


class FailingLLM:
    def invoke(self, prompt):
        raise RuntimeError("provider unavailable")


class TestSyntaxCheck:
    """语法检查测试"""

    def test_python_syntax_error(self):
        """Python 语法错误检测"""
        code = "print 'hello'"  # 缺括号
        result = syntax_check_tool(code, "python")

        assert result["success"] is False
        assert len(result["issues"]) > 0
        assert result["issues"][0]["severity"] == "error"

    def test_python_ok(self):
        """正常代码"""
        code = "def add(a, b):\n    return a + b"
        result = syntax_check_tool(code, "python")

        assert result["success"] is True

    def test_js_console_warning(self):
        """JS console.log 警告"""
        code = 'console.log("debug")'
        result = syntax_check_tool(code, "javascript")

        assert result["warning_count"] > 0


class TestSecurityScan:
    """安全扫描测试"""

    def test_hardcoded_password(self):
        """硬编码密码检测"""
        code = 'password = "admin123"'
        result = scan_sensitive(code)

        assert len(result) > 0
        assert result[0]["severity"] == "high"

    def test_sql_injection(self):
        """SQL 注入检测"""
        code = 'sql = f"SELECT * FROM users WHERE id = {user_id}"'
        result = security_scan_tool(code)

        assert result["safe"] is False

    def test_parameterized_sql_is_safe(self):
        """参数化查询不应误报"""
        code = 'cursor.execute("SELECT * FROM users WHERE id = %s", (user_id,))'
        result = security_scan_tool(code)

        assert result["safe"] is True

    def test_safe_code(self):
        """安全代码"""
        code = """
import os
from pathlib import Path

def read_config():
    path = Path("config.json")
    return path.read_text()
"""
        result = security_scan_tool(code)

        assert result["safe"] is True


class TestMemory:
    """记忆模块测试"""

    def test_add_and_get(self):
        """添加和获取"""
        memory = ConversationMemory(max_history=3)
        memory.add("hello", "hi")

        context = memory.get_context()
        assert "hello" in context
        assert "hi" in context

    def test_max_history(self):
        """超出上限自动清理"""
        memory = ConversationMemory(max_history=2)
        memory.add("msg1", "reply1")
        memory.add("msg2", "reply2")
        memory.add("msg3", "reply3")

        context = memory.get_context()
        assert "msg1" not in context  # 最早的被清理
        assert "msg3" in context


class TestAgent:
    """Agent 测试（需要 API Key）"""

    def test_init(self):
        """初始化"""
        agent = CodeReviewAgent(
            model="deepseek/deepseek-chat",
            provider="deepseek"
        )

        assert agent.model == "deepseek/deepseek-chat"
        assert agent.memory is not None

    def test_detect_language(self):
        """语言检测"""
        agent = CodeReviewAgent()

        assert agent._detect_language("def foo(): pass") == "python"
        assert agent._detect_language("function foo() {}") == "javascript"
        assert agent._detect_language("fn main() {}") == "rust"

    def test_graph_runs_complete_review_pipeline(self):
        agent = CodeReviewAgent()
        agent._llm = FakeLLM()

        result = agent.review("def add(a, b):\n    return a + b")

        assert result["language"] == "python"
        assert "审查报告" in result["output"]
        assert agent._llm.calls == 1

    def test_no_fix_skips_fix_generation(self):
        agent = CodeReviewAgent()
        agent._llm = FakeLLM("1|1|warning|style|命名不清晰|使用描述性名称")

        result = agent.review("import os\n\ndef f():\n    return 1", need_fix=False)

        assert len(result["issues"]) == 1
        assert result["fixed_code"] == ""
        assert agent._llm.calls == 1

    def test_security_tool_is_part_of_graph(self):
        agent = CodeReviewAgent()
        agent._llm = FakeLLM()

        result = agent.review('password = "admin123"', need_fix=False)

        assert any(issue.get("category") == "sensitive-info" for issue in result["issues"])
        assert agent._llm.calls == 1

    def test_deepseek_configuration_uses_environment(self, monkeypatch):
        monkeypatch.setenv("DEEPSEEK_API_KEY", "test-key")
        monkeypatch.setenv("DEEPSEEK_BASE_URL", "https://example.invalid/v1")
        agent = CodeReviewAgent(
            model="deepseek/deepseek-chat",
            provider="deepseek",
        )

        llm = agent.llm

        assert llm.model_name == "deepseek-chat"
        assert llm.openai_api_base == "https://example.invalid/v1"
        assert llm.openai_api_key.get_secret_value() == "test-key"

    def test_deepseek_configuration_requires_api_key(self, monkeypatch):
        monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
        agent = CodeReviewAgent(model="deepseek-chat", provider="deepseek")

        with pytest.raises(ValueError, match="DEEPSEEK_API_KEY"):
            _ = agent.llm

    def test_llm_failure_keeps_deterministic_report(self):
        agent = CodeReviewAgent()
        agent._llm = FailingLLM()

        result = agent.review('password = "admin123"', need_fix=False)

        assert any(issue.get("category") == "sensitive-info" for issue in result["issues"])
        assert "降级状态" in result["output"]
        assert "provider unavailable" in result["output"]

    def test_missing_deepseek_key_keeps_deterministic_report(self, monkeypatch):
        monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
        agent = CodeReviewAgent(model="deepseek-chat", provider="deepseek")

        result = agent.review('password = "admin123"', need_fix=False)

        assert any(issue.get("category") == "sensitive-info" for issue in result["issues"])
        assert "降级状态" in result["output"]
        assert "DEEPSEEK_API_KEY" in result["output"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
