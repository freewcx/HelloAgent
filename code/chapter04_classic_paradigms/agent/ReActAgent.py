import re
from llm_client import HelloAgentsLLM
from tools import ToolExecutor, search


REACT_PROMPT_TEMPLATE = """
请注意，你是一个有能力调用外部工具的智能助手。

可用工具如下：
{tools}

请严格按照以下格式进行回应：

Thought: 你的思考过程，用于分析问题、拆解任务和规划下一步行动。
Action: 你决定采取的行动，必须是以下格式之一：
- `{{tool_name}}[{{tool_input}}]`：调用一个可用工具。
- `Finish[最终答案]`：当你认为已经获得最终答案时。
- 当你收集到足够的信息，能够回答用户的最终问题时，你必须在`Action:`字段后使用 `Finish[最终答案]` 来输出最终答案。


现在，请开始解决以下问题：
Question: {question}
History: {history}
"""


class ReActAgent:
    def __init__(self, llm_client: HelloAgentsLLM, tool_executor: ToolExecutor, max_steps: int = 5):
        self.llm_client = llm_client
        self.tool_executor = tool_executor
        self.max_steps = max_steps
        self.history = []

    def run(self, question: str):
        self.history = []
        current_step = 0

        while current_step < self.max_steps:
            current_step += 1
            print(f"\n--- 第 {current_step} 步 ---")

            tools_desc = self.tool_executor.getAvailableTools()
            # 模型通过工具调用生成的Observation观察结果在上一轮循环末尾会被 append()追加进history列表，
            # history列表会在下一轮的循环开始格式化以后再传递给大模型
            history_str = "\n".join(self.history) # 格式化（换行拼接列表字符串）历史记录
            # 格式化 prompt 模板，替换占位符，tools：可用工具描述 question：用户问题 history：历史记录
            prompt = REACT_PROMPT_TEMPLATE.format(tools=tools_desc, question=question, history=history_str)

            # 消息列表，包含用户问题和历史记录
            messages = [{"role": "user", "content": prompt}]
            # 调用大模型，将可用工具、问题、提示词封装成的提示词 prompt和角色封装成的消息列表作为参数传递给大模型
            response_text = self.llm_client.think(messages=messages)
            # 解析大模型返回的文本，提取 Thought 和 Action
            # 如果大模型返回的文本为None，说明解析失败，流程终止
            if not response_text:
                print("错误：LLM未能返回有效响应。")
                break

            thought, action = self._parse_output(response_text)
            if thought: print(f"🤔 思考: {thought}")
            if not action: print("警告：未能解析出有效的Action，流程终止。"); break

            if action.startswith("Finish"):
                # 如果是Finish指令，提取最终答案并结束
                final_answer = self._parse_action_input(action)
                print(f"🎉 最终答案: {final_answer}")
                return final_answer

            tool_name, tool_input = self._parse_action(action)
            if not tool_name or not tool_input:
                self.history.append("Observation: 无效的Action格式，请检查。");
                continue

            print(f"🎬 行动: {tool_name}[{tool_input}]")
            tool_function = self.tool_executor.getTool(tool_name)
            observation = tool_function(tool_input) if tool_function else f"错误：未找到名为 '{tool_name}' 的工具。"

            print(f"👀 观察: {observation}")
            self.history.append(f"Action: {action}")
            self.history.append(f"Observation: {observation}")

        print("已达到最大步数，流程终止。")
        return None

    def _parse_output(self, text: str):
        # Thought: 匹配到 Action: 或文本末尾
        thought_match = re.search(r"Thought:\s*(.*?)(?=\nAction:|$)", text, re.DOTALL)
        # Action: 匹配到文本末尾
        action_match = re.search(r"Action:\s*(.*?)$", text, re.DOTALL)
        thought = thought_match.group(1).strip() if thought_match else None
        action = action_match.group(1).strip() if action_match else None
        return thought, action

    def _parse_action(self, action_text: str):
        match = re.match(r"(\w+)\[(.*)\]", action_text, re.DOTALL)
        return (match.group(1), match.group(2)) if match else (None, None)

    def _parse_action_input(self, action_text: str):
        match = re.match(r"\w+\[(.*)\]", action_text, re.DOTALL)
        return match.group(1) if match else ""


if __name__ == '__main__':
    # 不传入参数则使用环境变量中的默认值，完成大模型客户端的实例化
    llm = HelloAgentsLLM()
    # 初始化工具执行器，用于调用外部工具
    tool_executor = ToolExecutor()
    # 搜索工具描述
    search_desc = "一个网页搜索引擎。当你需要回答关于时事、事实以及在你的知识库中找不到的信息时，应使用此工具。"
    # 注册搜索工具，将工具名、搜索工具描述、搜索工具函数作为参数传递给工具执行器注册
    tool_executor.registerTool("Search", search_desc, search)
    # 初始化ReAct智能体，将大模型客户端、工具执行器作为参数传递给ReAct智能体的实例化
    agent = ReActAgent(llm_client=llm, tool_executor=tool_executor)
    # 用户问题
    question = "华为最新的手机是哪一款？它的主要卖点是什么？"
    # 调用ReAct智能体，将用户问题作为参数传递给ReAct智能体的 run 方法
    # ReAct智能体会根据问题调用搜索工具，获取相关信息，最后根据相关信息生成最终答案
    agent.run(question)
