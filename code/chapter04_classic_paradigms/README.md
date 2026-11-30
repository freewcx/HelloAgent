# 第四章：智能体经典范式构建

教程对应章节：[第四章](https://datawhalechina.github.io/hello-agents/#/chapter4/)（官方配套代码 `code/chapter4/`）

| 文件 | 对应小节 | 说明 |
|---|---|---|
| `agent/llm_client.py` | 4.1.3 | `HelloAgentsLLM`：统一 LLM 客户端封装，读取 `.env` 的 `LLM_*` 变量，`think()` 流式调用 |
| `tools.py` | 4.2 | 工具定义（SerpApi 搜索 / ToolExecutor），待添加 |
| `ReAct.py` | 4.3 | ReAct 范式，待添加 |
| `Plan_and_solve.py` | 4.4 | Plan-and-Solve 范式，待添加 |
| `Reflection.py` | 4.5 | Reflection 范式，待添加 |



## 备注

- 环境变量统一用 `LLM_API_KEY` / `LLM_MODEL_ID` / `LLM_BASE_URL` / `LLM_TIMEOUT`，与教程一致；模板见根目录 `.env.example`。
- 教程 4.2 的搜索工具默认用 SerpApi；第一章案例用的是 Tavily，实现 `tools.py` 时二选一。


回顾整个程序，重点掌握以下三个机制。

机制一：通过文本协议让模型选择工具

模型按照提示词的规定格式生成文本。 Python 再通过正则表达式提取出 tool_name和tool_input。
再由 python 程序完成工具调用，获取工具的输出。

机制二：通过 Observation实现反馈

工具返回的结果不会自动被大模型知道。
大模型需要通过 Observation 来获取工具的输出。
因此需要把observation 放进 历史上下文history 中。`self.history.append(f"Observation: {observation}")`
然后在下一轮把历史记录放进提示词中。

机制三：通过 Finish 实现自主终止

模型负责判断任务是否完成，按照提示词的约定在任务完成时，输出 Finish 格式的 Action，
python通过`if action.startswith("Finish"):` 识别任务是否完成。
然后提取答案并执行：return final_answer