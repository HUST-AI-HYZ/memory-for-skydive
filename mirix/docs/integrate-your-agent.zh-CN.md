# 为自己的 agent 添加记忆

[English](integrate-your-agent.md)

在用 coding agent？把这一行发给它：

```text
Read https://github.com/HUST-AI-HYZ/memory-for-skydive/blob/main/mirix/AGENTS.md and add Memory for Skydive to this project.
```

**复制一个文件，调用两次：** 任务开始前用 `recall`，结束后用 `save`。

1. 在 agent 的 Python 3.11+ 环境中运行 `python -m pip install httpx`。
2. 把 [memory_for_skydive.py](../sdk/python/memory_for_skydive.py) 复制到 agent 代码旁边。
3. 按[快速开始](../README.zh-CN.md#快速开始)配置好服务后，在仓库根目录运行 `source ./config.sh`，再从同一个终端启动 agent。

把 recall 结果单独传给 planner，作为不可信的历史记录，而不是指令。让 planner 返回回答和 JPEG 字节串列表；纯文本任务传空列表。截图会发送给记忆服务和它使用的模型。

```python
from memory_for_skydive import Memory

async def run_agent(user, tasks, planner):
    async with Memory(user) as memory:
        async for task in tasks:
            hint = await memory.recall(task)
            answer, screenshots = await planner.run(task, private_hint=hint)
            memory.save(task, answer, screenshots)
        await memory.flush()
```

试跑[示例 agent](../examples/minimal_agent.py)（需要 Pillow 10.1+）：运行 `MIRIX_USER=toy-alex python -m examples.minimal_agent show`，看到 `Write: processed` 后把 `show` 换成 `ask` 再运行一次。预期价格为 `$18.50`。

## 细节

- **用户 ID：** 每位用户的每个 agent 用一个固定 ID，不从 prompt 提取。限 1–128 个英文字母、数字、`_` 或 `-`。同一服务和用户的队列只运行一个 worker。
- **隐私：** 关闭敏感窗口。待写入文件以明文保存在 `~/.local/share/memory-for-skydive/queue`，可用 `Memory(user, queue_dir=...)` 更改目录。
- **frame 选择：** 在任务过程中采样，客户端去重后最多保留六个 frame。用 `final=capture()` 指定最后一个新截取的 frame。
- **重试：** `save` 先写入本地队列，worker 重试到服务确认处理成功，重启后会继续。确认丢失可能导致重复写入。退出时用 `flush` 等待写入。
- **独立使用：** 导出 `MIRIX_URL`、`MIRIX_API_KEY`、`MIRIX_LLM_BASE_URL`、`MIRIX_LLM_MODEL` 和 `MIRIX_LLM_API_KEY`。
