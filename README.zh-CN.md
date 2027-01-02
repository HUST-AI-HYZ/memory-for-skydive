[![它什么都看见了。观看短片（90 秒，英文）](assets/film-cover.jpg)](https://hust-ai-hyz.github.io/blog/memory-at-work/zh/)

# Memory for Skydive

[English](README.md) · [网站](https://hust-ai-hyz.github.io/mematwork/) · [技术报告](https://hust-ai-hyz.github.io/pdf/memory-at-work-zh.pdf) · [博客：Memory at Work](https://hust-ai-hyz.github.io/blog/memory-at-work/zh/) · [博客：Memory for Skydive](https://hust-ai-hyz.github.io/blog/memory-for-skydive/zh/) · [数据和视频](https://huggingface.co/datasets/ai-hyz/mematwork)

Skydive 这类 agent 可以实时操作电脑。明天要接着今天的事做，它就得记住今天屏幕上出现过什么。这个仓库做两件事：给 agent 加上记忆，再测一测这样的记忆到底好不好用。

| 部分 | 做什么 | 从哪里开始 |
|---|---|---|
| [`mirix/`](mirix/README.zh-CN.md) **给 agent 加记忆** | 把 [MIRIX](https://github.com/Mirix-AI/MIRIX) 接到五个开源桌面 agent 上，也可以在原生应用旁边单独运行、看着屏幕记。换一个新会话，也能问以前看过或做过的事。 | [快速开始](mirix/README.zh-CN.md#快速开始) · [支持的 agent](mirix/README.zh-CN.md#支持的-agent) |
| [`benchmark/`](benchmark/README.md) **Memory at Work** | 评测操作电脑的 agent 用的记忆系统。每个系统看同一段工作录像，然后回答问题，另一个 agent 再带着它记下的内容完成第二天的工作。 | [怎么运行](benchmark/README.md#run-it) · [接入一个记忆系统](benchmark/QUESTIONS.md) · [制作场景](benchmark/SCENES.md)（英文） |

## 更新

- **2027 年 1 月 2 日** · 补上两组实验的代码和数据：[边干边查](benchmark/JOBS.md#search-while-working)和[边写边问](benchmark/QUESTIONS.md#ask-while-the-memory-writes)（说明为英文）。
- **2027 年 1 月 1 日** · Memory at Work 的[技术报告](https://hust-ai-hyz.github.io/pdf/memory-at-work-zh.pdf)和[网站](https://hust-ai-hyz.github.io/mematwork/)上线。
- **2026 年 12 月 30 日** · **Memory at Work** 发布：代码、[数据和视频](https://huggingface.co/datasets/ai-hyz/mematwork)，以及五个记忆系统的[第一批结果](https://hust-ai-hyz.github.io/blog/memory-at-work/zh/)。
- **2026 年 12 月 28 日** · 设置向量模型后，接入部分也能按含义搜索。
- **2026 年 12 月 25 日** · 所有记忆一起搜索，按同一个顺序返回。
- **2026 年 12 月 21 日** · 较长的记忆会显示匹配的那一段；记忆面板加了保护；召回内容里不再出现密钥；`forget.sh` 可以删掉某个用户的全部记忆。
- **2026 年 12 月 19 日** · 首次发布：用 MIRIX 给 openskydive、Freefall、opensky、Open Skydive 和 DeskDive 加上记忆。

## Memory at Work：记忆能帮 agent 把事做成吗？

我们搭了五个工作场景：博物馆、学校、客服、宠物诊所和记账，录下 agent 在每个场景里工作一个上午的屏幕，一共 13.5 小时、8,701 张截图。每个记忆系统看到的画面完全相同，自己决定记什么。之后回答 542 道问题；第二天，再由另一个 agent 操作电脑桌面，完成 92 件短任务和 29 件长任务。只看它最后留下的东西：文件、邮件和网页上的记录。

![一件任务，从录像到结果](assets/example-zh.svg)

*周五，同事要接手值班电话，来问六个客户打来时分别怎么答。答案都在周四的屏幕上，有的还变过：一个故障修好了、又坏了、修好了，最后还没修好。回信要写对七处。*

| | MemOS | Hindsight | MIRIX 2.0 | EverOS | Mem0 | 只搜截图文字，不用记忆系统 |
|---|---:|---:|---:|---:|---:|---:|
| 问答答对（542 道） | **71.6%** | 68.7% | 66.5% | 58.5% | 39.5% | 66.2% |
| 短任务完成（92 件） | 63.0% | **66.7%** | 60.9% | 53.6% | 32.6% | 58.7% |
| 长任务完成，边干边查（29 件） | 23.0% | **32.2%** | 25.3% | 27.6% | 2.3% | |
| 长任务完成，开工前查一次（29 件） | 11.5% | **12.6%** | 11.5% | 8.0% | 1.1% | 6.9% |
| 长任务里的单个决定，开工前查一次（195 个） | 47.9% | 45.4% | **52.5%** | 43.4% | 14.2% | 40.9% |

每家独立写三遍记忆，取平均；最后一列只跑了一遍。MIRIX 2.0 用的是 [unified search](https://github.com/Mirix-AI/MIRIX/pull/163)，构建方法见[这里](benchmark/systems/mirix/README.md)（英文）。长任务要每个决定都对才算完成。拿到正确笔记时，agent 能完成 94.3% 的长任务。这些任务是专门挑出来的，没有记忆就做不好；只查一次时前三家非常接近，不能排名次。[怎么测的、分数说明什么](benchmark/README.md#what-the-scores-cover)（英文）。

目前看到的：

- **信息往往记下了，只是没有找回来。** 我们逐条看了 561 个做错的决定，其中 64% 需要的内容已经存在记忆里，但搜索没有返回，或只返回了一部分。
- **卡住 agent 的是记忆。** 拿到正确笔记，它能完成 94% 的长任务；用最好的记忆系统，即使干活途中随时能查，也只有 32%。
- **写入跟不上屏幕。** 五分钟前刚在屏幕上出现的事，最好的系统只答对 25%，直接搜截图里的文字能答对 67%。
- **直接搜截图里的文字就已经很强。** 在 542 道问答上，它比五家中的两家好，和另外三家接近。

可以自己核对，不需要模型、密钥或 Docker：

```bash
git clone https://github.com/HUST-AI-HYZ/memory-for-skydive.git
cd memory-for-skydive/benchmark
python3.11 -m venv .venv && . .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q tests/test_example.py     # 生成一小段录像，搜索，再用替身模型作答
```

然后可以用公开的数据[重新数一遍我们的结果](benchmark/DATA.md)，或者[接入你自己的记忆系统](benchmark/QUESTIONS.md)。

## 给你的 agent 加上记忆

https://github.com/user-attachments/assets/12c7c7a1-c611-42b8-910d-6da666298e49

```bash
git clone --recursive https://github.com/HUST-AI-HYZ/memory-for-skydive.git
cd memory-for-skydive/mirix
umask 077
cp .env.example .env
```

在 `.env` 中填写兼容 OpenAI 接口的视觉模型的 `MODEL_BASE_URL`、`MODEL` 和 `MODEL_API_KEY`，然后运行：

```bash
./mirix-server/setup.sh
./run.sh freefall "记住我的项目代号是 maple-42。"
./run.sh freefall "我的项目代号是什么？"
```

我们让四个开源 agent 第二天回答前一天看到过的内容，每个 20 次。带上这套记忆，80 次里答对 79 次；不带记忆，答对 6 次。[怎么测的](https://hust-ai-hyz.github.io/blog/memory-for-skydive/zh/)。

想接到自己的 agent 上？把下面这句话交给你的编程 agent，或者照着[接入指南](mirix/docs/integrate-your-agent.zh-CN.md)做：

```text
Read https://github.com/HUST-AI-HYZ/memory-for-skydive/blob/main/mirix/AGENTS.md and add Memory for Skydive to this project.
```

<details>
<summary>更新 2026 年 12 月 29 日之前的旧版本</summary>

接入部分已经移到 `mirix/`。你的设置和本地 MIRIX 服务的数据在 `.env` 和 `.local` 里，Git 不会替你移动。先停止 agent，再拉取并移动这两项：

```bash
git pull && git submodule sync && git submodule update --init
mv .env .local mirix/
```

旧的 `upstream/` 文件夹可以删掉。之后在 `mirix/` 里照常启动，各个 agent 会在下次启动时重新安装。
</details>

## 引用

```bibtex
@misc{mematwork2026,
  title  = {Memory at Work: Benchmarking Memory Systems for Computer-Use Agents},
  author = {Hu, Yuanzhe and Wang, Yu},
  year   = {2026},
  url    = {https://hust-ai-hyz.github.io/blog/memory-at-work/}
}
```

## 许可证

[Apache License 2.0](LICENSE)，另见 [NOTICE](NOTICE)。各记忆系统和 agent 沿用自己的许可证。Skydive 是 OpenAI 的产品名称。本项目独立开发，与 OpenAI、MIRIX 及其他上游项目没有隶属关系。我们参与 MIRIX 的开发。
