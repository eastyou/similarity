"""similarity 的单元测试。"""

import contextlib
import html.parser
import io
import os
import sys
import tempfile
import unittest
from typing import List, Optional, Sequence, Tuple

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from similarity import (
    Question,
    TriangleFigure,
    aa_similar,
    area_ratio,
    format_number,
    make_questions,
    missing_side,
    perimeter_ratio,
    render_demo,
    render_sheet,
    render_triangle,
    sas_similar,
    scale_sides,
    sss_similar,
    third_angle,
    validate_sides,
    volume_ratio,
)
from similarity.cli import main


class _TagCounter(html.parser.HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.tags: List[str] = []

    def handle_starttag(
        self, tag: str, attrs: List[Tuple[str, Optional[str]]]
    ) -> None:
        self.tags.append(tag)


def _parse_html(text: str) -> List[str]:
    parser = _TagCounter()
    parser.feed(text)
    parser.close()
    return parser.tags


def _run_cli(argv: Sequence[str]) -> Tuple[int, str, str]:
    stdout = io.StringIO()
    stderr = io.StringIO()
    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        try:
            code = main(list(argv))
        except SystemExit as exc:
            raw = exc.code
            code = int(raw) if isinstance(raw, int) else 2
    return code, stdout.getvalue(), stderr.getvalue()


class TestValidateSides(unittest.TestCase):
    def test_valid_returns_floats(self) -> None:
        result = validate_sides([3, 4, 5])
        self.assertEqual(result, [3.0, 4.0, 5.0])
        self.assertTrue(all(isinstance(value, float) for value in result))

    def test_valid_accepts_tuple(self) -> None:
        self.assertEqual(validate_sides((6, 8, 10)), [6.0, 8.0, 10.0])

    def test_valid_accepts_float_strings(self) -> None:
        self.assertEqual(validate_sides(["3", "4", "5"]), [3.0, 4.0, 5.0])

    def test_valid_max_side_boundary(self) -> None:
        self.assertEqual(validate_sides([1e6, 1e6, 1e6]), [1e6, 1e6, 1e6])

    def test_rejects_two_sides(self) -> None:
        with self.assertRaises(ValueError) as context:
            validate_sides([3, 4])
        self.assertIn("3 条边", str(context.exception))

    def test_rejects_four_sides(self) -> None:
        with self.assertRaises(ValueError):
            validate_sides([3, 4, 5, 6])

    def test_rejects_empty(self) -> None:
        with self.assertRaises(ValueError):
            validate_sides([])

    def test_rejects_zero_side(self) -> None:
        with self.assertRaises(ValueError) as context:
            validate_sides([0, 4, 5])
        self.assertIn("大于 0", str(context.exception))

    def test_rejects_negative_side(self) -> None:
        with self.assertRaises(ValueError):
            validate_sides([-3, 4, 5])

    def test_rejects_nan(self) -> None:
        with self.assertRaises(ValueError) as context:
            validate_sides([float("nan"), 4, 5])
        self.assertIn("有限", str(context.exception))

    def test_rejects_infinite(self) -> None:
        with self.assertRaises(ValueError):
            validate_sides([float("inf"), 4, 5])

    def test_rejects_bool(self) -> None:
        with self.assertRaises(ValueError) as context:
            validate_sides([True, 4, 5])
        self.assertIn("布尔", str(context.exception))

    def test_rejects_text(self) -> None:
        with self.assertRaises(ValueError):
            validate_sides(["abc", 4, 5])

    def test_rejects_large_side(self) -> None:
        with self.assertRaises(ValueError) as context:
            validate_sides([1e7, 1e7, 1e7])
        self.assertIn("不能超过", str(context.exception))

    def test_rejects_triangle_inequality(self) -> None:
        with self.assertRaises(ValueError) as context:
            validate_sides([1, 2, 5])
        self.assertIn("三角形不等式", str(context.exception))

    def test_rejects_degenerate_triangle(self) -> None:
        with self.assertRaises(ValueError):
            validate_sides([1, 1, 2])

    def test_rejects_none(self) -> None:
        with self.assertRaises(ValueError):
            validate_sides(None)  # type: ignore[arg-type]

    def test_rejects_plain_string(self) -> None:
        with self.assertRaises(ValueError):
            validate_sides("345")  # type: ignore[arg-type]


class TestMissingSide(unittest.TestCase):
    def test_basic_proportion(self) -> None:
        self.assertAlmostEqual(missing_side(3, 4, 6), 8.0)

    def test_decimal_result(self) -> None:
        self.assertAlmostEqual(missing_side(3, 5, 4), 20.0 / 3.0)

    def test_identity_when_scales_equal(self) -> None:
        self.assertAlmostEqual(missing_side(5, 7, 5), 7.0)

    def test_zero_a_rejected(self) -> None:
        with self.assertRaises(ValueError):
            missing_side(0, 4, 6)

    def test_negative_b_rejected(self) -> None:
        with self.assertRaises(ValueError):
            missing_side(3, -4, 6)

    def test_nan_a2_rejected(self) -> None:
        with self.assertRaises(ValueError):
            missing_side(3, 4, float("nan"))

    def test_too_large_rejected(self) -> None:
        with self.assertRaises(ValueError):
            missing_side(1e7, 4, 6)


class TestScaleSides(unittest.TestCase):
    def test_double(self) -> None:
        self.assertEqual(scale_sides([3, 4, 5], 2), [6.0, 8.0, 10.0])

    def test_ratio_one(self) -> None:
        self.assertEqual(scale_sides([3, 4, 5], 1), [3.0, 4.0, 5.0])

    def test_decimal_ratio(self) -> None:
        self.assertEqual(scale_sides([4, 6, 8], 0.5), [2.0, 3.0, 4.0])

    def test_rejects_zero_ratio(self) -> None:
        with self.assertRaises(ValueError):
            scale_sides([3, 4, 5], 0)

    def test_rejects_negative_ratio(self) -> None:
        with self.assertRaises(ValueError):
            scale_sides([3, 4, 5], -2)

    def test_rejects_large_ratio(self) -> None:
        with self.assertRaises(ValueError):
            scale_sides([3, 4, 5], 1001)

    def test_rejects_nan_ratio(self) -> None:
        with self.assertRaises(ValueError):
            scale_sides([3, 4, 5], float("nan"))

    def test_rejects_invalid_sides(self) -> None:
        with self.assertRaises(ValueError):
            scale_sides([1, 2, 100], 2)

    def test_preserves_length(self) -> None:
        self.assertEqual(len(scale_sides([3, 4, 5], 3)), 3)


class TestSSSSimilar(unittest.TestCase):
    def test_similar(self) -> None:
        self.assertTrue(sss_similar([3, 4, 5], [6, 8, 10]))

    def test_similar_with_reordered_sides(self) -> None:
        self.assertTrue(sss_similar([5, 3, 4], [10, 6, 8]))

    def test_same_triangle(self) -> None:
        self.assertTrue(sss_similar([7, 8, 9], [7, 8, 9]))

    def test_not_similar(self) -> None:
        self.assertFalse(sss_similar([3, 4, 5], [6, 8, 11]))

    def test_tolerance_close_enough(self) -> None:
        self.assertTrue(sss_similar([3, 4, 5], [6, 8, 10.0000004]))

    def test_tolerance_beyond_limit(self) -> None:
        self.assertFalse(sss_similar([3, 4, 5], [6, 8, 10.01]))

    def test_returns_bool(self) -> None:
        self.assertIsInstance(sss_similar([3, 4, 5], [6, 8, 10]), bool)

    def test_invalid_sides_raise(self) -> None:
        with self.assertRaises(ValueError):
            sss_similar([1, 2, 100], [6, 8, 10])


class TestAASimilar(unittest.TestCase):
    def test_similar(self) -> None:
        self.assertTrue(aa_similar([50, 60], [50, 60]))

    def test_order_swapped(self) -> None:
        self.assertTrue(aa_similar([50, 60], [60, 50]))

    def test_third_angle_computed(self) -> None:
        self.assertAlmostEqual(third_angle([50, 60]), 70.0)

    def test_not_similar(self) -> None:
        self.assertFalse(aa_similar([50, 60], [50, 70]))

    def test_tolerance_close_enough(self) -> None:
        self.assertTrue(aa_similar([50, 60], [50.0000004, 60]))

    def test_sum_equals_180_rejected(self) -> None:
        with self.assertRaises(ValueError) as context:
            aa_similar([90, 90], [50, 60])
        self.assertIn("小于 180", str(context.exception))

    def test_sum_over_180_rejected(self) -> None:
        with self.assertRaises(ValueError):
            aa_similar([100, 90], [50, 60])

    def test_zero_angle_rejected(self) -> None:
        with self.assertRaises(ValueError):
            aa_similar([0, 60], [50, 60])

    def test_angle_180_rejected(self) -> None:
        with self.assertRaises(ValueError):
            aa_similar([180, 0], [50, 60])

    def test_one_angle_rejected(self) -> None:
        with self.assertRaises(ValueError):
            aa_similar([50], [50, 60])

    def test_three_angles_rejected(self) -> None:
        with self.assertRaises(ValueError):
            aa_similar([50, 60, 70], [50, 60])

    def test_non_numeric_rejected(self) -> None:
        with self.assertRaises(ValueError):
            aa_similar(["a", 60], [50, 60])

    def test_third_angle_invalid_pair(self) -> None:
        with self.assertRaises(ValueError):
            third_angle([120, 70])


class TestSASSimilar(unittest.TestCase):
    def test_similar(self) -> None:
        self.assertTrue(sas_similar(3, 5, 60, 6, 10, 60))

    def test_ratio_mismatch(self) -> None:
        self.assertFalse(sas_similar(3, 5, 60, 6, 11, 60))

    def test_angle_mismatch(self) -> None:
        self.assertFalse(sas_similar(3, 5, 60, 6, 10, 61))

    def test_tolerance_close_enough(self) -> None:
        self.assertTrue(sas_similar(3, 5, 60, 6, 10, 60.0000004))

    def test_zero_side_rejected(self) -> None:
        with self.assertRaises(ValueError):
            sas_similar(0, 5, 60, 6, 10, 60)

    def test_angle_zero_rejected(self) -> None:
        with self.assertRaises(ValueError):
            sas_similar(3, 5, 0, 6, 10, 60)

    def test_angle_180_rejected(self) -> None:
        with self.assertRaises(ValueError):
            sas_similar(3, 5, 180, 6, 10, 60)

    def test_negative_side_rejected(self) -> None:
        with self.assertRaises(ValueError):
            sas_similar(-3, 5, 60, 6, 10, 60)

    def test_bool_side_rejected(self) -> None:
        with self.assertRaises(ValueError):
            sas_similar(True, 5, 60, 6, 10, 60)

    def test_returns_bool(self) -> None:
        self.assertIsInstance(sas_similar(3, 5, 60, 6, 10, 60), bool)


class TestRatios(unittest.TestCase):
    def test_perimeter_ratio(self) -> None:
        self.assertEqual(perimeter_ratio(2), 2.0)

    def test_area_ratio(self) -> None:
        self.assertEqual(area_ratio(3), 9.0)

    def test_volume_ratio(self) -> None:
        self.assertEqual(volume_ratio(2), 8.0)

    def test_ratio_one(self) -> None:
        self.assertEqual(area_ratio(1), 1.0)

    def test_decimal_ratio(self) -> None:
        self.assertAlmostEqual(area_ratio(1.5), 2.25)

    def test_zero_rejected(self) -> None:
        with self.assertRaises(ValueError):
            perimeter_ratio(0)

    def test_negative_rejected(self) -> None:
        with self.assertRaises(ValueError):
            area_ratio(-2)

    def test_too_large_rejected(self) -> None:
        with self.assertRaises(ValueError):
            volume_ratio(1001)

    def test_nan_rejected(self) -> None:
        with self.assertRaises(ValueError):
            perimeter_ratio(float("nan"))

    def test_consistency(self) -> None:
        ratio = 4.0
        self.assertAlmostEqual(area_ratio(ratio), perimeter_ratio(ratio) ** 2)


class TestQuestions(unittest.TestCase):
    def test_count_eight(self) -> None:
        self.assertEqual(len(make_questions(8, 1)), 8)

    def test_count_one(self) -> None:
        self.assertEqual(len(make_questions(1, 1)), 1)

    def test_count_fifty(self) -> None:
        self.assertEqual(len(make_questions(50, 7)), 50)

    def test_count_zero_rejected(self) -> None:
        with self.assertRaises(ValueError):
            make_questions(0, 1)

    def test_count_too_large_rejected(self) -> None:
        with self.assertRaises(ValueError):
            make_questions(51, 1)

    def test_count_bool_rejected(self) -> None:
        with self.assertRaises(ValueError):
            make_questions(True, 1)  # type: ignore[arg-type]

    def test_count_float_rejected(self) -> None:
        with self.assertRaises(ValueError):
            make_questions(3.5, 1)  # type: ignore[arg-type]

    def test_seed_negative_rejected(self) -> None:
        with self.assertRaises(ValueError):
            make_questions(8, -1)

    def test_seed_too_large_rejected(self) -> None:
        with self.assertRaises(ValueError):
            make_questions(8, 2 ** 31)

    def test_seed_bool_rejected(self) -> None:
        with self.assertRaises(ValueError):
            make_questions(8, True)  # type: ignore[arg-type]

    def test_seed_zero_allowed(self) -> None:
        self.assertEqual(len(make_questions(4, 0)), 4)

    def test_reproducible_with_same_seed(self) -> None:
        self.assertEqual(make_questions(8, 1), make_questions(8, 1))

    def test_different_seed_differs(self) -> None:
        self.assertNotEqual(make_questions(8, 1), make_questions(8, 2))

    def test_all_kinds_present(self) -> None:
        kinds = set(question.kind for question in make_questions(8, 1))
        self.assertEqual(kinds, {"missing", "judge", "ratio", "scale"})

    def test_answers_non_empty(self) -> None:
        for question in make_questions(12, 3):
            self.assertTrue(question.answer.strip())

    def test_steps_non_empty(self) -> None:
        for question in make_questions(12, 3):
            self.assertGreaterEqual(len(question.steps), 1)

    def test_figure_sides_valid(self) -> None:
        for question in make_questions(20, 5):
            for figure in question.figures:
                self.assertEqual(len(validate_sides(figure.sides)), 3)

    def test_question_types(self) -> None:
        for question in make_questions(8, 9):
            self.assertIsInstance(question, Question)
            self.assertTrue(all(isinstance(figure, TriangleFigure) for figure in question.figures))


class TestRender(unittest.TestCase):
    def _question(self, prompt: str) -> Question:
        return Question(
            kind="missing",
            prompt=prompt,
            answer="x<y",
            steps=["a&b"],
            figures=[TriangleFigure(sides=[3.0, 4.0, 5.0], side_labels=["3", "4", "5"])],
        )

    def test_sheet_parseable(self) -> None:
        tags = _parse_html(render_sheet(make_questions(4, 1), False))
        self.assertIn("html", tags)
        self.assertIn("body", tags)
        self.assertIn("svg", tags)

    def test_sheet_with_answers(self) -> None:
        text = render_sheet(make_questions(4, 1), True)
        self.assertIn("参考答案", text)
        self.assertIn("class=\"answers\"", text)

    def test_sheet_without_answers(self) -> None:
        text = render_sheet(make_questions(4, 1), False)
        self.assertNotIn("参考答案", text)

    def test_sheet_reports_count(self) -> None:
        self.assertIn("共 6 题", render_sheet(make_questions(6, 1), False))

    def test_sheet_escapes_prompt(self) -> None:
        text = render_sheet([self._question("<script>alert(1)</script>")], True)
        self.assertNotIn("<script>alert", text)
        self.assertIn("&lt;script&gt;", text)

    def test_sheet_escapes_answer(self) -> None:
        text = render_sheet([self._question("题目")], True)
        self.assertIn("x&lt;y", text)

    def test_sheet_empty_list_valid(self) -> None:
        text = render_sheet([], False)
        self.assertIn("共 0 题", text)
        self.assertGreater(len(_parse_html(text)), 0)

    def test_sheet_none_rejected(self) -> None:
        with self.assertRaises(ValueError):
            render_sheet(None, False)  # type: ignore[arg-type]

    def test_sheet_string_rejected(self) -> None:
        with self.assertRaises(ValueError):
            render_sheet("abc", False)  # type: ignore[arg-type]

    def test_sheet_wrong_item_rejected(self) -> None:
        with self.assertRaises(ValueError):
            render_sheet(["not a question"], False)  # type: ignore[list-item]

    def test_sheet_answers_flag_type(self) -> None:
        with self.assertRaises(ValueError):
            render_sheet([], "yes")  # type: ignore[arg-type]

    def test_triangle_svg_contains_labels(self) -> None:
        figure = TriangleFigure(sides=[3.0, 4.0, 5.0], side_labels=["3", "4", "5"])
        text = render_triangle(figure)
        self.assertTrue(text.startswith("<svg"))
        self.assertIn("polygon", text)
        self.assertIn(">3</text>", text)

    def test_triangle_escapes_labels(self) -> None:
        figure = TriangleFigure(sides=[3.0, 4.0, 5.0], side_labels=["<b>1</b>", "2", "3"])
        text = render_triangle(figure)
        self.assertIn("&lt;b&gt;", text)
        self.assertNotIn("<b>", text)

    def test_triangle_angle_labels(self) -> None:
        figure = TriangleFigure(
            sides=[3.0, 4.0, 5.0],
            side_labels=[],
            angle_labels=["∠A=50°", "∠B=60°", "∠C=70°"],
        )
        text = render_triangle(figure)
        self.assertIn("∠A=50°", text)
        self.assertNotIn(">A</text>", text)

    def test_triangle_invalid_sides(self) -> None:
        with self.assertRaises(ValueError):
            render_triangle(TriangleFigure(sides=[1.0, 2.0, 100.0]))

    def test_triangle_too_small_width(self) -> None:
        with self.assertRaises(ValueError):
            render_triangle(TriangleFigure(sides=[3.0, 4.0, 5.0]), 50, 120)

    def test_triangle_too_small_height(self) -> None:
        with self.assertRaises(ValueError):
            render_triangle(TriangleFigure(sides=[3.0, 4.0, 5.0]), 200, 40)

    def test_triangle_wrong_side_labels(self) -> None:
        with self.assertRaises(ValueError):
            render_triangle(
                TriangleFigure(sides=[3.0, 4.0, 5.0], side_labels=["3", "4"])
            )

    def test_triangle_wrong_angle_labels(self) -> None:
        with self.assertRaises(ValueError):
            render_triangle(
                TriangleFigure(sides=[3.0, 4.0, 5.0], angle_labels=["∠A"])
            )

    def test_triangle_requires_figure(self) -> None:
        with self.assertRaises(ValueError):
            render_triangle("abc")  # type: ignore[arg-type]

    def test_demo_parseable(self) -> None:
        tags = _parse_html(render_demo())
        self.assertIn("html", tags)
        self.assertIn("svg", tags)

    def test_demo_contains_methods(self) -> None:
        text = render_demo()
        self.assertIn("AA 判定", text)
        self.assertIn("SAS 判定", text)
        self.assertIn("SSS 判定", text)

    def test_demo_contains_example(self) -> None:
        text = render_demo()
        self.assertIn("3 : 6 = 4 : b′", text)
        self.assertIn("b′ = 8", text)

    def test_demo_deterministic(self) -> None:
        self.assertEqual(render_demo(), render_demo())


class TestCLI(unittest.TestCase):
    def test_missing_command(self) -> None:
        code, out, err = _run_cli(["missing", "--a", "3", "--b", "4", "--a2", "6"])
        self.assertEqual(code, 0)
        self.assertIn("3 : 6 = 4 : 8，b2 = 8", out)
        self.assertEqual(err, "")

    def test_missing_decimal(self) -> None:
        code, out, _ = _run_cli(["missing", "--a", "3", "--b", "5", "--a2", "4"])
        self.assertEqual(code, 0)
        self.assertIn("b2 = 6.666667", out)

    def test_missing_zero_rejected(self) -> None:
        code, _, err = _run_cli(["missing", "--a", "0", "--b", "4", "--a2", "6"])
        self.assertEqual(code, 2)
        self.assertIn("错误：", err)

    def test_missing_nan_rejected(self) -> None:
        code, _, err = _run_cli(["missing", "--a", "nan", "--b", "4", "--a2", "6"])
        self.assertEqual(code, 2)
        self.assertIn("错误：", err)

    def test_scale_command(self) -> None:
        code, out, _ = _run_cli(["scale", "--a", "3", "--b", "4", "--c", "5", "--ratio", "2"])
        self.assertEqual(code, 0)
        self.assertIn("新三边：6、8、10", out)
        self.assertIn("周长比：2", out)
        self.assertIn("面积比：4", out)

    def test_scale_invalid_sides(self) -> None:
        code, _, err = _run_cli(["scale", "--a", "1", "--b", "2", "--c", "5", "--ratio", "2"])
        self.assertEqual(code, 2)
        self.assertIn("错误：", err)

    def test_scale_invalid_ratio(self) -> None:
        code, _, err = _run_cli(["scale", "--a", "3", "--b", "4", "--c", "5", "--ratio", "0"])
        self.assertEqual(code, 2)
        self.assertIn("错误：", err)

    def test_judge_sss_similar(self) -> None:
        code, out, _ = _run_cli(
            ["judge", "--sides", "3,4,5", "--sides2", "6,8,10", "--mode", "sss"]
        )
        self.assertEqual(code, 0)
        self.assertIn("判定方法：SSS", out)
        self.assertIn("结论：相似", out)

    def test_judge_sss_not_similar(self) -> None:
        code, out, _ = _run_cli(
            ["judge", "--sides", "3,4,5", "--sides2", "6,8,11", "--mode", "sss"]
        )
        self.assertEqual(code, 0)
        self.assertIn("结论：不相似", out)

    def test_judge_sss_missing_args(self) -> None:
        code, _, err = _run_cli(["judge", "--sides", "3,4,5", "--mode", "sss"])
        self.assertEqual(code, 2)
        self.assertIn("错误：", err)

    def test_judge_sss_wrong_count(self) -> None:
        code, _, err = _run_cli(
            ["judge", "--sides", "3,4,5,6", "--sides2", "6,8,10", "--mode", "sss"]
        )
        self.assertEqual(code, 2)
        self.assertIn("错误：", err)

    def test_judge_sss_non_numeric(self) -> None:
        code, _, err = _run_cli(
            ["judge", "--sides", "3,x,5", "--sides2", "6,8,10", "--mode", "sss"]
        )
        self.assertEqual(code, 2)
        self.assertIn("错误：", err)

    def test_judge_aa_similar(self) -> None:
        code, out, _ = _run_cli(
            ["judge", "--angles", "50,60", "--angles2", "50,60", "--mode", "aa"]
        )
        self.assertEqual(code, 0)
        self.assertIn("判定方法：AA", out)
        self.assertIn("第三角 70°", out)
        self.assertIn("结论：相似", out)

    def test_judge_aa_not_similar(self) -> None:
        code, out, _ = _run_cli(
            ["judge", "--angles", "50,60", "--angles2", "50,70", "--mode", "aa"]
        )
        self.assertEqual(code, 0)
        self.assertIn("结论：不相似", out)

    def test_judge_aa_bad_angles(self) -> None:
        code, _, err = _run_cli(
            ["judge", "--angles", "90,90", "--angles2", "50,60", "--mode", "aa"]
        )
        self.assertEqual(code, 2)
        self.assertIn("错误：", err)

    def test_judge_aa_missing_args(self) -> None:
        code, _, err = _run_cli(["judge", "--angles", "50,60", "--mode", "aa"])
        self.assertEqual(code, 2)
        self.assertIn("错误：", err)

    def test_judge_sas_similar(self) -> None:
        code, out, _ = _run_cli(
            [
                "judge",
                "--a", "3", "--b", "5", "--angle", "60",
                "--a2", "6", "--b2", "10", "--angle2", "60",
                "--mode", "sas",
            ]
        )
        self.assertEqual(code, 0)
        self.assertIn("判定方法：SAS", out)
        self.assertIn("结论：相似", out)

    def test_judge_sas_not_similar(self) -> None:
        code, out, _ = _run_cli(
            [
                "judge",
                "--a", "3", "--b", "5", "--angle", "60",
                "--a2", "6", "--b2", "10", "--angle2", "61",
                "--mode", "sas",
            ]
        )
        self.assertEqual(code, 0)
        self.assertIn("结论：不相似", out)

    def test_judge_sas_missing_args(self) -> None:
        code, _, err = _run_cli(
            ["judge", "--a", "3", "--b", "5", "--angle", "60", "--mode", "sas"]
        )
        self.assertEqual(code, 2)
        self.assertIn("错误：", err)

    def test_judge_sas_invalid_angle(self) -> None:
        code, _, err = _run_cli(
            [
                "judge",
                "--a", "3", "--b", "5", "--angle", "180",
                "--a2", "6", "--b2", "10", "--angle2", "60",
                "--mode", "sas",
            ]
        )
        self.assertEqual(code, 2)
        self.assertIn("错误：", err)

    def test_ratio_command(self) -> None:
        code, out, _ = _run_cli(["ratio", "--ratio", "2"])
        self.assertEqual(code, 0)
        self.assertIn("周长比：2", out)
        self.assertIn("面积比：4", out)
        self.assertIn("体积比：8", out)

    def test_ratio_zero_rejected(self) -> None:
        code, _, err = _run_cli(["ratio", "--ratio", "0"])
        self.assertEqual(code, 2)
        self.assertIn("错误：", err)

    def test_ratio_too_large_rejected(self) -> None:
        code, _, err = _run_cli(["ratio", "--ratio", "1001"])
        self.assertEqual(code, 2)
        self.assertIn("错误：", err)

    def test_sheet_command(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "sheet.html")
            code, out, _ = _run_cli(
                ["sheet", "--count", "8", "--seed", "1", "-o", path]
            )
            self.assertEqual(code, 0)
            self.assertIn("共 8 题", out)
            with open(path, "r", encoding="utf-8") as handle:
                text = handle.read()
            self.assertIn("相似三角形练习纸", text)
            self.assertIn("svg", text)

    def test_sheet_with_answers(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "sheet.html")
            code, _, _ = _run_cli(
                ["sheet", "--count", "4", "--seed", "2", "-o", path, "--answers"]
            )
            self.assertEqual(code, 0)
            with open(path, "r", encoding="utf-8") as handle:
                text = handle.read()
            self.assertIn("参考答案", text)

    def test_sheet_invalid_count(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "sheet.html")
            code, _, err = _run_cli(
                ["sheet", "--count", "0", "--seed", "1", "-o", path]
            )
            self.assertEqual(code, 2)
            self.assertIn("错误：", err)
            self.assertFalse(os.path.exists(path))

    def test_sheet_invalid_seed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "sheet.html")
            code, _, err = _run_cli(
                ["sheet", "--count", "8", "--seed", "-1", "-o", path]
            )
            self.assertEqual(code, 2)
            self.assertIn("错误：", err)

    def test_sheet_unwritable_path(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "missing_dir", "sheet.html")
            code, _, err = _run_cli(
                ["sheet", "--count", "4", "--seed", "1", "-o", path]
            )
            self.assertEqual(code, 2)
            self.assertIn("错误：", err)

    def test_demo_command(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "demo.html")
            code, out, _ = _run_cli(["demo", "-o", path])
            self.assertEqual(code, 0)
            self.assertIn("已生成判定示例", out)
            with open(path, "r", encoding="utf-8") as handle:
                text = handle.read()
            self.assertIn("例题", text)

    def test_demo_unwritable_path(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "missing_dir", "demo.html")
            code, _, err = _run_cli(["demo", "-o", path])
            self.assertEqual(code, 2)
            self.assertIn("错误：", err)

    def test_help_exits_zero(self) -> None:
        code, out, _ = _run_cli(["--help"])
        self.assertEqual(code, 0)
        self.assertIn("similarity", out)

    def test_no_command_exits_two(self) -> None:
        code, _, err = _run_cli([])
        self.assertEqual(code, 2)
        self.assertTrue(err)

    def test_unknown_command_exits_two(self) -> None:
        code, _, err = _run_cli(["unknown"])
        self.assertEqual(code, 2)
        self.assertTrue(err)

    def test_missing_required_argument(self) -> None:
        code, _, err = _run_cli(["missing", "--a", "3"])
        self.assertEqual(code, 2)
        self.assertTrue(err)

    def test_format_number(self) -> None:
        self.assertEqual(format_number(8.0), "8")
        self.assertEqual(format_number(6.666666666), "6.666667")
        self.assertEqual(format_number(0.5), "0.5")


if __name__ == "__main__":
    unittest.main()
