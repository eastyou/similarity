# similarity

[![CI](https://github.com/eastyou/similarity/actions/workflows/ci.yml/badge.svg)](https://github.com/eastyou/similarity/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.9%2B-brightgreen.svg)](pyproject.toml)

初中数学「相似三角形」的命令行工具：求对应边、按相似比缩放、用 AA / SAS / SSS 判定相似、计算周长比与面积比，并可生成 A4 练习纸与判定示例页。全部使用 Python 标准库，零第三方依赖。

## 特性

- 六个子命令：`missing`、`scale`、`judge`、`ratio`、`sheet`、`demo`，覆盖相似三角形的主要课堂计算。
- 输入校验完整：边长必须是正数、有限、不超过 1e6，并满足三角形不等式；角度必须在 0 到 180 度之间，AA 判定要求两角之和小于 180 度。
- 判定容差统一为 1e-6，SSS 比较前先对三边排序，避免顺序影响结论。
- `sheet` 生成 A4 打印样式练习纸，混合四类题型，可选附答案页；三角形用 SVG 绘制并标注边长与角。
- `demo` 生成 AA / SAS / SSS 判定卡片与一个含比例式和步骤的完整例题。
- 所有写入文件使用 UTF-8；SVG 与 HTML 中的文本统一经过 `html.escape` 转义。
- 代码兼容 Python 3.9，函数参数与返回值均有类型注解。

## 安装

要求 Python 3.9 或更高版本。

```bash
git clone https://github.com/eastyou/similarity.git
cd similarity
python3 -m pip install -e .
```

也可以在仓库根目录直接运行，无需安装：

```bash
python3 -m similarity --help
```

## 使用

```text
$ similarity missing --a 3 --b 4 --a2 6
3 : 6 = 4 : 8，b2 = 8
```

```text
$ similarity scale --a 3 --b 4 --c 5 --ratio 2
新三边：6、8、10
周长比：2
面积比：4
```

```text
$ similarity judge --sides 3,4,5 --sides2 6,8,10 --mode sss
判定方法：SSS
第一组三边（升序）：3、4、5
第二组三边（升序）：6、8、10
结论：相似
```

```text
$ similarity judge --angles 50,60 --angles2 50,60 --mode aa
判定方法：AA
第一组两角：50°，60°，第三角 70°
第二组两角：50°，60°，第三角 70°
结论：相似
```

```text
$ similarity judge --a 3 --b 5 --angle 60 --a2 6 --b2 10 --angle2 60 --mode sas
判定方法：SAS
第一组：a = 3，b = 5，夹角 = 60°
第二组：a2 = 6，b2 = 10，夹角 = 60°
结论：相似
```

```text
$ similarity ratio --ratio 2
相似比：2
周长比：2
面积比：4
体积比：8
```

```text
$ similarity sheet --count 8 --seed 1 -o sheet.html --answers
已生成练习纸：sheet.html（共 8 题）
```

生成的 `sheet.html` 中，第 1 题类似：

```text
已知 △ABC ∽ △A′B′C′，a = 6，b = 8，a′ = 12，求 b′。
```

答案页对应内容为：

```text
b′ = 16
相似三角形对应边成比例：a : a′ = b : b′；6 : 12 = 8 : b′；b′ = 8 × 12 ÷ 6 = 16
```

```text
$ similarity demo -o demo.html
已生成判定示例：demo.html
```

### 参数

| 子命令 | 参数 | 说明 | 必填 |
| --- | --- | --- | --- |
| `missing` | `--a` | 第一组的第一条边 a，正数且不超过 1e6 | 是 |
| `missing` | `--b` | 第一组的第二条边 b，正数且不超过 1e6 | 是 |
| `missing` | `--a2` | 第二组中与 a 对应的边 a2 | 是 |
| `scale` | `--a` `--b` `--c` | 原三角形三边，需满足三角形不等式 | 是 |
| `scale` | `--ratio` | 相似比 k，满足 0 < k ≤ 1000 | 是 |
| `judge` | `--mode` | 判定方法，取 `sss`、`aa`、`sas` | 是 |
| `judge` | `--sides` `--sides2` | SSS 用的两组三边，逗号分隔，各 3 个数 | SSS 时必填 |
| `judge` | `--angles` `--angles2` | AA 用的两组角，逗号分隔，各 2 个数 | AA 时必填 |
| `judge` | `--a` `--b` `--angle` | SAS 第一组的两边与夹角 | SAS 时必填 |
| `judge` | `--a2` `--b2` `--angle2` | SAS 第二组的两边与夹角 | SAS 时必填 |
| `ratio` | `--ratio` | 相似比 k，满足 0 < k ≤ 1000 | 是 |
| `sheet` | `--count` | 题目数量，1 到 50，默认 8 | 否 |
| `sheet` | `--seed` | 随机种子，0 到 2**31-1，默认 1 | 否 |
| `sheet` | `-o` / `--output` | 输出 HTML 路径 | 是 |
| `sheet` | `--answers` | 附带参考答案页 | 否 |
| `demo` | `-o` / `--output` | 输出 HTML 路径 | 是 |

### 退出码

| 退出码 | 含义 |
| --- | --- |
| 0 | 命令执行成功（包括查询结果为空） |
| 2 | 参数缺失、取值非法、三角形不成立、随机种子或题目数量越界、写入文件失败 |

## 作为库使用

```python
from similarity import (
    area_ratio,
    make_questions,
    missing_side,
    render_sheet,
    sss_similar,
    validate_sides,
)

print(validate_sides([3, 4, 5]))             # [3.0, 4.0, 5.0]
print(missing_side(3, 4, 6))                 # 8.0
print(sss_similar([3, 4, 5], [6, 8, 10]))    # True
print(area_ratio(2))                         # 4.0

questions = make_questions(8, 1)
html_text = render_sheet(questions, answers=True)
```

主要 API 还包括 `scale_sides`、`aa_similar`、`sas_similar`、`perimeter_ratio`、`volume_ratio`、`render_demo` 与 `render_triangle`。

## 开发与测试

运行全部单元测试：

```bash
python3 -m unittest discover -s tests -v
```

本仓库共有 152 个单元测试方法，覆盖几何计算、边界校验、题目生成的可复现性、HTML / SVG 解析与转义、以及全部子命令的正常与错误路径。测试产物一律写入临时目录，不留在仓库内。

## License

[MIT](LICENSE) © 2026 eastyou
