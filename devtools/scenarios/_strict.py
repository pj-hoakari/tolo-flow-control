from __future__ import annotations

from dataclasses import replace

from flow_control.optimization.config import OptimizationMode

from ..scenario_base import PipelineConfigs, compact_configs


def strict_configs() -> PipelineConfigs:
    configs = compact_configs()
    return replace(
        configs,
        optimization=replace(configs.optimization, optimization_mode=OptimizationMode.STRICT),
    )
