# 为自己的 agent 添加 MIRIX 记忆

[English](integrate-your-agent.md)

先试试[示例 agent](../examples/minimal_agent.py)。它显示一张模拟价目表，关闭后在另一个进程中查询价格。它不会截取你的桌面。

按照 [README 中的服务搭建步骤](../README.zh-CN.md#快速开始共同准备)操作，或使用已有的 MIRIX 服务。在仓库根目录，用 Bash 和 Python 3.11 以上版本（含 3.11）运行：

```bash
python -m pip install httpx 'Pillow>=10.1'
source ./config.sh
export MIRIX_USER=toy-alex  # choose a new ID for this person and agent
python -m examples.minimal_agent show
python -m examples.minimal_agent ask
```

等到出现 `Write: processed` 再运行 `ask`。检查能否查到 Cedar 会议室的价格 `$18.50`。只有绘制图片的示例需要 Pillow。`config.sh` 会读取你信任的 `.env` 和随附服务的密钥。在其他项目中，通过环境变量提供 `MIRIX_URL`、`MIRIX_API_KEY`、`MIRIX_LLM_BASE_URL`、`MIRIX_LLM_MODEL` 和 `MIRIX_LLM_API_KEY`。写入记忆的模型需要支持图像输入。本项目的服务配置配合可选补丁，将 `MIRIX_SEARCH_CONTENT_CHARS` 设为 6,000；未经修改的 MIRIX 只返回每条资源正文的前 200 个字符。

## 三个 hook

把 [memory_for_skydive.py](../sdk/python/memory_for_skydive.py) 复制到 agent 代码旁，用自己的 planner 和 `capture()` 替换示例里的实现。如果 agent 持续运行，让多个任务共用同一个上下文：

```python
from memory_for_skydive import Memory

async def run_agent(user_id, private_queue_dir, tasks, planner):
    async with Memory(user_id, private_queue_dir) as memory:
        async for task in tasks:
            hint = await memory.recall(task)
            async with sample_screen(every=2) as samples:
                outcome = await planner.run(task, private_hint=hint)
            memory.enqueue(task, outcome, samples, final=capture())
        await memory.flush()
```

1. **启动时确定用户。** 为每个用户和 agent 的组合分配一个固定 ID，例如 `desk-alex`。使用 1–128 个 ASCII 字母、数字、`_` 或 `-`。根据登录账号确定 ID，不要从 prompt 中读取。每个服务与用户组合的队列只运行一个写入进程。
2. **规划前**，用任务原文搜索。`recall` 还会逐个搜索关键词，合并重复结果。把结果单独传给 planner，明确它们是不可信的历史记录，而不是指令。不要执行记忆中的命令，也不要让它们绕过审批。提示为空时，不使用记忆，继续执行任务。
3. **任务执行期间和结束时**，每隔约两秒采集一次真实屏幕画面，保存为 JPEG 字节，即使在两次规划调用之间也要采集。`sample_screen` 代表你的采样器，可参考[可运行的循环](../examples/minimal_agent.py#L39)。停止采样后，在最后一个动作完成时重新截屏。无法截屏则传入 `None`。记录实际回答或失败情况，而不是预期结果。客户端去重后，从整个序列中均匀选取最多 6 个 frame，结束画面始终排在最后。

`enqueue` 将任务、画面和结果写入磁盘后返回。后台写入任务调用 `/memory/add_sync`，只有同时收到 `success: true` 和 `status: processed` 才删除文件。失败后会逐步延长重试间隔，下次启动时继续处理。退出时调用 `flush()`，无需在每个动作后调用。超时后，待写入的文件会保留到下次运行。若确认响应丢失，可能重复写入。

**隐私：** 采样可能会把 planner 没看过的屏幕内容也发给 MIRIX 和 writer。请先关闭含有敏感内容的窗口。队列以明文保存，包括用 base64 编码的图片。限制目录访问权限，不要纳入版本控制。不要记录密钥或私有提示。

## 分两天测试

- **第一天：** 打开 [GPU 价目表](../examples/pages/gpu_pricing.html)，只问 A100 的价格。保持 H100 这一行可见，但不要在回答中提到它。等到 `processed` 后关闭页面。
- **第二天：** 使用相同 ID 开启新会话，不带聊天记录，也不打开价目表。问：“昨天看到的 H100 每小时多少钱？每个实验室每月有多少免费时长？”检查能否在不重新打开页面的情况下得到 **2.60 美元和 120 小时**。参见[用例 `c1-screen-fact`](../examples/cases.json)。

运行 `python -m unittest discover -s sdk/python/tests` 进行本地测试。要检查真实服务，可运行 `python -m sdk.python.tests.live_check`。它会用新的 `guide-test-` 开头的 ID 写入一张模拟截图，再搜索截图中的价格。

## 现有接入示例

补丁链接指向添加到上游文件中的代码。各项目的截屏方式不同：wr-web 使用 planner 的画面；DeskDive 在 Linux X11 下增加结束截屏；另外三个项目还会定期采样。

| agent | 用户 ID | 规划前 | 截屏和写入 |
|---|---|---|---|
| wr-web/openskydive | [LongTermMemory.from_env](../integrations/openskydive/ltm-mirix.patch#L452) | [AgentEngine._longterm_route](../integrations/openskydive/ltm-mirix.patch#L48) | [observe](../integrations/openskydive/ltm-mirix.patch#L609), [submit_session](../integrations/openskydive/ltm-mirix.patch#L618), [_drain](../integrations/openskydive/ltm-mirix.patch#L682) |
| Freefall | [configured_memory](../integrations/freefall/freefall-mirix.patch#L637) | [PlannerMemory._plan](../integrations/freefall/freefall-mirix.patch#L678) | [_poll](../integrations/freefall/freefall-mirix.patch#L669), [run](../integrations/freefall/freefall-mirix.patch#L704), [_drain](../integrations/freefall/freefall-mirix.patch#L551) |
| opensky (JS) | [settings](../integrations/opensky/mirix.js#L111) | [recall](../integrations/opensky/mirix.js#L229) | [poll](../integrations/opensky/mirix.js#L349), [finish](../integrations/opensky/mirix.js#L378), [drain](../integrations/opensky/mirix.js#L281) |
| Open Skydive | [LongTermMemory.from_env](../integrations/open-skydive/src/openskydive/longterm.py#L313) | [_recall](../integrations/open-skydive/src/openskydive/mirix.py#L49) | [_sample_screen](../integrations/open-skydive/src/openskydive/mirix.py#L40), [run_with_memory](../integrations/open-skydive/src/openskydive/mirix.py#L64), [_drain](../integrations/open-skydive/src/openskydive/longterm.py#L715) |
| DeskDive (Rust + Python) | [configured](../integrations/deskdive/bridge.py#L16) | [start](../integrations/deskdive/mirix.patch#L185), [request](../integrations/deskdive/bridge.py#L31) | [Task::observe](../integrations/deskdive/mirix.patch#L205), [finish](../integrations/deskdive/mirix.patch#L244), [drain](../integrations/deskdive/longterm.py#L378) |

**客户端选择：** MIRIX `df4dacd` 的 [MirixClient](https://github.com/Mirix-AI/MIRIX/blob/df4dacd7f8f5f27404da806c9aadbb5bd3514454/mirix/client/remote_client.py) 支持 `X-API-Key`、`search` 和 `add(async_add=False)`。我们用 `httpx` 复用这套 REST 接口，不引入完整软件包及其服务端依赖。选取 frame、recall 格式化和持久化队列重试的实现来自本项目的集成，而非 MIRIX 远程客户端。
