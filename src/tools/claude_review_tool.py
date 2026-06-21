"""封装 Claude CLI 作为代码审查工具。"""
import subprocess
import tempfile
from pathlib import Path
from langchain.tools import tool


@tool
def claude_review_code(code: str) -> str:
    """使用 Claude CLI 审查 Python 代码，返回审查报告。"""
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".py", delete=False, encoding="utf-8"
    ) as f:
        f.write(code)
        tmp_path = f.name

    try:
        result = subprocess.run(
            ["claude", "-p", f"请审查以下 Python 代码，指出代码规范问题、潜在 bug 和改进建议：\n\n{code}"],
            capture_output=True,
            text=True,
            timeout=120,
        )
        return result.stdout or result.stderr or "（无输出）"
    except subprocess.TimeoutExpired:
        return "审查超时"
    except FileNotFoundError:
        return "错误：未找到 Claude CLI，请确保已安装并配置"
    finally:
        Path(tmp_path).unlink(missing_ok=True)
