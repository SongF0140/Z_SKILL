import importlib.util
import io
import sys
import tempfile
import types
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "deliverables/lab-report-docx/scripts"
TEMPLATE = Path(__file__).resolve().parents[1] / "deliverables/lab-report-docx/assets/template-A4-cover.docx"


def load_script(name: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


audit_report = load_script("audit_report")
check_report = load_script("check_report")
HAS_DOCX = importlib.util.find_spec("docx") is not None
if HAS_DOCX:
    from docx import Document
    from docx.oxml.ns import qn

    build_report = load_script("build_report")

VALID_SOURCE = """<!--COVER
《示例课程》实验报告（一）
《示例实验》
姓名：张三
日期：2026年12月27日
COVER-->

# 实验一 示例实验

## 一、实验目的
验证 "直引号" 与代码 `x = "a"` 的区别。

## 二、实验准备
已完成准备。

## 三、实验器材
开发板。

## 四、实验内容
执行基础测试。

## 五、软件流程与代码分析
```c
printf("ok\\n");
```

## 六、实验步骤与结果
记录输出。

## 七、实验总结
完成全部要求。
"""


class AuditAndCheckTest(unittest.TestCase):
    def write_src(self, content: str) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        src = Path(tmp.name) / "report.md"
        src.write_text(content, encoding="utf-8")
        return src

    def test_default_seven_chapters_and_defects(self):
        with redirect_stdout(io.StringIO()):
            errors, warns, _ = audit_report.audit(self.write_src(VALID_SOURCE))
        self.assertEqual(errors, [])
        self.assertEqual(warns, [])

        bad = VALID_SOURCE.replace("## 七、实验总结\n完成全部要求。", "我觉得很好。")
        bad += "\n```c\n" + ("x" * 80) + "\n```\n"
        bad += "\n![img](missing.png)\n**图 R1-01　说明**\n**图 R1-01　重复**\n"
        with redirect_stdout(io.StringIO()):
            errors, warns, _ = audit_report.audit(self.write_src(bad))
        self.assertTrue(any("缺章节：七、实验总结" in e for e in errors), errors)
        self.assertTrue(any("禁用词「我觉得」" in e for e in errors), errors)
        self.assertTrue(any("文件不存在" in e for e in errors), errors)
        self.assertTrue(any("重复：R1-01" in e for e in errors), errors)
        self.assertTrue(any("行宽 80 列 > 78" in w for w in warns), warns)

    def test_custom_chapters_cli_and_over_ten(self):
        src = self.write_src(
            "# 实验一 自定义\n\n## 一、目标\nok\n\n## 二、结论\nok\n"
        )
        with (
            redirect_stdout(io.StringIO()),
            patch.object(sys, "argv", ["audit_report.py", str(src), "--chapters", "目标，结论"]),
        ):
            self.assertEqual(audit_report.main(), 0)
        eleven = [f"章{i}" for i in range(1, 12)]
        body = "# 实验一 十一章\n\n" + "\n\n".join(
            f"## {label}、{name}\nok"
            for label, name in zip((*audit_report.CN_NUM, "11"), eleven)
        )
        with redirect_stdout(io.StringIO()):
            errors, _, _ = audit_report.audit(self.write_src(body), chapters=eleven)
        self.assertEqual(errors, [])

    def test_parse_pages_and_keep_pdf_flag(self):
        self.assertEqual(check_report.parse_pages("0,1,-1", 5), [0, 1, 4])
        self.assertEqual(check_report.parse_pages("all", 3), [0, 1, 2])

        for keep in (False, True):
            with tempfile.TemporaryDirectory() as tmp:
                docx = Path(tmp) / "demo.docx"
                out = Path(tmp) / "out"
                docx.write_bytes(b"fake")
                pdf = out / "demo.pdf"

                def fake_export(_docx, pdf_path, _pdf=pdf):
                    Path(pdf_path).parent.mkdir(parents=True, exist_ok=True)
                    Path(pdf_path).write_bytes(b"%PDF")
                    return 1, 10

                fake_pymupdf = types.SimpleNamespace(
                    open=lambda _p: types.SimpleNamespace(
                        page_count=0,
                        close=lambda: None,
                    )
                )
                argv = ["check_report.py", str(docx), "--out", str(out)]
                if keep:
                    argv.append("--keep-pdf")
                with (
                    patch.object(check_report, "word_to_pdf", side_effect=fake_export),
                    patch.dict(sys.modules, {"pymupdf": fake_pymupdf}),
                    patch.object(sys, "argv", argv),
                    redirect_stdout(io.StringIO()),
                ):
                    self.assertEqual(check_report.main(), 0)
                self.assertEqual(pdf.exists(), keep)


@unittest.skipUnless(HAS_DOCX, "python-docx not installed")
class BuildReportTest(unittest.TestCase):
    def test_quotes_and_sectpr_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "src.md"
            out = Path(tmp) / "out.docx"
            src.write_text(VALID_SOURCE, encoding="utf-8")
            with redirect_stdout(io.StringIO()):
                build_report.build(str(src), str(out), template=str(TEMPLATE))
            doc = Document(str(out))
            self.assertIsNotNone(doc.element.body.find(qn("w:sectPr")))
            texts = [p.text for p in doc.paragraphs]
            self.assertTrue(any("\u201c直引号\u201d" in t and 'x = "a"' in t for t in texts), texts)
            self.assertIn('printf("ok\\n");', texts)
            self.assertTrue(any("2026 年 12 月 27 日" in t for t in texts), texts)
            self.assertFalse(any("写实验名称" in t for t in texts), texts)


if __name__ == "__main__":
    unittest.main()
