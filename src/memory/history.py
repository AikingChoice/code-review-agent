"""
对话历史记忆

简单实现：只保留最近 N 轮对话的文本
比 ChromaDB 轻量，适合实习生项目展示
"""


class ConversationMemory:
    """
    轻量级对话记忆

    只存储文本历史，不做向量检索
    对于 demo 和面试展示来说够用了
    """

    def __init__(self, max_history: int = 10):
        self.history = []
        self.max_history = max_history

    def add(self, user_msg: str, assistant_msg: str):
        """添加一轮对话"""
        self.history.append({
            "user": user_msg,
            "assistant": assistant_msg,
        })

        # 超过上限就删除最早的
        if len(self.history) > self.max_history:
            self.history.pop(0)

    def get_context(self) -> str:
        """
        获取历史上下文

        把对话拼接成字符串传给 LLM
        """
        if not self.history:
            return "（暂无历史记录）"

        lines = ["=== 最近对话历史 ==="]
        for i, msg in enumerate(self.history[-5:], 1):  # 只返回最近 5 轮
            lines.append(f"\n[{i}] 用户: {msg['user']}")
            lines.append(f"[{i}] 助手: {msg['assistant'][:200]}...")  # 截断避免太长

        return "\n".join(lines)

    def clear(self):
        """清空历史"""
        self.history = []

    def __len__(self):
        return len(self.history)