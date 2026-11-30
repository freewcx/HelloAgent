

## or 为什么能用来读取默认配置？
比如说：`self.model = model or os.getenv("LLM_MODEL_ID")`
你可以将其理解为：优先使用调用者传入的参数`model`，如果参数是假值比如 `null`、空字符串、空列表等，就从环境变量`LLM_MODEL_ID`加载。

## messages 为什么需要多个消息？
因为大模型 API 通常使用消息列表来表达对话上下文。
每轮对话放在dict 字典中
多轮对话就把对个 dict 放到列表中
因此 messages: List[Dict[str, str]]，其中 str 表示字典的键值对都是 str 字符串


## if __name__ == '__main__':是什么意思？
表示只有直接运行当前Python 文件时，才执行下面的代码

## 列表推导式是什么？

看代码中的例子：
```python
[
    f"- {name}: {info['description']}"
    for name, info in self.tools.items()
]
```

正常的顺序是先执行 for 循环，在循环内部拿到每一次遍历的键值对，格式化成字符串以后再追加到列表内
比如说：

```python
descriptions = []

for name, info in self.tools.items():
    text = f"- {name}: {info['description']}"
    descriptions.append(text)

return "\n".join(descriptions)
```

外部我们是需要先定义一个 列表名为descriptions 的列表的，
然后用 for 循环去遍历字典，配合字典自带的 items()方法可以拿到字典里的每一个键值对，

比如说：
```python
self.tools = {
    "Search": {
        "description": "网页搜索工具",
        "func": search
    },
    "Calculator": {
        "description": "数学计算工具",
        "func": calculator
    }
}
```

那么第一次从字典里取出的结果就是：
```python
"Search": {
        "description": "网页搜索工具",
        "func": search
    }
```

然后把键 赋值给 name，把值赋值给 info
得到：

```python
name = 'Search'
info = {"description": "网页搜索工具","func": search}
```
通过 info[description]拿到工具函数的描述信息："网页搜索工具"

然后执行`text = f"- {name}: {info['description']}"`进行格式化字符串拼接：
拼接结果：
- Search:"网页搜索工具"
执行`descriptions.append(text)`把这个字符串追加到列表中

再进入下一轮循环，流程同上

最后用`"\n".join(descriptions)`把列表进行换行拼接，作为工具信息查找函数的返回值

再看列表表达式为什么怎么写？
```python
"\n".join([
        f"- {name}: {info['description']}"
        for name, info in self.tools.items()
    ])
```

可以理解为：
> 我要生成一个列表，列表中每个元素长什么样？从哪里获取生成这些元素的数据？

因此它要先写生成什么，再写数据从哪里来。

所以把`f"- {name}: {info['description']}"`含义是我要把拿到的 name 和 info[description]进行字符串拼接
然后 `for name, info in self.tools.items()])`则表示数据的来源，从当前的 for 循环遍历中拿
可以看出列表表达式更适合处理这种追加列表的代码，是对其的简写。

总结一下列表表达式的知识：

> 省去了列表拼接这一步，直接在[]内定义你要对数据怎么处理，然后写数据从哪里来，
最后由列表表达式帮你把处理过的数据作为列表的元素，省去了自定义列表和把数据append 到列表中这两步
区别就是代码的书写顺序需要遵守列表表达式的规则


## 如何理解提示词模板中的双大括号和单大括号？

双大括号 `{}` 表示模板中的变量，需要在运行时替换为实际值。
单大括号 `{}` 表示模板中的固定文本，不需要在运行时替换。`{tools}` 表示可用工具的列表。
使用字符串中的格式化函数 format() 来替换单大括号中的变量。
比如说：
```python
self.tools = {
    "Search": {
        "description": "网页搜索工具",
        "func": search
    },
    "Calculator": {
        "description": "数学计算工具",
        "func": calculator
    }
}
```
第一阶段 Python 构造提示词
```python
prompt = REACT_PROMPT_TEMPLATE.format(
    tools=tools_desc,
    question=question,
    history=history_str
)
```
此时：
- {tools}：替换成实际可用的工具名称和描述。
- {question}：替换成用户的问题。
- {history}：替换成已有的执行历史。
- {{tool_name}}[{{tool_input}}]：转义成字面文本 {tool_name}[{tool_input}]，不填入具体参数。

第二阶段：大模型根据提示词生成文本
```text
可用工具：
- Search: 网页搜索工具

用户问题：
华为最新的手机是哪一款？

请按照以下格式输出：
Action: {tool_name}[{tool_input}]
```

于是可能生成：

```text
Thought: 我需要查询最新发布的手机信息。
Action: Search[华为最新发布手机]
```
注意：
模型不是在原理的 prompt 中替换了{tool_name},而是生成了新的响应文本。
另外，工具描述已经通过{tools}传给了大模型，Action中通常只需要工具名称和调用参数，不需要再次传入工具描述。

第三阶段：Python 解析并执行Action
```python
thought, action = self._parse_output(response_text)
tool_name, tool_input = self._parse_action(action)
```
得到：
tool_name: "Search"
tool_input: "华为最新发布手机"

然后：
```python
tool_function = self.tool_executor.getTool(tool_name)
observation = tool_function(tool_input)
```
真正执行搜索。

所以你可以理解为：
>{tools}、{question} 和 {history} 是 Python 需要提前格式化的占位符，
> 用来向大模型提供实际信息；
> 而 {{tool_name}} 和 {{tool_input}} 通过转义保留为普通文本，
> 告诉大模型 Action 的输出格式。大模型根据这些信息生成具体的工具调用指令，最后由 Python 解析并执行。



## 回顾整个程序，重点掌握以下三个机制。

### 机制一：通过文本协议让模型选择工具

Prompt规定：
```text
Action: Search[搜索内容]
```

模型按照这个格式生成文本
Python 再通过正则表达式提取工具名和传递给工具的输入参数：
```python
tool_name = "Search"
tool_input = "搜索内容"
```
这是一种基于文本约定的工具调用机制，不同于模型 API 原生提供的结构化 Function Calling。


### 机制二：通过 Observation实现反馈

工具返回的结果不会自动被大模型知道。
大模型需要通过 Observation 来获取工具的输出。
因此需要把observation 放进 历史上下文history 中。`self.history.append(f"Observation: {observation}")`
然后在下一轮把历史记录放进提示词中。

### 机制三：通过 Finish 实现自主终止

模型负责判断任务是否完成，按照提示词的约定在任务完成时，输出 Finish 格式的 Action，
python通过`if action.startswith("Finish"):` 识别任务是否完成。
然后提取答案并执行：return final_answer

梳理整个 ReAct 智能体的程序处理流程：

初始化阶段
1. 实例化大模型客户端，通过加载环境变量拿到大模型的 API 密钥、模型 ID、基础 URL 和超时时间等参数
2. 初始化工具执行器，定义搜索工具描述，将搜索工具，注册名、工具描述作为参数传递给工具执行器的注册方法，完成工具注册
3. 将注册了工具的工具执行器和完成实例化的大模型客户端作为参数传递给 ReAct 智能体进行智能体的实例化
4. 完成智能体的实例化后调用智能体的 run 方法并传递用户问题作为参数，进入智能体循环

循环执行阶段

6. while循环开始时，需要将当前的上下文列表格式化、再将用户问题、工具描述封装到提示词中
7. 提示词需要封装成消息列表，传递给大模型客户端
7. 模型会解析消息列表中提示词的上下文历史记录和可用工具描述，返回一个包含 Thought 和 Action 的文本。
7. 接着由python 程序解析大模型的响应，通过正则表达式解析出 Thought 和 Action 部分。
8. 再用正则表达式解析 Action ，提取工具名和参数输入
9. 再把工具名传递给工具执行器的 getTool 方法，获取对应的工具函数。
10. 将Action 提取到的参数输入传递给工具函数，获取工具的输出。
12. 将工具的输出作为 Observation 放进 历史上下文history 中。
13. 继续下一轮循环，重复以上步骤，直到模型输出 Finish 格式的 Action。
14. 提取答案并执行：return final_answer
