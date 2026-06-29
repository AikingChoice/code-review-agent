"""单元测试"""
import pytest
from src.tools.syntax_check import syntax_check_tool, check_python, check_javascript
from src.tools.security_scan import security_scan_tool, scan_sensitive
from src.agent.review_agent import CodeReviewAgent
from src.memory.history import ConversationMemory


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


if __name__ == "__main__":
    pytest.main([__file__, "-v"])