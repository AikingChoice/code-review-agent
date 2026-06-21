"""封装本地 Codex CLI 作为代码修复工具。"""
import subprocess
from langchain.tools import tool


@tool
def codex_fix_code(code: str, review_suggestions: str) -> str:
    """使用 Codex CLI 根据审查建议修复代码，返回修复后的代码。"""
    prompt = (
        f"原始代码：\n{code}\n\n"
        f"审查建议：\n{review_suggestions}\n\n"
        "请根据以上审查建议修复代码，只输出修复后的完整代码，不要额外说明。"
    )
    try:
        result = subprocess.run(
            ["codex", "-p", prompt],
            capture_output=True,
            text=True,
            timeout=120,
        )
        return result.stdout or result.stderr or "（无输出）"
    except subprocess.TimeoutExpired:
        return "修复超时"
    except FileNotFoundError:
        return "错误：未找到 Codex CLI，请确保已安装并配置"
