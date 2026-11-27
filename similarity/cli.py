"""命令行入口。"""

import argparse
import sys
from typing import List, Optional, Sequence

from .geometry import (
    area_ratio,
    aa_similar,
    format_number,
    missing_side,
    perimeter_ratio,
    sas_similar,
    scale_sides,
    sss_similar,
    third_angle,
    validate_sides,
    volume_ratio,
)
from .questions import make_questions
from .render import render_demo, render_sheet


def _ensure_utf8_console() -> None:
    """尽量把标准输出与标准错误切换到 UTF-8，失败时忽略。"""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        try:
            reconfigure(encoding="utf-8")
        except (ValueError, OSError):
            pass


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="similarity",
        description="初中数学相似三角形工具：求对应边、缩放、判定相似、比例与练习纸。",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    missing = subparsers.add_parser("missing", help="已知 a : a2 = b : b2，求 b2")
    missing.add_argument("--a", type=float, required=True, help="第一组的第一条边 a")
    missing.add_argument("--b", type=float, required=True, help="第一组的第二条边 b")
    missing.add_argument("--a2", type=float, required=True, help="第二组中与 a 对应的边 a2")

    scale = subparsers.add_parser("scale", help="按相似比缩放三边")
    scale.add_argument("--a", type=float, required=True, help="第一条边")
    scale.add_argument("--b", type=float, required=True, help="第二条边")
    scale.add_argument("--c", type=float, required=True, help="第三条边")
    scale.add_argument("--ratio", type=float, required=True, help="相似比 k，0 < k <= 1000")

    judge = subparsers.add_parser("judge", help="判断两个三角形是否相似")
    judge.add_argument("--mode", choices=["sss", "aa", "sas"], required=True, help="判定方法")
    judge.add_argument("--sides", help="第一组三边，逗号分隔，如 3,4,5")
    judge.add_argument("--sides2", help="第二组三边，逗号分隔，如 6,8,10")
    judge.add_argument("--angles", help="第一组两个角，逗号分隔，如 50,60")
    judge.add_argument("--angles2", help="第二组两个角，逗号分隔，如 50,60")
    judge.add_argument("--a", type=float, help="第一组第一条边")
    judge.add_argument("--b", type=float, help="第一组第二条边")
    judge.add_argument("--angle", type=float, help="第一组夹角")
    judge.add_argument("--a2", type=float, help="第二组第一条边")
    judge.add_argument("--b2", type=float, help="第二组第二条边")
    judge.add_argument("--angle2", type=float, help="第二组夹角")

    ratio = subparsers.add_parser("ratio", help="输出周长比、面积比与体积比")
    ratio.add_argument("--ratio", type=float, required=True, help="相似比 k，0 < k <= 1000")

    sheet = subparsers.add_parser("sheet", help="生成 A4 练习纸")
    sheet.add_argument("--count", type=int, default=8, help="题目数量，1..50")
    sheet.add_argument("--seed", type=int, default=1, help="随机种子，0..2**31-1")
    sheet.add_argument("-o", "--output", required=True, help="输出 HTML 文件路径")
    sheet.add_argument("--answers", action="store_true", help="附带参考答案")

    demo = subparsers.add_parser("demo", help="生成判定方法与例题页面")
    demo.add_argument("-o", "--output", required=True, help="输出 HTML 文件路径")

    return parser


def _parse_numbers(text: Optional[str], name: str, expected: int) -> List[float]:
    """把逗号分隔的数字文本解析成浮点列表。"""
    if text is None:
        raise ValueError("%s 不能为空" % name)
    if not isinstance(text, str):
        raise ValueError("%s 必须是逗号分隔的数字" % name)
    parts = [part.strip() for part in text.split(",")]
    if len(parts) != expected:
        raise ValueError("%s 必须包含 %d 个数字，收到 %d 个" % (name, expected, len(parts)))
    values: List[float] = []
    for index, part in enumerate(parts):
        if part == "":
            raise ValueError("%s 的第 %d 个数字为空" % (name, index + 1))
        try:
            values.append(float(part))
        except ValueError:
            raise ValueError("%s 的第 %d 个值不是数字：%s" % (name, index + 1, part)) from None
    return values


def _write_text(path: str, content: str) -> None:
    """写入 UTF-8 文本，OSError 转成中文 ValueError。"""
    if not isinstance(path, str) or path.strip() == "":
        raise ValueError("输出路径不能为空")
    try:
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(content)
    except OSError as exc:
        raise ValueError("无法写入文件 %s：%s" % (path, exc)) from None


def _run_missing(args: argparse.Namespace) -> int:
    value = missing_side(args.a, args.b, args.a2)
    print(
        "%s : %s = %s : %s，b2 = %s"
        % (
            format_number(args.a),
            format_number(args.a2),
            format_number(args.b),
            format_number(value),
            format_number(value),
        )
    )
    return 0


def _run_scale(args: argparse.Namespace) -> int:
    sides = validate_sides([args.a, args.b, args.c])
    scaled = scale_sides(sides, args.ratio)
    print("新三边：%s" % "、".join(format_number(value) for value in scaled))
    print("周长比：%s" % format_number(perimeter_ratio(args.ratio)))
    print("面积比：%s" % format_number(area_ratio(args.ratio)))
    return 0


def _run_judge_sss(args: argparse.Namespace) -> int:
    if args.sides is None or args.sides2 is None:
        raise ValueError("SSS 判定需要同时提供 --sides 与 --sides2")
    first = validate_sides(_parse_numbers(args.sides, "--sides", 3))
    second = validate_sides(_parse_numbers(args.sides2, "--sides2", 3))
    similar = sss_similar(first, second)
    print("判定方法：SSS")
    print("第一组三边（升序）：%s" % "、".join(format_number(value) for value in sorted(first)))
    print("第二组三边（升序）：%s" % "、".join(format_number(value) for value in sorted(second)))
    print("结论：%s" % ("相似" if similar else "不相似"))
    return 0


def _run_judge_aa(args: argparse.Namespace) -> int:
    if args.angles is None or args.angles2 is None:
        raise ValueError("AA 判定需要同时提供 --angles 与 --angles2")
    first = _parse_numbers(args.angles, "--angles", 2)
    second = _parse_numbers(args.angles2, "--angles2", 2)
    similar = aa_similar(first, second)
    print("判定方法：AA")
    print("第一组两角：%s°，%s°，第三角 %s°" % (
        format_number(first[0]),
        format_number(first[1]),
        format_number(third_angle(first)),
    ))
    print("第二组两角：%s°，%s°，第三角 %s°" % (
        format_number(second[0]),
        format_number(second[1]),
        format_number(third_angle(second)),
    ))
    print("结论：%s" % ("相似" if similar else "不相似"))
    return 0


def _run_judge_sas(args: argparse.Namespace) -> int:
    required = [args.a, args.b, args.angle, args.a2, args.b2, args.angle2]
    if any(value is None for value in required):
        raise ValueError("SAS 判定需要同时提供 --a、--b、--angle、--a2、--b2、--angle2")
    similar = sas_similar(args.a, args.b, args.angle, args.a2, args.b2, args.angle2)
    print("判定方法：SAS")
    print("第一组：a = %s，b = %s，夹角 = %s°" % (
        format_number(args.a),
        format_number(args.b),
        format_number(args.angle),
    ))
    print("第二组：a2 = %s，b2 = %s，夹角 = %s°" % (
        format_number(args.a2),
        format_number(args.b2),
        format_number(args.angle2),
    ))
    print("结论：%s" % ("相似" if similar else "不相似"))
    return 0


def _run_judge(args: argparse.Namespace) -> int:
    if args.mode == "sss":
        return _run_judge_sss(args)
    if args.mode == "aa":
        return _run_judge_aa(args)
    return _run_judge_sas(args)


def _run_ratio(args: argparse.Namespace) -> int:
    print("相似比：%s" % format_number(perimeter_ratio(args.ratio)))
    print("周长比：%s" % format_number(perimeter_ratio(args.ratio)))
    print("面积比：%s" % format_number(area_ratio(args.ratio)))
    print("体积比：%s" % format_number(volume_ratio(args.ratio)))
    return 0


def _run_sheet(args: argparse.Namespace) -> int:
    questions = make_questions(args.count, args.seed)
    content = render_sheet(questions, bool(args.answers))
    _write_text(args.output, content)
    print("已生成练习纸：%s（共 %d 题）" % (args.output, len(questions)))
    return 0


def _run_demo(args: argparse.Namespace) -> int:
    content = render_demo()
    _write_text(args.output, content)
    print("已生成判定示例：%s" % args.output)
    return 0


def _run(args: argparse.Namespace) -> int:
    if args.command == "missing":
        return _run_missing(args)
    if args.command == "scale":
        return _run_scale(args)
    if args.command == "judge":
        return _run_judge(args)
    if args.command == "ratio":
        return _run_ratio(args)
    if args.command == "sheet":
        return _run_sheet(args)
    if args.command == "demo":
        return _run_demo(args)
    raise ValueError("未知子命令：%s" % args.command)


def main(argv: Optional[Sequence[str]] = None) -> int:
    _ensure_utf8_console()
    parser = _build_parser()
    if argv is None:
        args = parser.parse_args()
    else:
        args = parser.parse_args(list(argv))
    try:
        return _run(args)
    except (TypeError, ValueError) as exc:
        print("错误：%s" % exc, file=sys.stderr)
        return 2
