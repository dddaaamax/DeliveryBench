# scripts/run_deliverybench.py
# -*- coding: utf-8 -*-

import json
import os

# Default to a visible Qt viewer on desktop. Set DELIVERYBENCH_QT_OFFSCREEN=1
# when running on a headless server or CI.
if os.environ.get("DELIVERYBENCH_QT_OFFSCREEN", "0") == "1":
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
else:
    os.environ.pop("QT_QPA_PLATFORM", None)

import sys
import threading
import traceback
from pathlib import Path

# Auto-detect the Food-Delivery-Bench repo root.
cwd = Path.cwd().resolve()
base_dir = None
for p in [cwd, *cwd.parents]:
    if (p / "vlm_delivery").is_dir() and (p / "simworld").is_dir():
        base_dir = p
        break
    candidate = p / "Food-Delivery-Bench"
    if (candidate / "vlm_delivery").is_dir() and (candidate / "simworld").is_dir():
        base_dir = candidate
        break

if base_dir is None:
    raise RuntimeError("Cannot auto-detect Food-Delivery-Bench root.")

base_dir = str(base_dir)
sys.path.insert(0, base_dir)
sys.path.insert(0, os.path.join(base_dir, "simworld"))

from vlm_delivery.gym_like_interface.gym_like_interface import DeliveryBenchGymEnv
from vlm_delivery.vlm.base_model import BaseModel
from vlm_delivery.utils.trajectory_recorder import save_text
from vlm_delivery.utils.model_config import (
    load_models_config,
    get_agent_model_config,
    resolve_api_key,
)
from vlm_delivery.utils.vlm_runtime import (
    sanitize_filename,
    vlm_decide_action_with_retry,
    vlm_collect_images,
    export_vlm_images_debug_once,
)


def build_vlm_client(base_dir: str, agent_id: str) -> BaseModel:
    """Load VLM client configuration from `vlm_delivery/input/models.json`."""
    models_cfg = load_models_config(base_dir)
    cfg = get_agent_model_config(agent_id, models_cfg)

    provider = (cfg.get("provider") or "openai").lower()
    api_key, _api_key_source = resolve_api_key(provider, cfg)

    return BaseModel(
        url=cfg.get("url", "https://api.openai.com/v1"),
        api_key=api_key,
        model=cfg.get("model", "gpt-4o-mini"),
    )


def make_vlm_caller(dm, vlm: BaseModel, env=None):
    """Factory: return a `call_vlm(prompt) -> str` closure.

    When env is provided, image collection runs on the Qt main thread via
    env._invoker so we never touch Qt from a worker thread (avoids crash).
    """

    def _call(prompt: str) -> str:
        if env is not None and getattr(env, "_invoker", None) is not None:
            box = env._invoker.call(lambda: vlm_collect_images(dm))
            images = box["result"] if box.get("ok") else [None, None, None]
        else:
            images = vlm_collect_images(dm)
        return str(vlm.generate(user_prompt=prompt, images=images))

    return _call


def main(max_steps: int = 20):
    exp_cfg_path = os.path.join(base_dir, "vlm_delivery", "input", "experiment_config.json")
    with open(exp_cfg_path, "r", encoding="utf-8") as f:
        exp_cfg = json.load(f) or {}
    gym_env_cfg = exp_cfg.get("gym_env", {}) or {}

    env = DeliveryBenchGymEnv(
        base_dir=base_dir,
        ue_ip=gym_env_cfg.get("ue_ip", "127.0.0.1"),
        ue_port=int(gym_env_cfg.get("ue_port", 9010)),
        sim_tick_ms=100,
        vlm_pump_ms=100,
        enable_viewer=True,
        map_name=gym_env_cfg.get("map_name", "medium-city-22"),
        max_steps=max_steps,
    )

    env.bootstrap_qt()

    # Run reset() on the main thread so all Qt (viewer, timers) is created here.
    obs, info = env.reset(seed=0)
    print("reset info:", info)
    print("obs:", obs)

    if not env.dms:
        raise RuntimeError("No DeliveryMan instances found after reset().")

    def rl_loop():
        try:
            dm_clients = {}
            for dm in env.dms:
                vlm = build_vlm_client(base_dir, str(dm.agent_id))
                dm._vlm_client = vlm  # for export_vlm_images_debug_once (model name in filenames)
                dm_clients[str(dm.agent_id)] = (dm, vlm, make_vlm_caller(dm, vlm, env))

            for step_i in range(1, max_steps + 1):
                for agent_id, (dm, vlm, call_vlm) in dm_clients.items():
                    # Save debug images + prompt for this step (must run on Qt main thread)
                    env._invoker.call(lambda dm=dm: export_vlm_images_debug_once(dm))

                    dm_action, raw_text, last_err = vlm_decide_action_with_retry(
                        dm,
                        call_vlm,
                        max_retries=2,
                    )
                    print(f"\n=== Step {step_i} / Agent {agent_id} ===")
                    print("Chosen action:", dm_action)
                    if last_err:
                        print("VLM error hint:", last_err)

                    try:
                        model_safe = sanitize_filename(getattr(vlm, "model", "unknown_model"))
                        step_idx = step_i - 1  # 0-based, same as prompt/images
                        filename = f"agent{agent_id}_{model_safe}_{step_idx}_output.txt"
                        save_text(dm.run_dir, filename, raw_text, encoding="utf-8")
                    except Exception:
                        pass

                    obs, r, term, trunc, info2 = env.step(dm_action, agent_id=agent_id)
                    print("info:", info2)
                    print("reward:", r, "done:", term, "truncated:", trunc)

                    if info2.get("error"):
                        print("ENV ERROR:", info2["error"])
                        if info2.get("parse_exc"):
                            print("PARSE TRACEBACK:", info2["parse_exc"])
                        return

                    if term or trunc:
                        return

        except Exception as e:
            print("[RL] Exception:", e)
            traceback.print_exc()

        finally:
            try:
                env.close()
            except Exception:
                pass
            try:
                if getattr(env, "_app", None) is not None:
                    env._app.quit()
            except Exception:
                pass

    threading.Thread(target=rl_loop, daemon=True).start()
    env.run_qt_loop()


if __name__ == "__main__":
    main()
