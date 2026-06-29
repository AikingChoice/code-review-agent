"""
演示脚本

展示 Agent 的基本用法
"""
from src.agent import CodeReviewAgent


def demo_basic():
    """基础用法演示"""
    print("=" * 50)
    print("  基础用法演示")
    print("=" * 50)

    code = '''
def add(a, b):
    return a + b

def calculate(items):
    total = 0
    for i in range(len(items)):
        total = total + items[i]
    print "result:", total
    return total
'''

    # 创建 Agent（使用 DeepSeek）
    agent = CodeReviewAgent(
        model="deepseek/deepseek-chat",
        provider="deepseek"
    )

    # 审查代码
    result = agent.review(code)

    print("\n审查结果：")
    print(result["output"])


def demo_security():
    """安全扫描演示"""
    print("\n" + "=" * 50)
    print("  安全扫描演示")
    print("=" * 50)

    code = '''
import os

# 硬编码密码（危险）
password = "admin123"

# SQL 注入风险
def query_user(user_id):
    sql = f"SELECT * FROM users WHERE id = {user_id}"
    return sql

# 命令注入
def run_cmd(cmd):
    os.system(cmd + " && echo done")
'''

    from src.tools.security_scan import security_scan_tool

    result = security_scan_tool(code)
    print(f"\n🔒 安全扫描结果: {result['risk_level']}")
    print(f"\n发现问题 {len(result['issues'])} 个：")
    for issue in result["issues"]:
        print(f"  - 第{issue['line']}行 [{issue['severity']}] {issue['message']}")


def demo_memory():
    """记忆功能演示"""
    print("\n" + "=" * 50)
    print("  多轮对话演示")
    print("=" * 50)

    agent = CodeReviewAgent(
        model="deepseek/deepseek-chat",
        provider="deepseek"
    )

    # 第一轮
    print("\n[你]: 帮我审查这段代码")
    result1 = agent.review("def foo(x): return x + 1")
    print(f"[Agent]: 发现 {len(result1['issues'])} 个问题")

    # 第二轮（Agent 会记住上下文）
    print("\n[你]: 用 JavaScript 重写一遍")
    response = agent.chat("用 JavaScript 重写一遍")
    print(f"[Agent]: {response[:200]}...")


if __name__ == "__main__":
    demo_basic()
    demo_security()
    demo_memory()