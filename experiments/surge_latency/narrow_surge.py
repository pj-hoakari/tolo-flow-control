# 細い通路（e_j1_j2）で実際に流量が 15 分で 4 倍になり、同じ辺で人が立ち止まる場面。
# 流量の下限が、ゲインによって本物の急増を止めるかを見る。検証用で catalog には入れない
import multiprocessing
import sys
from dataclasses import replace
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), str(HERE)]
import study  # noqa: E402

from devtools.timeline import catalog  # noqa: E402
from devtools.timeline.catalog import ONSET, RAMP4, TimelineScenario, _venue  # noqa: E402
from devtools.timeline.spec import Standing  # noqa: E402


def narrow(name, scale, noise):
    spec = _venue(
        name,
        standing=(Standing("edge:e_j1_j2", 5.0, ONSET, 5.0),),
        duration_min=ONSET + 60.0,
        onset_min=ONSET,
        noise=noise,
        scale=scale,
    )
    d = list(spec.demands)
    d[2] = replace(d[2], shape=RAMP4)
    return TimelineScenario(name, "probe", replace(spec, demands=tuple(d)), tuple(range(10)))


NEW = [
    narrow("probe-narrow-surge-low-p10", 5 / 12, "p10"),
    narrow("probe-narrow-surge-p5", 1.0, "p5"),
    narrow("probe-narrow-surge-low-p5", 5 / 12, "p5"),
]
for s in NEW:
    catalog.SCENARIOS[s.name] = s
study.SCENARIOS.update({s.name: s for s in NEW})

if __name__ == "__main__":
    multiprocessing.set_start_method("fork", force=True)
    V = ["base", "flow-floor-3"] + [
        f"{n}@g{g}" for g in (0.6, 0.8, 1.5) for n in ("base", "flow-floor-3")
    ]
    names = [s.name for s in NEW]
    res = study.execute(
        V, names, 10, 4, False, HERE.parents[1] / "_devout" / "surge_latency" / "noisy"
    )
    rows = study.comparison_table(res)
    (HERE / "results" / "gain-narrow-surge.md").write_text(
        "# narrow-edge surge under gain\n\n" + "\n".join(rows) + "\n"
    )
