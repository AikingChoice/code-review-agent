"""
LangGraph 节点定义

每个节点负责一个具体任务：
- analyze: 分析代码类型和结构
- syntax_check: 语法检查
- review: 多维度审查
- generate_fix: 生成修复代码
- format_code: 格式化代码
"""
import re
import ast
import subprocess
from typing import Dict, Any

from ..tools.security_scan import security_scan_tool


def analyze_code(state: Dict[str, Any], llm: Any) -> Dict[str, Any]:
    """
    分析代码类型和基本结构

    Args:
        state: 当前状态
        llm: LLM 实例

    Returns:
        更新后的状态
    """
    code = state.get("code", "")
    language = detect_language(code)

    # 简单统计
    lines = code.strip().split("\n")
    stats = {
        "total_lines": len(lines),
        "code_lines": len([l for l in lines if l.strip() and not l.strip().startswith("#")]),
        "comment_lines": len([l for l in lines if l.strip().startswith("#") or l.strip().startswith("//")]),
    }

    # 尝试提取关键结构
    structures = extract_structures(code, language)

    return {
        **state,
        "language": language,
        "stats": stats,
        "structures": structures,
        "messages": state.get("messages", []) + [
            {"role": "system", "content": f"已分析代码：{language}，{stats['total_lines']}行"}
        ]
    }


def syntax_check(state: Dict[str, Any], llm: Any) -> Dict[str, Any]:
    """
    检查语法错误

    Args:
        state: 当前状态
        llm: LLM 实例

    Returns:
        更新后的状态
    """
    code = state.get("code", "")
    language = state.get("language", "unknown")
    issues = state.get("issues", [])

    syntax_issues = []

    if language == "python":
        syntax_issues = check_python_syntax(code)
    elif language == "javascript":
        syntax_issues = check_js_syntax_quick(code)
    # 其他语言用 LLM 检查

    if syntax_issues:
        for issue in syntax_issues:
            issues.append({
                "type": "syntax",
                "severity": "error",
                "line": issue.get("line"),
                "message": issue.get("message"),
                "suggestion": issue.get("fix", ""),
            })

    return {
        **state,
        "issues": issues,
        "syntax_checked": True,
        "messages": state.get("messages", []) + [
            {"role": "system", "content": f"语法检查完成，发现 {len(syntax_issues)} 个问题"}
        ]
    }


def security_check(state: Dict[str, Any], llm: Any) -> Dict[str, Any]:
    """运行确定性安全扫描，并把结果写入统一问题列表。"""
    result = security_scan_tool(
        state.get("code", ""),
        state.get("language", "unknown"),
    )
    issues = list(state.get("issues", []))
    issues.extend(result["issues"])

    return {
        **state,
        "issues": issues,
        "security_risk": result["risk_level"],
        "messages": state.get("messages", []) + [{
            "role": "system",
            "content": f"安全扫描完成，发现 {len(result['issues'])} 个问题",
        }],
    }


def review_code(state: Dict[str, Any], llm: Any) -> Dict[str, Any]:
    """
    多维度代码审查

    检查：安全性、可读性、性能、最佳实践
    """
    code = state.get("code", "")
    issues = state.get("issues", [])
    language = state.get("language", "python")

    prompt = f"""你是代码审查助手，审查以下 {language} 代码。

审查维度：
1. 安全性（SQL注入、XSS、密码硬编码等）
2. 可读性（命名规范、注释质量）
3. 性能（循环优化、内存泄漏）
4. 最佳实践（异常处理、资源管理）

只返回发现的问题列表，格式：
问题编号|行号|严重程度|类型|描述|建议

示例：
1|23|warning|security|硬编码密码|使用环境变量
2|45|error|readability|变量命名模糊|改用描述性名称

代码：
```{language}
{code}
```"""

    try:
        response = llm.invoke(prompt)
        content = response.content if hasattr(response, "content") else str(response)
    except Exception as exc:
        error_message = f"LLM 审查不可用: {exc}"
        return {
            **state,
            "review_output": "",
            "llm_error": error_message,
            "messages": state.get("messages", []) + [{
                "role": "system",
                "content": f"{error_message}，已保留本地语法与安全扫描结果",
            }],
        }

    # 解析 LLM 返回的问题列表
    parsed_issues = parse_issues(content)
    issues.extend(parsed_issues)

    return {
        **state,
        "issues": issues,
        "review_output": content,
        "messages": state.get("messages", []) + [
            {"role": "assistant", "content": f"审查完成，发现 {len(parsed_issues)} 个问题"}
        ]
    }


def generate_fix(state: Dict[str, Any], llm: Any) -> Dict[str, Any]:
    """
    根据审查结果生成修复代码
    """
    code = state.get("code", "")
    issues = state.get("issues", [])
    language = state.get("language", "python")

    # 筛选需要修复的问题
    fixable_issues = [i for i in issues if i.get("severity") in ("error", "warning")]

    if not fixable_issues:
        return {**state, "fixed_code": code}

    issues_text = "\n".join([
        f"- 第{issue.get('line', '?')}行: {issue['message']} → {issue.get('suggestion', '请修复')}"
        for issue in fixable_issues
    ])

    prompt = f"""根据以下审查意见修复代码，只输出修复后的完整代码：

待修复代码：
```{language}
{code}
```

问题列表：
{issues_text}

要求：
1. 只输出修复后的代码，不要解释
2. 保持原有逻辑不变
3. 代码要完整可运行"""

    try:
        response = llm.invoke(prompt)
        content = response.content if hasattr(response, "content") else str(response)
    except Exception as exc:
        return {
            **state,
            "fixed_code": code,
            "llm_error": f"LLM 修复不可用: {exc}",
            "messages": state.get("messages", []) + [{
                "role": "system",
                "content": "LLM 修复不可用，返回原始代码并保留确定性检查结果",
            }],
        }

    # 提取代码块
    fixed_code = extract_code_block(content, language)

    return {
        **state,
        "fixed_code": fixed_code or code,
        "messages": state.get("messages", []) + [
            {"role": "assistant", "content": "已生成修复代码"}
        ]
    }


def format_code(state: Dict[str, Any], llm: Any) -> Dict[str, Any]:
    """
    格式化代码并生成最终报告
    """
    code = state.get("code", "")
    fixed_code = state.get("fixed_code", code)
    issues = state.get("issues", [])
    language = state.get("language", "unknown")

    # 生成报告
    error_count = len([i for i in issues if i.get("severity") == "error"])
    warning_count = len([i for i in issues if i.get("severity") == "warning"])
    llm_status = (
        f"\n**降级状态**: {state['llm_error']}。以下报告仍包含本地确定性检查结果。\n"
        if state.get("llm_error")
        else ""
    )

    report = f"""
## 审查报告

**语言**: {language}
**问题统计**: ❌ {error_count} 个错误 | ⚠️ {warning_count} 个警告
{llm_status}

### 问题详情

{format_issues_list(issues)}

---
### 修复后代码

```{language}
{fixed_code}
```
"""

    return {
        **state,
        "output": report,
        "messages": state.get("messages", []) + [
            {"role": "assistant", "content": report}
        ]
    }


def should_fix(state: Dict[str, Any]) -> str:
    """
    判断是否需要生成修复代码

    Returns:
        "fix" if there are issues, "format" otherwise
    """
    if not state.get("need_fix", True):
        return "format"

    if state.get("llm_error"):
        return "format"

    issues = state.get("issues", [])
    has_issues = any(i.get("severity") in ("error", "warning") for i in issues)
    return "fix" if has_issues else "format"


# ========== 辅助函数 ==========

def detect_language(code: str) -> str:
    """检测代码语言"""
    code_lower = code.lower()
    if "import " in code_lower or "def " in code_lower or "class " in code_lower:
        return "python"
    if "function" in code_lower or "const " in code_lower or "let " in code_lower:
        return "javascript"
    if "public class" in code_lower or "package " in code_lower:
        return "java"
    if "fn main" in code_lower or "println!" in code_lower:
        return "rust"
    if "#include" in code_lower:
        return "c"
    return "unknown"


def extract_structures(code: str, language: str) -> dict:
    """提取代码结构信息"""
    structures = {
        "functions": [],
        "classes": [],
        "imports": [],
    }

    if language == "python":
        try:
            tree = ast.parse(code)
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    structures["functions"].append(node.name)
                elif isinstance(node, ast.ClassDef):
                    structures["classes"].append(node.name)
                elif isinstance(node, ast.Import):
                    structures["imports"].extend([a.name for a in node.names])
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        structures["imports"].append(node.module)
        except SyntaxError:
            pass

    return structures


def check_python_syntax(code: str) -> list:
    """检查 Python 语法"""
    issues = []
    lines = code.split("\n")

    # 基本检查
    for i, line in enumerate(lines, 1):
        # 检查常见问题
        if "print " in line and not line.strip().startswith("#"):
            # Python 3 建议用 print()
            if "(" not in line:
                issues.append({
                    "line": i,
                    "message": "print 语句缺少括号 (Python 3 语法)",
                    "fix": f"print('{line.strip()[6:].strip()}')",
                })

        # 检查未使用的变量
        if re.match(r'^\s*_\s*=\s*.+', line) or re.match(r'^\s*\w+\s*=\s*.+', line):
            var_name = line.split("=")[0].strip()
            if var_name.startswith("_"):
                continue

    # 用 AST 检查
    try:
        ast.parse(code)
    except SyntaxError as e:
        issues.append({
            "line": e.lineno or 1,
            "message": f"语法错误: {e.msg}",
            "fix": "请检查语法",
        })

    return issues


def check_js_syntax_quick(code: str) -> list:
    """快速检查 JS 语法问题"""
    issues = []
    lines = code.split("\n")

    for i, line in enumerate(lines, 1):
        # 检查 console.log vs 正式环境
        if "console.log" in line and "debug" not in line.lower():
            issues.append({
                "line": i,
                "message": "生产代码中发现 console.log",
                "severity": "warning",
                "fix": "移除或用日志框架替代",
            })

        # 检查 ==
        if "==" in line and "===" not in line and '"' not in line.split("==")[0]:
            issues.append({
                "line": i,
                "message": "建议使用 === 替代 ==",
                "fix": line.replace("==", "==="),
            })

    return issues


def parse_issues(content: str) -> list:
    """解析 LLM 返回的问题列表"""
    issues = []
    lines = content.strip().split("\n")

    for line in lines:
        if "|" in line:
            parts = line.split("|")
            if len(parts) >= 5:
                try:
                    issue = {
                        "line": int(parts[1].strip()) if parts[1].strip().isdigit() else 0,
                        "severity": parts[2].strip(),
                        "type": parts[3].strip(),
                        "message": parts[4].strip(),
                        "suggestion": parts[5].strip() if len(parts) > 5 else "",
                    }
                    issues.append(issue)
                except (ValueError, IndexError):
                    pass

    return issues


def extract_code_block(content: str, language: str) -> str:
    """从响应中提取代码块"""
    pattern = rf"```{language}\s*\n(.*?)```"
    match = re.search(pattern, content, re.DOTALL)
    if match:
        return match.group(1).strip()

    # 尝试无语言标记
    pattern = r"```\s*\n(.*?)```"
    match = re.search(pattern, content, re.DOTALL)
    if match:
        return match.group(1).strip()

    return content.strip()


def format_issues_list(issues: list) -> str:
    """格式化问题列表"""
    if not issues:
        return "✅ 未发现问题"

    lines = []
    for i, issue in enumerate(issues, 1):
        emoji = "❌" if issue.get("severity") == "error" else "⚠️"
        line_info = f"第{issue.get('line', '?')}行" if issue.get("line") else "未知行"
        suggestion = issue.get("suggestion", "")
        suggestion_text = f" → {suggestion}" if suggestion else ""

        lines.append(f"{i}. {emoji} **{line_info}** [{issue.get('type', 'general')}] {issue.get('message', '')}{suggestion_text}")

    return "\n".join(lines)
