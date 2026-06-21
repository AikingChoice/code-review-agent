"""入口：接收文件或直接输入代码，执行审查与修复。"""
import argparse
import sys
from pathlib import Path
from src.agent.review_agent import CodeReviewAgent


def read_code(path: str) -> str:
    p = Path(path)
    if not p.exists():
        print(f"文件不存在：{path}")
        sys.exit(1)
    return p.read_text(encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="Code Review Agent")
    parser.add_argument("file", nargs="?", help="要审查的代码文件路径")
    parser.add_argument("--model", default="qwen2.5:7b", help="本地模型名称")
    args = parser.parse_args()

    if args.file:
        code = read_code(args.file)
    else:
        code = sys.stdin.read()
        if not code:
            print("请通过文件参数或管道传入代码。")
            sys.exit(1)

    agent = CodeReviewAgent(model=args.model)
    result = agent.review_and_fix(code)
    print("\n=== 审查报告 ===")
    print(result.get("output", "（无输出）"))


if __name__ == "__main__":
    main()
