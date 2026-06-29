"""
语法检查工具

作为 LangGraph 的工具节点，或独立使用
"""
import ast
import re
from typing import Dict, Any


def syntax_check_tool(code: str, language: str = "python") -> Dict[str, Any]:
    """
    检查代码语法

    Args:
        code: 待检查的代码
        language: 语言类型

    Returns:
        包含错误列表的字典
    """
    issues = []

    if language == "python":
        issues = check_python(code)
    elif language == "javascript":
        issues = check_javascript(code)

    return {
        "success": len(issues) == 0,
        "issues": issues,
        "error_count": len([i for i in issues if i["severity"] == "error"]),
        "warning_count": len([i for i in issues if i["severity"] == "warning"]),
    }


def check_python(code: str) -> list:
    """检查 Python 代码"""
    issues = []

    # 1. AST 语法检查
    try:
        ast.parse(code)
    except SyntaxError as e:
        issues.append({
            "line": e.lineno,
            "severity": "error",
            "type": "syntax",
            "message": f"语法错误: {e.msg}",
        })

    # 2. 常见问题检查
    lines = code.split("\n")
    for i, line in enumerate(lines, 1):
        stripped = line.strip()

        # print 语句没有括号
        if stripped.startswith("print ") and not "(" in stripped:
            issues.append({
                "line": i,
                "severity": "error",
                "type": "syntax",
                "message": "print 缺少括号",
                "fix": "使用 print() 函数",
            })

        # tab 和空格混用
        if "\t" in line and "    " in line:
            issues.append({
                "line": i,
                "severity": "warning",
                "type": "style",
                "message": "混用 tab 和空格",
            })

        # 行太长
        if len(line) > 120:
            issues.append({
                "line": i,
                "severity": "warning",
                "type": "style",
                "message": f"行长度 {len(line)} 超过 120 字符",
            })

        # TODO 注释
        if "TODO" in line or "FIXME" in line:
            issues.append({
                "line": i,
                "severity": "info",
                "type": "note",
                "message": "存在未完成的 TODO/FIXME",
            })

    return issues


def check_javascript(code: str) -> list:
    """检查 JavaScript 代码"""
    issues = []

    lines = code.split("\n")
    for i, line in enumerate(lines, 1):
        stripped = line.strip()

        # console.log 在生产代码
        if "console.log" in line:
            issues.append({
                "line": i,
                "severity": "warning",
                "type": "best-practice",
                "message": "生产代码中存在 console.log",
            })

        # == 而非 ===
        if "==" in line and "===" not in line and '"' not in line.split("==")[0]:
            issues.append({
                "line": i,
                "severity": "warning",
                "type": "style",
                "message": "建议使用 === 替代 ==",
            })

        # 未使用的变量
        match = re.search(r'(?:const|let|var)\s+(\w+)', line)
        if match:
            var_name = match.group(1)
            if var_name.startswith("_"):
                issues.append({
                    "line": i,
                    "severity": "info",
                    "type": "note",
                    "message": f"变量 {var_name} 未被使用",
                })

    return issues