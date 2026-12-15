from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

from flow_control.domain import NodeKind

from .scenario_base import Scenario
from .timeline.catalog import SCENARIOS as TIMELINE_SCENARIOS
from .timeline.catalog import TimelineScenario

BEHAVIORS: dict[str, tuple[str, str]] = {
    "T1": ("発火の判定", "停滞警戒と急増が同じルートでそろうと発火する（要件 §4.1(c)）"),
    "T2": ("発火の判定", "急増のしきい値の境目で、発火するかどうかが分かれる（§4.1(b)）"),
    "T3": (
        "発火の判定",
        "条件がそろわなければ発火しない（平常、停滞だけ、急増が判定できない）（§4.1）",
    ),
    "T4": ("発火の判定", "パンクトリガーで発火する（§4.1(d)）"),
    "T5": ("発火の判定", "危険フラグで即時に発火し、容量の上限を配分に入れる（§4.2）"),
    "T6": ("発火の判定", "クールタイム中は抑え、キューに積み、多様性の条件で発火する（§4.3）"),
    "T7": ("発火の判定", "ウォームアップ中は発火しない（§4.4）"),
    "E1": ("需要推定", "入退出点の有無で Open と Closed のモードを切り替える（§2.5、§5.1.1）"),
    "E2": ("需要推定", "観測のないルートやポイントがあっても、需要を補って提案を出す（§5.6）"),
    "R1": ("提案", "混んだルートの重要度を下げ、代わりのルートへ流れを移す（§6.2.1）"),
    "R2": ("提案", "方向属性の変更（一方通行の解除・反転・設定）を提案する（§6.2.2）"),
    "R3": ("提案", "入退出点で入場の停止と再開を提案する（§6.2.3）"),
    "R4": ("提案", "迂回できない滞留に、上流の通行制限を提案する（§6.2.4、機能 2）"),
    "R5": ("提案", "制約が成り立たないとき、フォールバックで提案を出す（§5.3.3）"),
    "R6": ("提案", "規模の上限（ノード 20、エッジ 100）のグラフで時間内に解く（§5.4）"),
    "X1": ("外部連携", "tolo-observation が組み立てる形のリクエストで、期待どおりに判定する"),
    "P1": (
        "時間を通した性質",
        "端末の台数や送信のタイミングが違っても、発火の時刻の並びが同じになる",
    ),
    "P2": ("時間を通した性質", "平常時は提案を出さず、条件が続いてもクールタイムを破らない"),
    "P3": ("時間を通した性質", "観測の揺れを、需要推定と提案が広げない"),
    "P4": ("時間を通した性質", "履歴が短くても動き、劣る点を観測要素ごとに明示する"),
    "P5": ("時間を通した性質", "すべての判定で、出した理由と出さなかった理由を読める"),
    "P6": ("時間を通した性質", "提案どうしが矛盾しない"),
    "P7": ("時間を通した性質", "調整パラメータを増やさない"),
    "latency": ("時間を通した性質", "変化が始まってから最初の提案までの遅れ"),
    "refire": ("時間を通した性質", "続けて起きる発火の間隔"),
}

SITUATIONS: dict[str, str] = {
    "steady": "平常",
    "entry_peak": "入場の集中",
    "egress_peak": "退場の集中",
    "internal_peak": "場内の移動の集中（人気の展示、乗換）",
    "queue": "待ち列と滞留",
    "capacity_drop": "設備の容量の低下（保守、閉鎖）",
    "hazard": "危険と過密（危険フラグ）",
    "recovery": "回復（危険の解除、入場の再開）",
    "mode_switch": "運用の切り替え（可変通路）",
    "cold_start": "開始の直後（履歴が短い）",
    "evacuation": "避難と緊急の対応",
}

STRUCTURES: dict[str, str] = {
    "linear": "一本道",
    "branch": "分岐",
    "parallel": "並行する経路",
    "closed": "入退出点のない環状（Closed）",
    "oneway": "一方通行",
    "deadend": "袋小路",
    "multilevel": "多層（階段とエレベーター）",
    "reversible": "可変通路",
    "multi_gate": "複数の入退出点",
    "dense": "密なグラフ",
}

SCALES: dict[str, str] = {
    "S": "小（ノード 7 以下）",
    "M": "中（ノード 8〜14）",
    "L": "大（ノード 15〜20、エッジ 100 以下）",
    "over": "上限超過（ノード 21 以上かエッジ 101 以上）",
}

OBSERVATIONS: dict[str, str] = {
    "vector": "方向別の流量を測るルート",
    "scalar": "方向を測らないルート（SCALAR）",
    "lineless": "停滞だけを測り、ライン通過を測らないルート",
    "unobserved_edge": "観測点のないルート",
    "unobserved_node": "人数を測らない滞在ポイント",
    "multi_device": "複数の端末が報告する",
    "staggered": "端末の送信のタイミングがずれる",
    "short_history": "履歴が 4 時間に満たない",
    "gain_unknown": "観測点ごとのゲインが分からない",
}

TIME_SHAPES: dict[str, str] = {
    "single": "1 サイクル（単発）",
    "step": "段差",
    "ramp": "一定の速さで増える",
    "slow": "ゆっくり増える（45 分で 4 倍）",
    "waves": "増減を繰り返す",
    "exp": "割合で増え続ける",
    "dip": "一時的に減る",
    "bursts": "短い山が周期的に来る",
    "fill_drain": "滞在ポイントにたまって、はける",
}

AXES: dict[str, tuple[str, dict[str, str]]] = {
    "situation": ("状況", SITUATIONS),
    "scale": ("規模", SCALES),
    "structure": ("会場の構造", STRUCTURES),
    "observation": ("観測点の配置", OBSERVATIONS),
    "time_shape": ("時間の変化", TIME_SHAPES),
}

COVERED_ELSEWHERE: dict[tuple[str, str], str] = {
    (
        "situation",
        "evacuation",
    ): "対象外。要件は通常運営の誘導だけを扱い、避難と法的な対処を含まない",
    ("scale", "over"): "単体テスト tests/service/test_handler.py（error_size_exceeded）",
    (
        "observation",
        "gain_unknown",
    ): "単体テスト tests/detection と hoakari-root proofs/flow_control の G、experiments/degraded_operation",
}

BEHAVIOR_ELSEWHERE: dict[str, str] = {
    "P5": "timeline の全シナリオで explained を測る。自動の合否の基準はない",
    "P7": "対象外。設計の規則で、シナリオの結果では確かめられない",
}

BEHAVIOR_GAPS: dict[str, str] = {
    "R2": "未カバー。方向の変更を出すシナリオがない。可変通路の 2 シナリオは既知の未達",
    "P6": "未カバー。提案どうしの矛盾を調べるシナリオと指標がない",
}

UNCOVERED: dict[tuple[str, str], str] = {
    ("scale", "M"): "未カバー。ノード 8〜14 の会場がない",
    (
        "situation",
        "mode_switch",
    ): "未カバー。可変通路の 2 シナリオは発火せず、方向の変更も出ない（既知の未達）",
    (
        "situation",
        "egress_peak",
    ): "未カバー。退場のシナリオは stadium-egress-concourse だけで、既知の未達",
    ("structure", "reversible"): "未カバー。可変通路の 2 シナリオは既知の未達",
}


@dataclass(frozen=True)
class Expect:
    verdict: str | None = None
    evidence: frozenset[str] = frozenset()
    triggered: frozenset[str] = frozenset()
    mode: str | None = None
    solver: str | None = None
    degraded: bool | None = None
    prefers: tuple[tuple[str, str], ...] = ()
    uses: frozenset[str] = frozenset()
    boundary: frozenset[tuple[str, str]] = frozenset()
    restriction: frozenset[tuple[str, str]] = frozenset()
    direction_change: frozenset[str] = frozenset()


@dataclass(frozen=True)
class Entry:
    behavior: str
    purpose: str
    situation: str
    structure: tuple[str, ...]
    expect: Expect
    known_gap: str = ""
    note: str = ""


def _e(
    *,
    verdict: str | None = None,
    evidence: Iterable[str] = (),
    triggered: Iterable[str] = (),
    mode: str | None = None,
    solver: str | None = None,
    degraded: bool | None = None,
    prefers: tuple[tuple[str, str], ...] = (),
    uses: Iterable[str] = (),
    boundary: Iterable[tuple[str, str]] = (),
    restriction: Iterable[tuple[str, str]] = (),
    direction_change: Iterable[str] = (),
) -> Expect:
    return Expect(
        verdict=verdict,
        evidence=frozenset(evidence),
        triggered=frozenset(triggered),
        mode=mode,
        solver=solver,
        degraded=degraded,
        prefers=prefers,
        uses=frozenset(uses),
        boundary=frozenset(boundary),
        restriction=frozenset(restriction),
        direction_change=frozenset(direction_change),
    )


ENTRIES: dict[str, Entry] = {
    "single-route-surge": Entry(
        "T1",
        "入口のルート 1 本で停滞警戒と急増がそろうと発火する",
        "entry_peak",
        ("branch", "parallel"),
        _e(
            verdict="TRIGGERED",
            evidence={"SurgeEvidence", "HighStagnationEvidence"},
            triggered={"e_in_j1"},
        ),
    ),
    "multi-route-surge": Entry(
        "T1",
        "続く 2 本のルートが同時に条件を満たすと、両方を起点に発火する",
        "internal_peak",
        ("branch", "parallel"),
        _e(verdict="TRIGGERED", triggered={"e_in_j1", "e_j1_hallA"}),
    ),
    "normal-no-trigger": Entry(
        "T3",
        "急増も停滞もない平常時は発火しない",
        "steady",
        ("branch", "parallel"),
        _e(verdict="NO_TRIGGER"),
    ),
    "high-stagnation": Entry(
        "T3",
        "停滞が続いても、ライン通過がなく急増を判定できないルートでは発火しない",
        "queue",
        ("branch", "parallel"),
        _e(verdict="NO_TRIGGER"),
    ),
    "surge-fourfold-ramp-at-threshold-5": Entry(
        "T2",
        "15 分で 4 倍に増える流れは、しきい値 5 %/分なら発火する",
        "entry_peak",
        ("branch", "parallel"),
        _e(verdict="TRIGGERED", evidence={"SurgeEvidence"}),
    ),
    "surge-fourfold-ramp-at-threshold-10": Entry(
        "T2",
        "同じ流れでも、しきい値 10 %/分なら発火しない",
        "entry_peak",
        ("branch", "parallel"),
        _e(verdict="NO_TRIGGER"),
    ),
    "puncture-scalar-corridor": Entry(
        "T4",
        "方向を測らない通路で流量が自己の P90 を超え滞在が伸びると、パンクトリガーで発火する",
        "internal_peak",
        ("branch", "parallel"),
        _e(verdict="TRIGGERED", evidence={"PunctureEvidence"}, triggered={"e_j1_j2"}),
    ),
    "danger-flag-edge": Entry(
        "T5",
        "ルートの危険フラグで発火し、そのルートを避ける配分になる",
        "hazard",
        ("branch", "parallel"),
        _e(
            verdict="TRIGGERED",
            evidence={"DangerEvidence"},
            prefers=(("e_j1_hallA", "e_j1_hallB"),),
        ),
    ),
    "danger-flag-node": Entry(
        "T5",
        "ポイントの危険フラグで発火する",
        "hazard",
        ("branch", "parallel"),
        _e(verdict="TRIGGERED", evidence={"DangerEvidence"}, triggered={"hallA"}),
        note="通過量の上限が配分に入ったことは確かめていない",
    ),
    "cooldown-skip": Entry(
        "T6",
        "クールタイム中でトリガーがなければ、下流を動かさない",
        "steady",
        ("branch", "parallel"),
        _e(verdict="SKIPPED_COOLDOWN"),
    ),
    "cooldown-queued": Entry(
        "T6",
        "クールタイム中のトリガーは、多様性の条件を満たすまでキューに積む",
        "entry_peak",
        ("branch", "parallel"),
        _e(verdict="QUEUED"),
    ),
    "queue-burst-fire": Entry(
        "T6",
        "キューの起点のルートがしきい値を超えると、クールタイム中でもまとめて発火する",
        "internal_peak",
        ("branch", "parallel"),
        _e(verdict="TRIGGERED", evidence={"QueueDiversityEvidence", "QueuedEvidence"}),
    ),
    "warmup-skip": Entry(
        "T7",
        "すべての対象がウォームアップ中なら、条件がそろっても発火しない",
        "cold_start",
        ("branch", "parallel"),
        _e(verdict="SKIPPED_WARMUP"),
    ),
    "open-mode": Entry(
        "E1",
        "入退出点のあるグラフを Open モードで解く",
        "entry_peak",
        ("linear",),
        _e(verdict="TRIGGERED", mode="OPEN"),
    ),
    "closed-mode": Entry(
        "E1",
        "入退出点のない環状のグラフを Closed モードで解く",
        "internal_peak",
        ("closed",),
        _e(verdict="TRIGGERED", mode="CLOSED"),
    ),
    "expo-single-hall-surge": Entry(
        "E2",
        "観測点のない一方通行の周回路を、需要の補完で迂回に使う",
        "internal_peak",
        ("oneway", "branch"),
        _e(verdict="TRIGGERED", triggered={"e_con_A"}, uses={"e_loop_CA"}),
    ),
    "expo-multi-hall-surge": Entry(
        "E2",
        "2 つのホールが同時に混み、人数を測らないホールがあっても、両方を起点に提案を出す",
        "internal_peak",
        ("oneway", "branch"),
        _e(verdict="TRIGGERED", triggered={"e_con_A", "e_con_B"}),
    ),
    "expo-oneway-unobserved": Entry(
        "E2",
        "観測点の少ない会場で、入口の急増に提案を出す",
        "entry_peak",
        ("oneway", "branch"),
        _e(verdict="TRIGGERED", triggered={"e_gate_lobby"}),
        note="観測のない周回路には流れが配分されない",
    ),
    "station-transfer-peak": Entry(
        "R1",
        "乗換の集中で混んだ連絡通路から、観測点のない地下通路へ流れを移す",
        "internal_peak",
        ("parallel", "multi_gate"),
        _e(verdict="TRIGGERED", prefers=(("e_underpass", "e_passage"),)),
    ),
    "crossing-detour": Entry(
        "R1",
        "混んだ主通路から、並行する 2 本のバイパスへ流れを移す",
        "internal_peak",
        ("parallel",),
        _e(verdict="TRIGGERED", prefers=(("e_n1a", "e_main"), ("e_s1a", "e_main"))),
    ),
    "crossing-oneway": Entry(
        "R1",
        "バイパスが一方通行のときも、向きの合うバイパスへ流れを移す",
        "internal_peak",
        ("parallel", "oneway"),
        _e(verdict="TRIGGERED", prefers=(("e_n1a", "e_main"),)),
        note="方向属性はすべて KEEP で、方向の変更は出ない",
    ),
    "expo-approach-capacity": Entry(
        "R1",
        "ホールへの直行路の容量が下がると、一方通行の周回路へ迂回させる",
        "capacity_drop",
        ("oneway", "branch"),
        _e(verdict="TRIGGERED", prefers=(("e_loop_CA", "e_con_A"),)),
    ),
    "station-platform-closure": Entry(
        "R1",
        "片方の階段の容量が下がると、もう一方の階段へ誘導する",
        "capacity_drop",
        ("parallel", "multilevel"),
        _e(
            verdict="TRIGGERED",
            evidence={"DangerEvidence"},
            prefers=(("e_stairs_b", "e_stairs_a"),),
        ),
    ),
    "festival-gate-split": Entry(
        "R1",
        "入場の急増を、フード広場とメインステージの 2 系統へ分ける",
        "entry_peak",
        ("branch",),
        _e(
            verdict="TRIGGERED",
            uses={"e_food", "e_stage"},
            restriction={("e_gate_plaza", "LIMIT")},
        ),
    ),
    "school-north-stair-peak": Entry(
        "R1",
        "6 階へ集まる流れで混んだ北階段（3〜4 階）から、ほかの縦の経路へ移す",
        "internal_peak",
        ("multilevel", "parallel"),
        _e(verdict="TRIGGERED", prefers=(("e_south_stairs_f3_4", "e_north_stairs_f3_4"),)),
        note="最も重要度が高いのは観測点のないエレベーター（1.0）で、南階段は 0.21",
    ),
    "school-south-stair-peak": Entry(
        "R1",
        "北階段が下り専用の時間帯に、混んだ南階段（2〜3 階）から移す",
        "internal_peak",
        ("multilevel", "parallel"),
        _e(verdict="TRIGGERED", prefers=(("e_north_stairs_f2_3", "e_south_stairs_f2_3"),)),
        note="最も重要度が高いのは観測点のないエレベーター（1.0）で、北階段は 0.20",
    ),
    "school-north-stair-maintenance": Entry(
        "R1",
        "保守で容量の下がった北階段（4〜5 階）を避ける",
        "capacity_drop",
        ("multilevel", "parallel"),
        _e(verdict="TRIGGERED", prefers=(("e_south_stairs_f4_5", "e_north_stairs_f4_5"),)),
        note="最も重要度が高いのは観測点のないエレベーター（1.0）で、南階段は 0.22",
    ),
    "reversible-corridor-flip": Entry(
        "R2",
        "退場の需要が増えたとき、入場向きの可変通路を双方向に戻す（RELEASE_ONEWAY）",
        "mode_switch",
        ("reversible",),
        _e(verdict="TRIGGERED", direction_change={"RELEASE_ONEWAY"}),
        known_gap="発火しない（NO_TRIGGER）。--force で下流を動かしても方向属性は KEEP のまま",
    ),
    "stadium-egress-concourse": Entry(
        "R2",
        "退場のピークで、入場向きのまま残った可変コンコースを双方向に戻す",
        "mode_switch",
        ("reversible", "multi_gate", "branch"),
        _e(verdict="TRIGGERED", direction_change={"RELEASE_ONEWAY"}),
        known_gap="発火しない（NO_TRIGGER）。--force で下流を動かしても方向属性は KEEP のまま",
    ),
    "expo-gate-overcrowded": Entry(
        "R3",
        "入口の通路が過密になると、入口で入場の停止を提案する",
        "hazard",
        ("oneway", "branch"),
        _e(verdict="TRIGGERED", boundary={("gate", "PAUSE_INGRESS")}),
    ),
    "expo-incident-resume": Entry(
        "R3",
        "前回止めた入場を、過密が解けたあとに再開する",
        "recovery",
        ("oneway", "branch"),
        _e(verdict="TRIGGERED", boundary={("gate", "RESUME")}),
    ),
    "expo-danger-hall": Entry(
        "T5",
        "一方通行の会場で、ホールの危険フラグで発火する",
        "hazard",
        ("oneway", "branch"),
        _e(verdict="TRIGGERED", evidence={"DangerEvidence"}, triggered={"hallB"}),
        note="通過量の上限が配分に入ったことは確かめていない",
    ),
    "restriction-undrainable": Entry(
        "R4",
        "迂回できない袋小路の滞留に、上流の通行制限を提案する",
        "queue",
        ("deadend", "branch"),
        _e(verdict="TRIGGERED", restriction={("e_gate_lobby", "LIMIT")}),
    ),
    "museum-special-exhibit-limit": Entry(
        "R4",
        "特別展の待ち列に、上流で整理入場の制限を提案する",
        "queue",
        ("deadend", "branch"),
        _e(verdict="TRIGGERED", restriction={("e_entrance_foyer", "LIMIT")}),
    ),
    "infeasible-fallback": Entry(
        "R5",
        "法規制で固定した向きが到達可能性を破ると、方向を固定した LP に切り替える",
        "hazard",
        ("linear", "oneway"),
        _e(verdict="TRIGGERED", solver="INFEASIBLE", degraded=True),
    ),
    "stress-design-limit": Entry(
        "R6",
        "上限の規模（ノード 20、エッジ 100）のグラフで、軽量分解で解く",
        "entry_peak",
        ("dense", "multi_gate"),
        _e(verdict="TRIGGERED", solver="LIGHTWEIGHT"),
    ),
    "observation-as-sent": Entry(
        "X1",
        "Observation が今送っている形（停滞の観測と履歴が空）では、急増中でも発火しない",
        "entry_peak",
        ("branch", "parallel"),
        _e(verdict="NO_TRIGGER"),
    ),
    "observation-with-history": Entry(
        "X1",
        "停滞の観測と直近 30 サイクルの履歴を足すと発火する",
        "entry_peak",
        ("branch", "parallel"),
        _e(verdict="TRIGGERED"),
    ),
}

PRESET_STRUCTURE: dict[str, tuple[str, ...]] = {
    "venue": ("branch", "parallel"),
    "school": ("multilevel", "parallel"),
    "closed-ring": ("closed",),
}


def scale_of(nodes: int, edges: int) -> str:
    if nodes > 20 or edges > 100:
        return "over"
    if nodes >= 15:
        return "L"
    if nodes >= 8:
        return "M"
    return "S"


def observation_tags(scenario: Scenario) -> tuple[str, ...]:
    obs = scenario.observations
    flows = {a.edge_id for a in obs.arc_flows}
    scalars = {a.edge_id for a in obs.arc_scalar_flows}
    stagnations = {a.edge_id for a in obs.arc_stagnations}
    occupied = {n.node_id for n in obs.node_occupancies}
    edges = scenario.graph.edges
    tags = []
    if flows:
        tags.append("vector")
    if any(e.observation_type.value == "SCALAR" for e in edges):
        tags.append("scalar")
    if any(e.edge_id in stagnations and e.edge_id not in flows | scalars for e in edges):
        tags.append("lineless")
    if any(e.edge_id not in flows | scalars | stagnations for e in edges):
        tags.append("unobserved_edge")
    if any(
        n.kind != NodeKind.TRANSIT_ONLY and not n.has_active_boundary and n.node_id not in occupied
        for n in scenario.graph.nodes
    ):
        tags.append("unobserved_node")
    return tuple(tags)


@dataclass(frozen=True)
class Row:
    name: str
    kind: str
    behaviors: tuple[str, ...]
    purpose: str
    tags: dict[str, tuple[str, ...]] = field(default_factory=dict)
    checks: tuple[str, ...] = ()
    known_gap: str = ""
    note: str = ""


def single_rows(scenarios: dict[str, Scenario]) -> list[Row]:
    rows = []
    for name, entry in ENTRIES.items():
        scenario = scenarios[name]
        graph = scenario.graph
        rows.append(
            Row(
                name=name,
                kind="single",
                behaviors=(entry.behavior,),
                purpose=entry.purpose,
                tags={
                    "situation": (entry.situation,),
                    "scale": (scale_of(len(graph.nodes), len(graph.edges)),),
                    "structure": entry.structure,
                    "observation": observation_tags(scenario),
                    "time_shape": ("single",),
                },
                checks=describe(entry.expect),
                known_gap=entry.known_gap,
                note=entry.note,
            )
        )
    return rows


def _shape_tags(scenario: TimelineScenario) -> tuple[str, ...]:
    spec = scenario.spec
    kinds: set[str] = set()
    for demand in spec.demands:
        shape = demand.shape
        while shape is not None:
            if shape.kind == "ramp":
                kinds.add("slow" if shape.ramp_min >= 45.0 else "ramp")
            elif shape.kind == "burst":
                kinds.add("dip" if shape.factor < 1.0 else "bursts")
            elif shape.kind in ("step", "waves", "exp"):
                kinds.add(shape.kind)
            elif shape.kind == "pulse":
                kinds.add("fill_drain")
            shape = shape.then
    return tuple(sorted(kinds))


def timeline_rows() -> list[Row]:
    rows = []
    for name, scenario in TIMELINE_SCENARIOS.items():
        spec = scenario.spec
        situation = ["steady"] if spec.onset_min is None else ["internal_peak"]
        if spec.standing:
            situation.append("queue")
        if spec.history_min < 240.0:
            situation.append("cold_start")
        observation = ["vector"]
        if len(spec.devices) > 1:
            observation.append("multi_device")
            if len({d.offset_s for d in spec.devices}) > 1:
                observation.append("staggered")
        if spec.history_min < 240.0:
            observation.append("short_history")
        nodes = {"venue": 6, "school": 20, "closed-ring": 6}[spec.preset]
        edges = {"venue": 7, "school": 29, "closed-ring": 6}[spec.preset]
        rows.append(
            Row(
                name=name,
                kind="timeline",
                behaviors=tuple(scenario.falsifies.split()),
                purpose="",
                tags={
                    "situation": tuple(situation),
                    "scale": (scale_of(nodes, edges),),
                    "structure": PRESET_STRUCTURE[spec.preset],
                    "observation": tuple(observation),
                    "time_shape": _shape_tags(scenario),
                },
            )
        )
    return rows


def describe(expect: Expect) -> tuple[str, ...]:
    out = []
    if expect.verdict:
        out.append(f"判定 {expect.verdict}")
    if expect.evidence:
        out.append("根拠に " + "、".join(sorted(expect.evidence)))
    if expect.triggered:
        out.append("起点に " + "、".join(sorted(expect.triggered)))
    if expect.mode:
        out.append(f"モード {expect.mode}")
    if expect.solver:
        out.append(f"ソルバーの状態 {expect.solver}")
    if expect.degraded is not None:
        out.append("フォールバックした" if expect.degraded else "フォールバックしない")
    for alt, hot in expect.prefers:
        out.append(f"重要度 {alt} > {hot}")
    if expect.uses:
        out.append("流れを配分 " + "、".join(sorted(expect.uses)))
    for node, action in sorted(expect.boundary):
        out.append(f"境界の制御 {node} {action}")
    for edge, action in sorted(expect.restriction):
        out.append(f"通行制限 {edge} {action}")
    if expect.direction_change:
        out.append("方向の変更 " + "、".join(sorted(expect.direction_change)))
    return tuple(out)


def _importance(summary: dict[str, Any]) -> dict[str, float]:
    out: dict[str, float] = {}
    for edge, _direction, value in summary.get("optimization", {}).get(
        "route_importance_nonzero", []
    ):
        out[edge] = max(out.get(edge, 0.0), value)
    return out


def failures(expect: Expect, summary: dict[str, Any]) -> list[str]:
    out = []
    opt = summary.get("optimization", {})
    if expect.verdict and summary["verdict"] != expect.verdict:
        out.append(f"verdict {summary['verdict']} != {expect.verdict}")
    missing = expect.evidence - set(summary["evidence_kinds"])
    if missing:
        out.append(f"evidence missing {sorted(missing)}")
    missing = expect.triggered - set(summary["triggered_edges"]) - set(summary["triggered_nodes"])
    if missing:
        out.append(f"triggered missing {sorted(missing)}")
    if expect.mode and summary["mode"] != expect.mode:
        out.append(f"mode {summary['mode']} != {expect.mode}")
    needs_opt = (
        expect.solver
        or expect.degraded is not None
        or expect.prefers
        or expect.uses
        or expect.boundary
        or expect.restriction
        or expect.direction_change
    )
    if needs_opt and not opt:
        return [*out, "optimization did not run"]
    if expect.solver and opt["solver_status"] != expect.solver:
        out.append(f"solver {opt['solver_status']} != {expect.solver}")
    if expect.degraded is not None and opt["degraded_mode"] != expect.degraded:
        out.append(f"degraded {opt['degraded_mode']} != {expect.degraded}")
    importance = _importance(summary)
    for alt, hot in expect.prefers:
        if importance.get(alt, 0.0) <= importance.get(hot, 0.0):
            out.append(
                f"importance {alt}={importance.get(alt, 0.0)} <= {hot}={importance.get(hot, 0.0)}"
            )
    unused = {e for e in expect.uses if importance.get(e, 0.0) <= 0.0}
    if unused:
        out.append(f"unused {sorted(unused)}")
    missing = expect.boundary - {tuple(b) for b in opt.get("boundary_controls", [])}
    if missing:
        out.append(f"boundary missing {sorted(missing)}")
    actual = {(r["edge_id"], r["action"]) for r in opt.get("restriction_proposals", [])}
    if expect.restriction - actual:
        out.append(f"restriction missing {sorted(expect.restriction - actual)}")
    changes = set(opt.get("direction_change_types", {}))
    if expect.direction_change - changes:
        out.append(
            f"direction changes {sorted(changes)} lack {sorted(expect.direction_change - changes)}"
        )
    return out


def coverage(rows: Iterable[Row]) -> dict[tuple[str, str], list[str]]:
    cells: dict[tuple[str, str], list[str]] = {
        (axis, level): [] for axis, (_label, levels) in AXES.items() for level in levels
    }
    for row in rows:
        if row.known_gap:
            continue
        for axis, levels in row.tags.items():
            for level in levels:
                cells[(axis, level)].append(row.name)
    return cells


def behavior_coverage(rows: Iterable[Row]) -> dict[str, list[str]]:
    cells: dict[str, list[str]] = {b: [] for b in BEHAVIORS}
    for row in rows:
        if row.known_gap:
            continue
        for behavior in row.behaviors:
            cells[behavior].append(row.name)
    return cells


GENERATED_START = "<!-- generated by `python -m devtools catalog`: start -->"
GENERATED_END = "<!-- generated by `python -m devtools catalog`: end -->"


def _names(names: list[str]) -> str:
    return "、".join(f"`{n}`" for n in names)


def render(rows: list[Row]) -> str:
    single = [r for r in rows if r.kind == "single"]
    timeline = [r for r in rows if r.kind == "timeline"]
    out = [GENERATED_START, "", "### 目的ごとのシナリオ", ""]
    group = None
    for behavior, (family, text) in BEHAVIORS.items():
        if family != group:
            group = family
            out += [f"#### {family}", ""]
        out += [f"**{behavior}**: {text}", ""]
        mine = [r for r in single if behavior in r.behaviors]
        if mine:
            out += ["| シナリオ | 確かめること | 合否の基準 | 備考 |", "| --- | --- | --- | --- |"]
            for r in mine:
                remark = f"既知の未達: {r.known_gap}" if r.known_gap else r.note
                out.append(f"| `{r.name}` | {r.purpose} | {'、'.join(r.checks)} | {remark} |")
            out.append("")
        names = [r.name for r in timeline if behavior in r.behaviors]
        if names:
            out += [f"timeline（{len(names)} 件）: {_names(names)}", ""]
        if not mine and not names:
            reason = BEHAVIOR_GAPS.get(behavior) or BEHAVIOR_ELSEWHERE.get(behavior, "")
            out += [f"シナリオなし。{reason}", ""]
    out += ["### 網羅の表", ""]
    cells_single = coverage(single)
    cells_timeline = coverage(timeline)
    for axis, (label, levels) in AXES.items():
        out += [
            f"#### {label}",
            "",
            "| 水準 | 単発のシナリオ | timeline | シナリオのない理由 |",
            "| --- | --- | --- | --- |",
        ]
        for level, text in levels.items():
            key = (axis, level)
            count = len(cells_timeline[key])
            reason = UNCOVERED.get(key) or COVERED_ELSEWHERE.get(key, "")
            out.append(f"| {text} | {_names(cells_single[key])} | {count or ''} | {reason} |")
        out.append("")
    out.append(GENERATED_END)
    return "\n".join(out)


def all_rows(scenarios: dict[str, Scenario]) -> list[Row]:
    return single_rows(scenarios) + timeline_rows()


def replace_generated(text: str, generated: str) -> str:
    head, rest = text.split(GENERATED_START, 1)
    _, tail = rest.split(GENERATED_END, 1)
    return head + generated + tail
