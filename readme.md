# DeliveryBench：真实约束下的外卖配送智能体评测

<p align="center">
  <a href="https://arxiv.org/abs/2512.19234">Paper</a> |
  <a href="https://deliverybench.github.io/">Website</a> |
  <a href="https://huggingface.co/datasets/SimWorld-AI/DeliveryBench/tree/main/Source">City Environments</a>
</p>

<p align="center">
  <a href="https://mao1207.github.io/">Lingjun Mao</a>,
  <a href="https://renjw02.github.io/">Jiawei Ren</a>,
  <a href="https://lancelot39.github.io/">Kun Zhou</a>,
  <a href="https://chenjix.github.io/">Jixuan Chen</a>,
  <a href="https://mars-tin.github.io/">Ziqiao Ma</a>,
  <a href="https://lianhui.ucsd.edu/">Lianhui Qin</a>
</p>

## 项目简介

DeliveryBench 是一个基于 SimWorld 和 Unreal Engine 的城市级外卖配送 benchmark，用来评估 VLM/LLM agent 能否在长时程、强约束、接近真实职业任务的环境中持续获得收益。

在一次实验中，agent 扮演外卖配送员，需要在 3D 城市中查看订单、接单、移动、取餐、送达、购买补给、管理体力、电动车电量和现金成本。环境同时包含时间、空间、资源、物理、经济和多智能体社交约束，因此评测重点不是单步导航是否成功，而是 agent 是否能在连续工作中做出有收益的长期决策。

## 工程架构

```text
DeliveryBench/
├── city_generation/          # 城市地图生成与 DeliveryBench POI/玩法元数据增强
├── evaluation/               # 实验结果聚合与指标分析脚本
├── maps/                     # 已生成的测试城市地图，每个城市包含 roads/buildings/routes/world JSON
├── simworld/                 # SimWorld Python 后端与 UE 通信/城市生成基础能力
├── vlm_delivery/             # DeliveryBench 外卖任务、agent、VLM 调用与运行入口
│   ├── actions/              # 高层动作实现，如接单、移动、取餐、送达、充电、购买
│   ├── base/                 # 基础类型、图结构、计时器等共享定义
│   ├── communicator/         # Python 与 UE/UnrealCV 的通信封装
│   ├── entities/             # DeliveryMan、Order、Store、Bus、Car、Scooter 等实体
│   ├── gameplay/             # 动作空间、prompt、协作、结算、运行记录
│   ├── gym_like_interface/   # Gym 风格环境入口 DeliveryBenchGymEnv
│   ├── input/                # 实验配置、模型/API 配置、食物/商品/特殊备注数据
│   ├── map/                  # 地图加载、路径/POI 查询、全局/局部地图可视化
│   ├── scripts/              # 当前实验运行脚本 run_deliverybench.py
│   ├── utils/                # VLM runtime、模型配置、轨迹保存、UI/调试工具
│   └── vlm/                  # OpenAI-compatible 模型调用封装 BaseModel
├── configuration.md          # 配置字段说明
├── environment.yml           # Conda 环境配置
├── pyproject.toml            # Python 包配置与 run_deliverybench CLI 入口
└── readme.md                 # 本文档
```

核心运行链路如下：

1. `vlm_delivery/scripts/run_deliverybench.py` 读取 `vlm_delivery/input/experiment_config.json`。
2. 脚本创建 `DeliveryBenchGymEnv`，连接 UE server，并在指定地图中初始化订单、商店、公交、配送员和地图导出器。
3. 每个配送员根据 `vlm_delivery/input/models.json` 创建一个 VLM client。
4. 每一步由 `vlm_delivery/utils/vlm_runtime.py` 收集文字 prompt、全局地图、局部地图和第一人称图像。
5. 模型输出动作后，`vlm_delivery/gameplay/action_space.py` 解析成结构化动作，环境执行动作并写出轨迹、prompt、图像和结果。

## 安装

推荐使用 Python 3.10。

```bash
git clone https://github.com/mao1207/DeliveryBench.git
cd DeliveryBench
conda env create -f environment.yml
conda activate deliverybench
```

如果已经有 Python 环境，也可以直接安装当前仓库：

```bash
pip install -e .
```

安装后会注册命令行入口：

```bash
run_deliverybench
```

## 下载并启动 UE 服务

DeliveryBench 的 Python 代码需要先连接到 SimWorld/DeliveryBench Unreal Engine server。请先按 SimWorld 文档安装基础 UE 后端，再从 HuggingFace 下载与系统匹配的 DeliveryBench 环境包：
Simworld UE后端安装参照：https://github.com/SimWorld-AI/SimWorld
- 基础UE后端：https://huggingface.co/datasets/SimWorld-AI/SimWorld/blob/main/Base20260201/Windows.zip
- Windows: https://huggingface.co/datasets/SimWorld-AI/DeliveryBench/tree/main/Source/Windows
- Linux: https://huggingface.co/datasets/SimWorld-AI/DeliveryBench/tree/main/Source/Linux

启动 UE 时使用的地图名必须和 `vlm_delivery/input/experiment_config.json` 中的 `gym_env.map_name` 一致。当前默认配置使用：

```json
{
  "gym_env": {
    "ue_ip": "127.0.0.1",
    "ue_port": 9010,
    "map_name": "medium-city-22"
  }
}
```

示例启动方式：

```bash
# Windows
SimWorld.exe medium-city-22

# Linux
./SimWorld.sh medium-city-22 -RenderOffscreen
```

如果 UE server 使用其他端口，请同步修改 `experiment_config.json` 的 `gym_env.ue_port`。当前代码和配置默认使用 `9010`。

## 基础配置

主要配置文件都在 `vlm_delivery/input/`：

| 文件 | 作用 | 通常是否修改 |
| --- | --- | --- |
| `experiment_config.json` | 实验级配置：UE 地址、端口、地图、输出路径、agent 数量、多智能体开关 | 是 |
| `models.json` | 模型/API 配置：每个 agent 使用哪个 provider、base URL、模型名和 key 环境变量 | 是 |
| `game_mechanics_config.json` | 玩法机制：速度、体力消耗、电动车电量、充电、公交、结算、生命周期限制 | 一般不改 |
| `food.json` | 食物类型、温度/质量等属性 | 需要自定义任务时改 |
| `store_items.json` | 商店可购买物品，如能量饮料、电池包、冰袋、热袋 | 需要自定义补给时改 |
| `special_notes.json` | 订单特殊备注与客户要求 | 需要自定义订单偏好时改 |

`experiment_config.json` 的常用字段：

```json
{
  "gym_env": {
    "base_dir": null,
    "ue_ip": "127.0.0.1",
    "ue_port": 9010,
    "map_name": "medium-city-22"
  },
  "lifecycle": {
    "export_path": "outputs/final_results"
  },
  "trajectory_output_dir": "outputs/trajectories",
  "agent_count": 1,
  "multi_agent": false
}
```

- `base_dir`: 通常保持 `null`，运行脚本会自动定位仓库根目录。
- `ue_ip` / `ue_port`: 必须与 UE server 的 UnrealCV 地址和端口一致。
- `map_name`: 必须与 UE 启动地图一致，并且对应 `maps/<map_name>/` 存在。
- `trajectory_output_dir`: 保存每一步 prompt、模型输出、图像和轨迹。
- `lifecycle.export_path`: 保存 episode 级结果 JSON。
- `agent_count` / `multi_agent`: 控制单 agent 或多 agent 实验。

更完整字段说明见 `configuration.md`。

## API 与模型配置

当前模型配置文件是：

```text
vlm_delivery/input/models.json
```

运行时会先读取 `default`，再用 `agents.default` 和具体 agent ID 覆盖默认值。也就是说，`agents["1"]` 中写到的字段只影响 1 号 agent，没写到的字段会继承 `default`。

常用字段：

| 字段 | 含义 |
| --- | --- |
| `url` | OpenAI-compatible API base URL，例如 OpenAI、OpenRouter、DashScope 兼容模式 |
| `provider` | provider 名称，用于选择默认 key 环境变量候选，如 `openai`、`openrouter`、`deepseek` |
| `api_key_env` | 从哪个环境变量读取 API key |
| `model` | 模型名 |
| `temperature` | 采样温度 |
| `top_p` | nucleus sampling 参数 |

示例：

```json
{
  "agents": {
    "1": {
      "url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
      "provider": "Qwen",
      "api_key_env": "DELIVERYBENCH_AGENT_1_API_KEY",
      "model": "qwen3.7-plus",
      "temperature": 0.0,
      "top_p": 1.0
    }
  },
  "default": {
    "url": "https://api.openai.com/v1",
    "provider": "openai",
    "api_key_env": "OPENAI_API_KEY",
    "model": "gpt-4o-mini",
    "temperature": 0.0,
    "top_p": 1.0
  }
}
```

不要把 API key 直接写进仓库。推荐在运行实验前设置环境变量：

```bash
# macOS/Linux
export DELIVERYBENCH_AGENT_1_API_KEY="your_api_key"
export OPENAI_API_KEY="your_api_key"
export OPENROUTER_API_KEY="your_api_key"

# Windows PowerShell
$env:DELIVERYBENCH_AGENT_1_API_KEY="your_api_key"
$env:OPENAI_API_KEY="your_api_key"
$env:OPENROUTER_API_KEY="your_api_key"
```

`vlm_delivery/utils/model_config.py` 会按以下顺序解析 key：

1. `models.json` 中显式配置的 `api_key`，不推荐用于提交到仓库。
2. `api_key_env` 或 `api_key_envs` 指定的环境变量。
3. provider 对应的默认环境变量候选，如 `OPENAI_API_KEY`、`OPENROUTER_API_KEY`、`DEEPSEEK_API_KEY`。

## 运行一次实验

一次最小实验流程：

1. 启动 UE server，并确认地图和端口与 `experiment_config.json` 一致。
2. 修改 `vlm_delivery/input/models.json`，选择要测试的模型。
3. 设置对应 API key 环境变量。
4. 在仓库根目录运行实验。

```bash
run_deliverybench
```

或者直接运行脚本：

```bash
python vlm_delivery/scripts/run_deliverybench.py
```

脚本默认会：

- 连接 `experiment_config.json` 指定的 UE server。
- 初始化 `medium-city-22` 等指定城市。
- 创建一个或多个 `DeliveryMan` agent。
- 每一步收集 prompt、地图图像和第一人称图像。
- 调用模型生成动作。
- 执行动作并打印 step 信息。
- 写出轨迹、prompt、模型输出和结果文件。

桌面环境默认会显示 Qt viewer。无显示环境运行时可以设置：

```bash
# macOS/Linux
export DELIVERYBENCH_QT_OFFSCREEN=1

# Windows PowerShell
$env:DELIVERYBENCH_QT_OFFSCREEN="1"
```

## 输出与结果分析

实验输出主要有两类：

- `outputs/trajectories/`: 每次运行的 step 级调试信息，包括地图图像、第一人称图像、prompt、模型输出等。
- `outputs/final_results/`: episode 级 JSON 结果，路径由 `experiment_config.json` 的 `lifecycle.export_path` 决定。

聚合结果：

```bash
python evaluation/agent_performance_analysis.py outputs/final_results -o outputs/analysis
```

该脚本会读取输入目录下的所有 JSON 结果文件，计算模型/agent 的汇总指标，并将 CSV 报告写入输出目录。

## 自定义地图

生成基础城市布局：

```bash
python city_generation/generate_city_layout.py \
  --map-name my-city \
  --num-segments 35 \
  --seed 42
```

增强 DeliveryBench 所需 POI、公交、充电点等玩法元数据：

```bash
python city_generation/enrich_deliverybench_map.py \
  --map-dir maps/my-city \
  --seed 42
```

生成后可用地图调试脚本检查：

```bash
python vlm_delivery/scripts/test_map.py --map-name my-city
```

如需在 UE 中生成新的 3D 城市，请参考 SimWorld 的 world generation 文档和 `simworld/scripts/world_generation.ipynb`。

## 自定义模型

只要模型服务兼容 OpenAI Chat Completions 接口，通常只需要在 `models.json` 中替换 `url`、`provider`、`api_key_env` 和 `model`。

如果要接入本地模型，可以参考：

```text
vlm_delivery/vlm/base_model.py
```

需要保持的核心接口是：接收文本 prompt 和图像列表，返回可被 `vlm_delivery/gameplay/action_space.py` 解析的动作文本或 JSON。

## 贡献

欢迎提交 issue 和 pull request。贡献前请阅读 `contributing.md`。
