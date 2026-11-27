"""相似三角形的核心几何计算与输入校验。"""

import math
from typing import List, Sequence, Tuple

MAX_SIDE: float = 1e6
MAX_RATIO: float = 1000.0
EPS: float = 1e-9
COMPARE_TOL: float = 1e-6


def _to_float(value: object, name: str) -> float:
    """把外部输入转成有限浮点数，非法时抛出中文 ValueError。"""
    if isinstance(value, bool):
        raise ValueError("%s 不能是布尔值" % name)
    try:
        number = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        raise ValueError("%s 必须是数字，收到 %r" % (name, value)) from None
    if math.isnan(number) or math.isinf(number):
        raise ValueError("%s 必须是有限数字" % name)
    return number


def _validate_positive(value: object, name: str) -> float:
    """校验一个正数且不超过 MAX_SIDE。"""
    number = _to_float(value, name)
    if number <= 0:
        raise ValueError("%s 必须大于 0" % name)
    if number > MAX_SIDE:
        raise ValueError("%s 不能超过 %s" % (name, format_number(MAX_SIDE)))
    return number


def _validate_ratio(ratio: float) -> float:
    """校验相似比，要求 0 < k <= 1000。"""
    number = _to_float(ratio, "相似比")
    if number <= 0:
        raise ValueError("相似比必须大于 0")
    if number > MAX_RATIO:
        raise ValueError("相似比不能超过 %s" % format_number(MAX_RATIO))
    return number


def format_number(value: float) -> str:
    """把数值格式化成简洁文本：整数不带小数点，最多保留 6 位小数。"""
    number = _to_float(value, "数值")
    if abs(number - round(number)) < 1e-9:
        return str(int(round(number)))
    text = "%.6f" % number
    text = text.rstrip("0").rstrip(".")
    if text in ("", "-0"):
        return "0"
    return text


def validate_sides(sides: Sequence[float]) -> List[float]:
    """校验三条边：正数、有限、不超过 1e6、满足三角形不等式。"""
    if sides is None:
        raise ValueError("三边不能为空")
    if isinstance(sides, (str, bytes)):
        raise ValueError("三边必须是数字序列，不能是字符串")
    try:
        raw = list(sides)
    except TypeError:
        raise ValueError("三边必须是数字序列") from None
    if len(raw) != 3:
        raise ValueError("三角形必须恰好有 3 条边，收到 %d 条" % len(raw))
    numbers = [_validate_positive(item, "第 %d 条边" % (index + 1)) for index, item in enumerate(raw)]
    for i in range(3):
        for j in range(i + 1, 3):
            k = 3 - i - j
            if numbers[i] + numbers[j] <= numbers[k] + EPS:
                raise ValueError(
                    "三边不满足三角形不等式：%s + %s 必须大于 %s"
                    % (format_number(numbers[i]), format_number(numbers[j]), format_number(numbers[k]))
                )
    return numbers


def missing_side(a: float, b: float, a2: float) -> float:
    """已知 a : a2 = b : b2，求 b2。"""
    first = _validate_positive(a, "a")
    second = _validate_positive(b, "b")
    target = _validate_positive(a2, "a2")
    return second * target / first


def scale_sides(sides: Sequence[float], ratio: float) -> List[float]:
    """按相似比缩放三条边，返回新的三边。"""
    values = validate_sides(sides)
    factor = _validate_ratio(ratio)
    scaled = [value * factor for value in values]
    for value in scaled:
        if math.isnan(value) or math.isinf(value) or value <= 0:
            raise ValueError("缩放后的边长必须是有限的正数")
    return scaled


def _close(x: float, y: float) -> bool:
    """使用 1e-6 相对容差比较两个浮点数。"""
    scale = max(1.0, abs(x), abs(y))
    return abs(x - y) <= COMPARE_TOL * scale


def sss_similar(s1: Sequence[float], s2: Sequence[float]) -> bool:
    """SSS 判定：两组三边排序后对应成比例即相似。"""
    first = sorted(validate_sides(s1))
    second = sorted(validate_sides(s2))
    reference = first[0] / second[0]
    for i in range(1, 3):
        if not _close(first[i] / second[i], reference):
            return False
    return True


def _validate_angle(value: object, name: str) -> float:
    number = _to_float(value, name)
    if number <= 0 or number >= 180:
        raise ValueError("%s 必须在 0 与 180 之间（不含端点）" % name)
    return number


def _validate_angle_pair(angles: Sequence[float], name: str) -> Tuple[float, float]:
    if angles is None:
        raise ValueError("%s 不能为空" % name)
    if isinstance(angles, (str, bytes)):
        raise ValueError("%s 必须是数字序列，不能是字符串" % name)
    try:
        raw = list(angles)
    except TypeError:
        raise ValueError("%s 必须是数字序列" % name) from None
    if len(raw) != 2:
        raise ValueError("%s 必须恰好有 2 个角，收到 %d 个" % (name, len(raw)))
    first = _validate_angle(raw[0], "%s 的第 1 个角" % name)
    second = _validate_angle(raw[1], "%s 的第 2 个角" % name)
    if first + second >= 180.0 - EPS:
        raise ValueError("%s 的两个角之和必须小于 180 度" % name)
    return first, second


def third_angle(angles: Sequence[float]) -> float:
    """由两个角求第三个角。"""
    first, second = _validate_angle_pair(angles, "两个角")
    return 180.0 - first - second


def aa_similar(angles1: Sequence[float], angles2: Sequence[float]) -> bool:
    """AA 判定：两个角对应相等（不计顺序）即相似。"""
    first = sorted(_validate_angle_pair(angles1, "第一组角"))
    second = sorted(_validate_angle_pair(angles2, "第二组角"))
    return _close(first[0], second[0]) and _close(first[1], second[1])


def sas_similar(
    a1: float,
    b1: float,
    angle1: float,
    a2: float,
    b2: float,
    angle2: float,
) -> bool:
    """SAS 判定：两组邻边成比例且夹角相等。"""
    first_a = _validate_positive(a1, "a")
    first_b = _validate_positive(b1, "b")
    second_a = _validate_positive(a2, "a2")
    second_b = _validate_positive(b2, "b2")
    first_angle = _validate_angle(angle1, "angle")
    second_angle = _validate_angle(angle2, "angle2")
    if not _close(first_a / second_a, first_b / second_b):
        return False
    return _close(first_angle, second_angle)


def perimeter_ratio(ratio: float) -> float:
    """周长比等于相似比。"""
    return _validate_ratio(ratio)


def area_ratio(ratio: float) -> float:
    """面积比等于相似比的平方。"""
    value = _validate_ratio(ratio)
    return value * value


def volume_ratio(ratio: float) -> float:
    """体积比等于相似比的立方。"""
    value = _validate_ratio(ratio)
    return value * value * value
