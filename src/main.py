"""
代码审查 Agent - 入口

用法：
    python src/main.py                    # 交互模式
    python src/main.py review_file.py     # 审查文件
    python src/main.py --code "print 123" # 审查代码片段
"""
import argparse
import sys
from pathlib import Path
from src.agent import CodeReviewAgent


def main():
    parser = argparse.ArgumentParser(description="代码审查 Agent")
    parser.add_argument("file", nargs="?", help="要审查的代码文件")
    parser.add_argument("--code", "-c", help="直接传入代码片段")
    parser.add_argument("--model", "-m", default="deepseek/deepseek-chat",
                        help="模型名称 (默认: deepseek/deepseek-chat)")
    parser.add_argument("--no-fix", action="store_true",
                        help="只审查不生成修复")
    args = parser.parse_args()

    # 获取代码
    if args.code:
        code = args.code
    elif args.file:
        path = Path(args.file)
        if not path.exists():
            print(f"❌ 文件不存在: {args.file}")
            sys.exit(1)
        code = path.read_text(encoding="utf-8")
        print(f"📄 读取文件: {args.file}")
    else:
        # 交互模式
        print("=" * 50)
        print("  代码审查 Agent (输入代码，Ctrl+D 结束)")
        print("=" * 50)
        code = sys.stdin.read()
        if not code.strip():
            print("❌ 没有输入代码")
            sys.exit(1)

    # 创建 Agent
    print(f"🤖 使用模型: {args.model}")
    agent = CodeReviewAgent(
        model=args.model,
        provider="deepseek" if "deepseek" in args.model else "openai"
    )

    # 审查
    print("\n⏳ 审查中...\n")
    result = agent.review(code, need_fix=not args.no_fix)

    # 输出结果
    print(result["output"])

    # 额外输出（安全扫描）
    from src.tools.security_scan import security_scan_tool
    security = security_scan_tool(code)
    print(f"\n🔒 安全扫描结果: {security['risk_level']}")
    if security["issues"]:
        print("\n安全问题：")
        for issue in security["issues"][:5]:  # 只显示前5个
            print(f"  - 第{issue['line']}行: {issue['message']}")


if __name__ == "__main__":
    main()