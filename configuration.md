# DeliveryBench 配置说明

本文档补充说明 `vlm_delivery/input/` 下的配置文件。快速运行流程请优先阅读 `readme.md`。

## 配置文件概览

| 文件 | 作用 | 修改频率 |
| --- | --- | --- |
| `experiment_config.json` | 实验入口配置：UE 地址、地图、输出目录、agent 数量 | 高频 |
| `models.json` | 模型与 API 配置：provider、base URL、模型名、API key 环境变量 | 高频 |
| `game_mechanics_config.json` | 游戏机制配置：速度、体力、电量、充电、公交、结算、生命周期 | 低频 |
| `food.json` | 食物类型和食物属性 | 中低频 |
| `store_items.json` | 商店商品和补给效果 | 中低频 |
| `special_notes.json` | 订单特殊备注和客户要求 | 中低频 |

## `experiment_config.json`

示例：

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

### `gym_env`

- `base_dir`: 仓库根目录。通常保持 `null`，`vlm_delivery/scripts/run_deliverybench.py` 会自动定位当前仓库。
- `ue_ip`: Unreal Engine server IP。默认本机为 `127.0.0.1`。
- `ue_port`: UnrealCV 端口。当前默认值为 `9010`，必须与 UE server 配置一致。
- `map_name`: 实验地图名，必须与 UE 启动地图一致，并且 `maps/<map_name>/` 目录存在。

### 输出与生命周期

- `lifecycle.export_path`: episode 级 JSON 结果输出目录。
- `trajectory_output_dir`: step 级轨迹、prompt、模型输出和图像输出目录。
- `agent_count`: 创建的配送员数量。
- `multi_agent`: 是否启用多智能体模式。启用时应设置 `agent_count > 1`。

## `models.json`

当前模型配置文件名是 `models.json`。运行时会先读取 `default`，再叠加 `agents.default` 和具体 agent ID 的配置。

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

字段说明：

- `url`: OpenAI-compatible API base URL。
- `provider`: provider 名称，用于选择默认 key 环境变量候选。
- `api_key_env`: API key 所在环境变量名。
- `api_key_envs`: 可选，多个环境变量候选。
- `api_key`: 可选，直接写入 key；不推荐提交到仓库。
- `model`: 模型名。
- `temperature`: 采样温度。
- `top_p`: nucleus sampling 参数。

推荐使用环境变量提供 key：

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

`vlm_delivery/utils/model_config.py` 内置的 provider 默认候选包括：

- `openai`: `OPENAI_API_KEY`, `OPENAI_KEY`
- `openrouter`: `OPENROUTER_API_KEY`, `OPENROUTER_KEY`
- `deepseek`: `DEEPSEEK_API_KEY`, `OPENAI_API_KEY`, `OPENAI_KEY`

## `game_mechanics_config.json`

该文件定义实验机制，通常用于复现实验时不建议修改。

主要字段类别：

- 移动与交通：`avg_speed_cm_s`、`pace_scales`、`bus`、`escooter_defaults`、`rent_car_defaults`
- 体力与健康：`energy_pct_decay_per_m_by_mode`、`energy_pct_max`、`rest_rate_pct_per_min`、`low_energy_threshold_pct`、`hospital_duration_s`
- 电动车：`scooter_batt_decay_pct_per_m`、充电速度与默认目标电量
- 食物与订单：`ambient_temp_c`、`k_food_per_s`
- 商品与补给：`items`
- 经济参数：`initial_earnings`、`charge_price_per_percent`、`hospital_rescue_fee`
- 空间与路径：`tolerance_cm`、`routing`、`map`
- VLM 调用：`vlm.next_action_delay_ms`、`vlm.retry_max`
- 仿真节拍：`gym_env.sim_tick_ms`、`gym_env.vlm_pump_ms`
- 生命周期限制：`lifecycle.duration_hours`、`lifecycle.realtime_stop_hours`、`lifecycle.vlm_call_limit`

## 一次实验相关路径

当前推荐入口：

```bash
run_deliverybench
```

等价脚本入口：

```bash
python vlm_delivery/scripts/run_deliverybench.py
```

结果分析入口：

```bash
python evaluation/agent_performance_analysis.py outputs/final_results -o outputs/analysis
```

完整实验要求 UE server 已启动，并且 `gym_env.map_name` 与 UE 地图名一致，`gym_env.ue_port` 与 UE server 端口一致。
