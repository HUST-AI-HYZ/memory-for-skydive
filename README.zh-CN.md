# Memory for Skydive

[English](README.md) · [演示视频](https://github.com/user-attachments/assets/12c7c7a1-c611-42b8-910d-6da666298e49)

给桌面 agent 用的长期记忆。仓库分两部分，可以各用各的。

| 文件夹 | 做什么 | 从哪里开始 |
|---|---|---|
| [`mirix/`](mirix/README.zh-CN.md) | 把 [MIRIX](https://github.com/Mirix-AI/MIRIX) 接到 Skydive 风格的桌面 agent 上，在新会话里也能问以前看过或做过的事。 | [快速开始](mirix/README.zh-CN.md#快速开始) · [支持的 agent](mirix/README.zh-CN.md#支持的-agent) |
| [`benchmark/`](benchmark/README.md) | 评测桌面 agent 的记忆系统。每个系统看同一段工作录像，然后回答问题，另一个 agent 再带着它记下的内容完成第二天的工作。 | [怎么运行](benchmark/README.md#run-it) · [接入一个记忆系统](benchmark/QUESTIONS.md) · [制作场景](benchmark/SCENES.md)（英文） |

Skydive 是 OpenAI 的产品名称。本项目独立开发，与 OpenAI、MIRIX 及其他上游项目没有隶属关系。我们参与 MIRIX 的开发。

## 试用接入部分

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

## 试用评测部分

下面这项检查不需要模型、密钥或 Docker：它生成一小段录像，搜索，再用替身模型作答。

```bash
cd memory-for-skydive/benchmark
python3.11 -m venv .venv && . .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q tests/test_example.py
```

评测部分不需要子模块。录像和结果随第一份报告公布。

## 更新旧版本

从 2026 年 12 月 29 日起，接入部分移到了 `mirix/`。你的设置和本地 MIRIX 服务的数据在 `.env` 和 `.local` 里，Git 不会替你移动。先停止 agent，再拉取并移动这两项：

```bash
git pull && git submodule sync && git submodule update --init
mv .env .local mirix/
```

旧的 `upstream/` 文件夹可以删掉。之后在 `mirix/` 里照常启动，各个 agent 会在下次启动时重新安装。

## 许可证

[Apache License 2.0](LICENSE)，另见 [NOTICE](NOTICE)。各记忆系统和 agent 沿用自己的许可证。
