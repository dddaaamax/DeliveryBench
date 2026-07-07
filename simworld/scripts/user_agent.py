"""UserAgent module: implements an agent that uses LLM and optional Local Planner planning."""

import time
import traceback
from threading import Event

try:
    from scripts.a2a_prompt import user_system_prompt, user_user_prompt
except ImportError:
    try:
        from .a2a_prompt import user_system_prompt, user_user_prompt
    except ImportError:
        from a2a_prompt import user_system_prompt, user_user_prompt
from simworld.agent.base_agent import BaseAgent
from simworld.communicator.unrealcv import UnrealCV
from simworld.config.config_loader import Config
from simworld.llm.base_llm import BaseLLM
from simworld.local_planner.local_planner import LocalPlanner
from simworld.map.map import Map
from simworld.utils.vector import Vector


class UserAgent(BaseAgent):
    """Agent that uses an LLM (and optional Local Planner) to decide actions."""

    _id_counter = 0

    def __init__(
        self,
        position: Vector,
        direction: Vector,
        map: Map,
        communicator: UnrealCV,
        llm: BaseLLM,
        config: Config,
        speed: float = 100,
        use_a2a: bool = False,
        use_local_planner: bool = False,
        use_rule_based: bool = False,
        exit_event: Event = None,
    ):
        """Initialize the UserAgent.

        Args:
            position: Starting position vector.
            direction: Initial facing direction vector.
            map: The environment map.
            communicator: Communicator for user inputs.
            llm: LLM model identifier.
            config: Configuration object.
            speed: Movement speed parameter.
            use_a2a: Whether to use LLM-based high-level planning.
            use_local_planner: Whether to enable Local Planner planning.
            use_rule_based: Whether to use rule-based navigation.
            exit_event: Event to signal when the agent should stop.
        """
        super().__init__(position, direction)
        self.communicator = communicator
        self.map: Map = map
        self.llm = llm
        self.id = UserAgent._id_counter
        self.config = config
        self.speed = speed
        self.use_a2a = use_a2a
        UserAgent._id_counter += 1
        self.exit_event = exit_event or Event()
        self.local_planner = None

        if use_local_planner or use_a2a:
            self.local_planner = LocalPlanner(
                agent=self,
                model=self.llm,
                dt=self.config['simworld.dt'],
                rule_based=use_rule_based,
                exit_event=self.exit_event,
            )

    def __str__(self):
        """Return a string representation of the agent."""
        return f'Agent(id={self.id}, position={self.position}, direction={self.direction})'

    def __repr__(self):
        """Return a detailed string representation of the agent."""
        return f'Agent(id={self.id}, position={self.position}, direction={self.direction})'

    def step(self, max_steps: int = None) -> None:
        """Perform one decision step using A2A planning if enabled."""
        if not self.use_a2a:
            return
        if self.llm is None:
            raise ValueError('UserAgent requires an LLM when use_a2a=True')
        if self.local_planner is None:
            raise ValueError('UserAgent requires LocalPlanner when use_a2a=True')

        step_count = 0
        try:
            while not self.exit_event.is_set() and (max_steps is None or step_count < max_steps):
                print(f'UserAgent {self.id} is deciding what to do')
                user_prompt = user_user_prompt.format(
                    position=self.position,
                    map=self.map,
                )
                response, _ = self.llm.generate_text(
                    system_prompt=user_system_prompt,
                    user_prompt=user_prompt,
                )
                if response is None:
                    time.sleep(self.config['simworld.dt'])
                    continue

                actions = self.local_planner.parse(response)
                if actions is not None:
                    self.local_planner.execute(actions)
                step_count += 1
        except Exception as e:
            print(f'Error in UserAgent {self.id} step: {e}')
            print(traceback.format_exc(), flush=True)
            raise e
