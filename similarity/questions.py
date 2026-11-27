"""相似三角形练习题的生成。"""

import math
import random
from dataclasses import dataclass, field
from typing import List, Sequence, Tuple

from .geometry import format_number, sss_similar, validate_sides

MAX_COUNT: int = 50
MAX_SEED: int = 2 ** 31 - 1

_TRIANGLES: List[Tuple[int, int, int]] = [
    (3, 4, 5),
    (5, 12, 13),
    (6, 8, 10),
    (8, 15, 17),
    (7, 24, 25),
    (9, 12, 15),
    (10, 24, 26),
    (5, 5, 6),
    (6, 6, 8),
    (4, 5, 6),
]


@dataclass
class TriangleFigure:
    """题目中要绘制的三角形：三边、边长标注与角标注。"""

    sides: List[float]
    side_labels: List[str] = field(default_factory=list)
    angle_labels: List[str] = field(default_factory=list)


@dataclass
class Question:
    """一道练习题。"""

    kind: str
    prompt: str
    answer: str
    steps: List[str]
    figures: List[TriangleFigure] = field(default_factory=list)


def _validate_count(count: int) -> int:
    if isinstance(count, bool) or not isinstance(count, int):
        raise ValueError("题目数量必须是整数")
    if count < 1 or count > MAX_COUNT:
        raise ValueError("题目数量必须在 1 到 %d 之间" % MAX_COUNT)
    return count


def _validate_seed(seed: int) -> int:
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("随机种子必须是整数")
    if seed < 0 or seed > MAX_SEED:
        raise ValueError("随机种子必须在 0 到 %d 之间" % MAX_SEED)
    return seed


def _figure(sides: Sequence[float], side_labels: Sequence[str], angle_labels: Sequence[str]) -> TriangleFigure:
    return TriangleFigure(
        sides=[float(value) for value in sides],
        side_labels=[str(label) for label in side_labels],
        angle_labels=[str(label) for label in angle_labels],
    )


def angle_labels(sides: Sequence[float]) -> List[str]:
    """由三边计算三个内角，生成 ∠A=... 形式的标注文本。"""
    first, second, third = validate_sides(sides)

    def angle_of(opposite: float, left: float, right: float) -> float:
        cosine = (left * left + right * right - opposite * opposite) / (2.0 * left * right)
        cosine = min(1.0, max(-1.0, cosine))
        return math.degrees(math.acos(cosine))

    first_angle = angle_of(first, second, third)
    second_angle = angle_of(second, first, third)
    third_angle_value = 180.0 - first_angle - second_angle
    values = [first_angle, second_angle, third_angle_value]
    names = ["A", "B", "C"]
    return [
        "∠%s=%s°" % (names[index], format_number(round(value, 1)))
        for index, value in enumerate(values)
    ]


def _make_missing(rng: random.Random) -> Question:
    a, b, c = rng.choice(_TRIANGLES)
    factor = rng.choice([2, 3])
    a2 = a * factor
    b2 = b * factor
    c2 = c * factor
    first = _figure(
        [a, b, c],
        ["a=%s" % format_number(a), "b=%s" % format_number(b), "c=%s" % format_number(c)],
        angle_labels([a, b, c]),
    )
    second = _figure(
        [a2, b2, c2],
        ["a′=%s" % format_number(a2), "b′=?", "c′=?"],
        ["A′", "B′", "C′"],
    )
    prompt = "已知 △ABC ∽ △A′B′C′，a = %s，b = %s，a′ = %s，求 b′。" % (
        format_number(a),
        format_number(b),
        format_number(a2),
    )
    answer = "b′ = %s" % format_number(b2)
    steps = [
        "相似三角形对应边成比例：a : a′ = b : b′",
        "%s : %s = %s : b′" % (format_number(a), format_number(a2), format_number(b)),
        "b′ = %s × %s ÷ %s = %s" % (
            format_number(b),
            format_number(a2),
            format_number(a),
            format_number(b2),
        ),
    ]
    return Question("missing", prompt, answer, steps, [first, second])


def _make_judge(rng: random.Random) -> Question:
    a, b, c = rng.choice(_TRIANGLES)
    factor = rng.choice([2, 3])
    first_sides = [a, b, c]
    second_sides = [a * factor, b * factor, c * factor]
    if rng.random() < 0.5:
        index = rng.randrange(3)
        second_sides[index] += rng.choice([1, 2, 3])
    similar = sss_similar(first_sides, second_sides)
    first_sorted = sorted(first_sides)
    second_sorted = sorted(second_sides)
    prompt = "判断三边为 %s 的三角形与三边为 %s 的三角形是否相似，并说明依据。" % (
        "、".join(format_number(value) for value in first_sides),
        "、".join(format_number(value) for value in second_sides),
    )
    first_figure = _figure(
        first_sides,
        [format_number(value) for value in first_sides],
        angle_labels(first_sides),
    )
    second_figure = _figure(
        second_sides,
        [format_number(value) for value in second_sides],
        angle_labels(second_sides),
    )
    if similar:
        answer = "相似（SSS：三边对应成比例）"
        steps = [
            "把两组三边分别排序：%s 与 %s" % (
                "、".join(format_number(value) for value in first_sorted),
                "、".join(format_number(value) for value in second_sorted),
            ),
            "对应边之比相等：%s : %s = %s : %s = %s : %s" % (
                format_number(first_sorted[0]),
                format_number(second_sorted[0]),
                format_number(first_sorted[1]),
                format_number(second_sorted[1]),
                format_number(first_sorted[2]),
                format_number(second_sorted[2]),
            ),
        ]
    else:
        answer = "不相似（三边不成同一比例）"
        steps = [
            "把两组三边分别排序：%s 与 %s" % (
                "、".join(format_number(value) for value in first_sorted),
                "、".join(format_number(value) for value in second_sorted),
            ),
            "对应边之比不完全相等，所以不满足 SSS。",
        ]
    return Question("judge", prompt, answer, steps, [first_figure, second_figure])


def _make_ratio(rng: random.Random) -> Question:
    factor = rng.choice([2, 3, 4, 5])
    area = factor * factor
    prompt = "两个相似三角形的相似比为 %s : 1，求它们的周长比与面积比。" % format_number(factor)
    answer = "周长比 %s : 1，面积比 %s : 1" % (format_number(factor), format_number(area))
    steps = [
        "周长比等于相似比：%s : 1" % format_number(factor),
        "面积比等于相似比的平方：%s² : 1² = %s : 1" % (format_number(factor), format_number(area)),
    ]
    return Question("ratio", prompt, answer, steps, [])


def _make_scale(rng: random.Random) -> Question:
    a, b, c = rng.choice(_TRIANGLES)
    factor = rng.choice([2, 3])
    scaled = [a * factor, b * factor, c * factor]
    prompt = "把边长为 %s 的三角形按相似比 %s 放大，求新三角形的三边。" % (
        "、".join(format_number(value) for value in (a, b, c)),
        format_number(factor),
    )
    answer = "、".join(format_number(value) for value in scaled)
    steps = [
        "新边 = 原边 × 相似比 %s" % format_number(factor),
        "%s × %s = %s" % (
            "、".join(format_number(value) for value in (a, b, c)),
            format_number(factor),
            "、".join(format_number(value) for value in scaled),
        ),
    ]
    figure = _figure(
        [a, b, c],
        [format_number(value) for value in (a, b, c)],
        angle_labels([a, b, c]),
    )
    return Question("scale", prompt, answer, steps, [figure])


def make_questions(count: int, seed: int) -> List[Question]:
    """生成 count 道题，同一 seed 结果完全一致。"""
    total = _validate_count(count)
    rng = random.Random(_validate_seed(seed))
    kinds = ["missing", "judge", "ratio", "scale"]
    questions: List[Question] = []
    for index in range(total):
        kind = kinds[index % 4]
        if kind == "missing":
            questions.append(_make_missing(rng))
        elif kind == "judge":
            questions.append(_make_judge(rng))
        elif kind == "ratio":
            questions.append(_make_ratio(rng))
        else:
            questions.append(_make_scale(rng))
    return questions
