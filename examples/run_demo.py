"""快速体验 Code Review Agent 的完整流程。"""
import sys
sys.path.insert(0, "..")

from src.agent.review_agent import CodeReviewAgent

SAMPLE_CODE = '''def fetch_user(user_id):
    query = "SELECT * FROM users WHERE id = " + user_id
    return execute_query(query)

def save_data(data):
    f = open("/tmp/data.txt", "w")
    f.write(data)

def divide(a, b):
    return a / b
'''

def main():
    agent = CodeReviewAgent()
    print("=" * 50)
    print("待审查代码：")
    print(SAMPLE_CODE)
    print("=" * 50)

    result = agent.review_and_fix(SAMPLE_CODE)

    print("\n最终输出：")
    print(result.get("output", "（无输出）"))


if __name__ == "__main__":
    main()
