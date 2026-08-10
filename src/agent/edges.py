"""
边路由逻辑

决定状态机中节点之间的流转
"""


def route_next(state: dict) -> str:
    """
    语法检查后的路由

    Returns:
        "security": 继续执行安全扫描
        "fix": 语法有问题，跳到修复
    """
    issues = state.get("issues", [])
    has_syntax_errors = any(
        i.get("type") == "syntax" and i.get("severity") == "error"
        for i in issues
    )

    if has_syntax_errors and state.get("need_fix", True):
        return "fix"
    return "security"
