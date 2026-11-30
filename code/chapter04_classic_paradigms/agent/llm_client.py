import os
from openai import OpenAI
from dotenv import load_dotenv
from typing import List, Dict, Optional


#加载环境变量
load_dotenv()


class HelloAgentsLLM:
    """
    为本书 "Hello Agents" 定制的LLM客户端。
    它用于调用任何兼容OpenAI接口的服务，并默认使用流式响应。
    """

# 初始化自定类实例
    def __init__(self, model: str = None, apiKey: str = None, baseUrl: str = None, timeout: int = None):
        """
        初始化客户端。优先使用传入参数，如果未提供，则从环境变量加载。
        """
        self.model = model or os.getenv("LLM_MODEL_ID")
        apiKey = apiKey or os.getenv("LLM_API_KEY")
        baseUrl = baseUrl or os.getenv("LLM_BASE_URL")
        timeout = timeout or int(os.getenv("LLM_TIMEOUT", 60))

# 检查初始化的参数是否完整且非空
        if not all([self.model, apiKey, baseUrl]): #这里的 all() 是 Python 内置函数。用于判断一个可迭代对象中的元素是否全部为真值。
            raise ValueError("模型ID、API密钥和服务地址必须被提供或在.env文件中定义。")

# 创建 OpenAI 客户端实例
        self.client = OpenAI(api_key=apiKey, base_url=baseUrl, timeout=timeout)

# 把调用大模型与拿到响应的逻辑封装到think方法中，方便调用
    def think(self, messages: List[Dict[str, str]], temperature: float = 0) -> Optional[str]:
        """
        调用大语言模型进行思考，并返回其响应。
        """
        print(f"🧠 正在调用 {self.model} 模型...")
        try:
            # 通过OpenAI API调用大语言模型（传入初始化好的 OpenAI 客户端实例）
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature, # 控制采样随机性，具体支持情况取决于模型的实现
                stream=True,
            )

            # 处理流式响应
            print("✅ 大语言模型响应成功:")
            collected_content = []
            for chunk in response:
                if not chunk.choices:
                    continue
                content = chunk.choices[0].delta.content or ""
                print(content, end="", flush=True)
                collected_content.append(content)
            print()  # 在流式输出结束后换行
            return "".join(collected_content)

        except Exception as e:
            print(f"❌ 调用LLM API时发生错误: {e}")
            return None


# --- 客户端使用示例 ---
if __name__ == '__main__':
    try:
        llmClient = HelloAgentsLLM()

        exampleMessages = [
            {"role": "system", "content": "You are a helpful assistant that writes Python code."},
            {"role": "user", "content": "写一个快速排序算法"}
        ]

        print("--- 调用LLM ---")
        responseText = llmClient.think(exampleMessages)
        if responseText:
            print("\n\n--- 完整模型响应 ---")
            print(responseText)

    except ValueError as e:
        print(e)

