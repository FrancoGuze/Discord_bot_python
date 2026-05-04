



from dataclasses import dataclass, field


@dataclass
class RouletteState:
    roulette_items:list[str] = field(default_factory=list)
    reset_on_spin:bool = True