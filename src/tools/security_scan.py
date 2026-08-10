"""
安全扫描工具

检查常见的安全问题
"""
import ast
import re
from typing import Dict, Any, List


# 敏感信息模式
SENSITIVE_PATTERNS = [
    (r'password\s*=\s*["\'][^"\']+["\']', "硬编码密码", "high"),
    (r'api[_-]?key\s*=\s*["\'][^"\']+["\']', "硬编码 API Key", "high"),
    (r'secret\s*=\s*["\'][^"\']+["\']', "硬编码密钥", "high"),
    (r'token\s*=\s*["\'][^"\']+["\']', "硬编码 Token", "high"),
    (r'ak=["\'][a-zA-Z0-9]{16,}["\']', "疑似阿里云 AccessKey", "high"),
    (r'pk_live_[a-zA-Z0-9]{20,}', "Stripe Live Key", "critical"),
]

# SQL 注入风险
SQL_PATTERNS = [
    (r'execute\s*\(\s*f["\']', "SQL f-string 拼接", "high"),
    (r'cursor\.execute\s*\([^,)]+\+', "字符串拼接 SQL", "high"),
]

SQL_KEYWORDS = ("select ", "insert ", "update ", "delete ", "drop ", "alter ")

# 命令注入风险
CMD_PATTERNS = [
    (r'os\.system\s*\(', "os.system 调用", "high"),
    (r'subprocess\.(call|run|Popen)\s*\([^)]+\+', "命令注入风险", "high"),
    (r'eval\s*\(', "eval 调用", "high"),
]


def security_scan_tool(code: str, language: str = "python") -> Dict[str, Any]:
    """
    安全扫描

    Args:
        code: 待扫描的代码
        language: 语言类型

    Returns:
        安全报告
    """
    issues = []

    # 检查敏感信息
    issues.extend(scan_sensitive(code))

    # 检查注入风险
    if language == "python":
        issues.extend(scan_sql_injection(code))
        issues.extend(scan_cmd_injection(code))

    # 检查其他安全问题
    issues.extend(scan_other(code))

    return {
        "safe": len([i for i in issues if i["severity"] in ("high", "critical")]) == 0,
        "issues": issues,
        "risk_level": calculate_risk(issues),
    }


def scan_sensitive(code: str) -> List[Dict]:
    """扫描敏感信息"""
    issues = []
    lines = code.split("\n")

    for i, line in enumerate(lines, 1):
        for pattern, desc, severity in SENSITIVE_PATTERNS:
            if re.search(pattern, line, re.IGNORECASE):
                # 过滤掉注释
                if not line.strip().startswith("#") and not line.strip().startswith("//"):
                    issues.append({
                        "line": i,
                        "severity": severity,
                        "type": "security",
                        "category": "sensitive-info",
                        "message": f"发现 {desc}",
                        "suggestion": "使用环境变量或配置文件",
                    })

    return issues


def scan_sql_injection(code: str) -> List[Dict]:
    """扫描 Python 中通过 f-string 或字符串拼接动态构造 SQL 的风险。"""
    issues = []
    lines = code.split("\n")

    for i, line in enumerate(lines, 1):
        for pattern, desc, severity in SQL_PATTERNS:
            if re.search(pattern, line):
                issues.append({
                    "line": i,
                    "severity": severity,
                    "type": "security",
                    "category": "sql-injection",
                    "message": f"SQL {desc}",
                    "suggestion": "使用参数化查询",
                })

    # 语法树能识别先构造 SQL、后执行的写法，避免仅匹配 execute(...)。
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return issues

    reported_lines = {issue["line"] for issue in issues}
    for node in ast.walk(tree):
        if not isinstance(node, (ast.JoinedStr, ast.BinOp)):
            continue
        if isinstance(node, ast.BinOp) and not isinstance(node.op, ast.Add):
            continue

        static_text = " ".join(
            value.value.lower()
            for value in ast.walk(node)
            if isinstance(value, ast.Constant) and isinstance(value.value, str)
        )
        if not any(keyword in static_text for keyword in SQL_KEYWORDS):
            continue

        line_number = getattr(node, "lineno", 0)
        if line_number in reported_lines:
            continue
        reported_lines.add(line_number)
        issues.append({
            "line": line_number,
            "severity": "high",
            "type": "security",
            "category": "sql-injection",
            "message": "SQL 动态字符串拼接",
            "suggestion": "使用参数化查询",
        })

    return issues


def scan_cmd_injection(code: str) -> List[Dict]:
    """扫描命令注入风险"""
    issues = []
    lines = code.split("\n")

    for i, line in enumerate(lines, 1):
        for pattern, desc, severity in CMD_PATTERNS:
            if re.search(pattern, line):
                issues.append({
                    "line": i,
                    "severity": severity,
                    "type": "security",
                    "category": "command-injection",
                    "message": f"发现 {desc}",
                    "suggestion": "避免使用或严格校验输入",
                })

    return issues


def scan_other(code: str) -> List[Dict]:
    """其他安全问题"""
    issues = []
    lines = code.split("\n")

    for i, line in enumerate(lines, 1):
        # SSL 证书验证禁用
        if "verify=" in line.lower() and "false" in line.lower():
            issues.append({
                "line": i,
                "severity": "high",
                "type": "security",
                "category": "ssl",
                "message": "SSL 证书验证被禁用",
                "suggestion": "启用证书验证",
            })

        # 调试模式开启
        if "DEBUG = True" in line or "debug: true" in line.lower():
            issues.append({
                "line": i,
                "severity": "medium",
                "type": "security",
                "category": "config",
                "message": "调试模式可能泄露信息",
                "suggestion": "生产环境关闭调试模式",
            })

    return issues


def calculate_risk(issues: list) -> str:
    """计算风险等级"""
    critical = len([i for i in issues if i["severity"] == "critical"])
    high = len([i for i in issues if i["severity"] == "high"])
    medium = len([i for i in issues if i["severity"] == "medium"])

    if critical > 0:
        return "🔴 严重"
    if high > 0:
        return "🟠 高危"
    if medium > 0:
        return "🟡 中危"
    return "🟢 安全"
