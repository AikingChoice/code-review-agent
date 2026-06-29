"""
边路由逻辑

决定状态机中节点之间的流转
"""


def route_next(state: dict) -> str:
    """
    语法检查后的路由

    Returns:
        "review": 语法没问题，继续审查
        "fix": 语法有问题，跳到修复
    """
    issues = state.get("issues", [])
    has_syntax_errors = any(
        i.get("type") == "syntax" and i.get("severity") == "error"
        for i in issues
    )

    if has_syntax_errors:
        return "fix"
    return "review"