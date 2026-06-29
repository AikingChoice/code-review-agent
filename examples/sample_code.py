"""故意有问题的示例代码，用于测试审查 Agent"""
import os


def calc(a, b):
    result = a + b
    print("结果是: ", result)  # Python 3 需要括号
    return result


def process_data(items):
    total = 0
    for i in range(len(items)):
        total = total + items[i]
    return total


def risky_function(x):
    if x == 0:
        return 0  # 防止除零
    return 1 / x


class DataProcessor:
    def __init__(self):
        self.data = []

    def add(self, item):
        self.data.append(item)


# 硬编码密码（危险）
api_key = "sk-1234567890abcdef"


def query_data(user_input):
    # SQL 注入风险
    sql = f"SELECT * FROM users WHERE name = '{user_input}'"
    return sql


if __name__ == "__main__":
    calc(1, 2)
    process_data([1, 2, 3])