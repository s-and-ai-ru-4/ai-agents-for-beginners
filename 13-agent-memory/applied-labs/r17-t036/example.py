from __future__ import annotations

from dataclasses import dataclass
from typing import Any


class BoundedConversationMemory:
    def __init__(self, max_size: int = 3) -> None:
        if max_size < 0:
            raise ValueError("max_size must be non-negative")
        self.max_size = max_size
        self._records: list[Any] = []

    def add(self, record: Any) -> None:
        if self.max_size == 0:
            return
        if len(self._records) >= self.max_size:
            self._records.pop(0)
        self._records.append(record)

    def get_records(self) -> list[Any]:
        return list(self._records)


@dataclass(frozen=True)
class ExperimentConfig:
    name: str
    max_size: int
    inputs: list[str]
    expected_retained: list[str]


def evaluate_configuration(config: ExperimentConfig) -> dict[str, Any]:
    mem = BoundedConversationMemory(max_size=config.max_size)
    for item in config.inputs:
        mem.add(item)

    observed = mem.get_records()
    snapshot = list(observed)
    observed.append("__CALLER_MUTATION_CHECK__")
    after_mutation = mem.get_records()

    passed = snapshot == config.expected_retained and after_mutation == config.expected_retained
    evicted = max(0, len(config.inputs) - config.max_size) if config.max_size > 0 else len(config.inputs)

    return {
        "config": config.name,
        "max_size": config.max_size,
        "input_count": len(config.inputs),
        "evicted_count": evicted,
        "contract_pass_rate": 1.0 if passed else 0.0,
        "expected": config.expected_retained,
        "actual": snapshot,
        "isolation_intact": after_mutation == config.expected_retained,
    }


def run_comparison() -> list[dict[str, Any]]:
    configs = [
        ExperimentConfig("small_2_of_3", 3, ["A", "B"], ["A", "B"]),
        ExperimentConfig("window_4_of_3", 3, ["A", "B", "C", "D"], ["B", "C", "D"]),
        ExperimentConfig("churn_7_of_3", 3, ["M1", "M2", "M3", "M4", "M5", "M6", "M7"], ["M5", "M6", "M7"]),
    ]
    return [evaluate_configuration(cfg) for cfg in configs]


if __name__ == "__main__":
    for entry in run_comparison():
        print(entry)