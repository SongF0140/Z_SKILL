import importlib.util
import io
import json
import os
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
init_report = load_script("init_report")
HAS_DOCX = importlib.util.find_spec("docx") is not None
if HAS_DOCX:
    from docx import Document
    from docx.oxml.ns import qn

    build_report = load_script("build_report")
    patch_para = load_script("patch_para")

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

    def test_comments_code_inline_tabs_and_per_report_gaps(self):
        src = VALID_SOURCE.replace(
            "日期：2026年12月27日",
            "日期：2026年12月27日\n备注：我们这里忽略检查",
        )
        src += (
            "\n<!--\n我们是多行注释里的禁用词\n-->\n"
            "\n行内代码 `我觉得` 和 `x = \"ab\"` 不该报警。\n"
            "\n```markdown\n![fake](nope.png)\n```\n"
            "\n```css\n" + ("a" * 90) + "\n```\n"
            "\n```C\n" + ("\t" * 20) + "x;\n```\n"
            "\n**图 R1-01　a**\n**图 R1-03　b**\n**图 R2-02　c**\n"
        )
        with redirect_stdout(io.StringIO()):
            errors, warns, notes = audit_report.audit(self.write_src(src))
        self.assertEqual(errors, [], errors)
        self.assertTrue(any("代码[" in w and "行宽 82 列" in w for w in warns), warns)
        self.assertFalse(any("行宽 90 列" in w for w in warns), warns)
        self.assertTrue(any("图号跳号（R1）：缺 [2]" in w for w in warns), warns)
        self.assertTrue(any("图号跳号（R2）：缺 [1]" in w for w in warns), warns)
        self.assertEqual([n for n in notes if '"ab"' in n], [])

    def test_bare_experiment_h1_does_not_crash(self):
        src = VALID_SOURCE.replace("# 实验一 示例实验", "# 实验\n# 实验二 名称")
        with redirect_stdout(io.StringIO()):
            errors, _, _ = audit_report.audit(self.write_src(src))
        self.assertTrue(any("一级标题格式无效" in e for e in errors), errors)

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
        self.assertEqual(check_report.parse_pages("0,1,-1,0", 5), [0, 1, 4])
        self.assertEqual(check_report.parse_pages("all", 3), [0, 1, 2])
        with self.assertRaises(SystemExit):
            check_report.parse_pages("bad", 3)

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

    def test_stale_pdf_and_missing_pymupdf_cleanup(self):
        with tempfile.TemporaryDirectory() as tmp:
            docx = Path(tmp) / "demo.docx"
            out = Path(tmp) / "out"
            out.mkdir()
            docx.write_bytes(b"fake")
            stale_pdf = out / "demo.pdf"
            stale_pdf.write_bytes(b"%OLD")
            with (
                patch.object(check_report, "word_to_pdf", return_value=None),
                patch.object(sys, "argv", ["check_report.py", str(docx), "--out", str(out)]),
                redirect_stdout(io.StringIO()),
            ):
                self.assertEqual(check_report.main(), 2)
            self.assertFalse(stale_pdf.exists())

            def fake_export(_docx, pdf_path):
                Path(pdf_path).write_bytes(b"%NEW")
                return 1, 10

            with (
                patch.object(check_report, "word_to_pdf", side_effect=fake_export),
                patch.dict(sys.modules, {"pymupdf": None, "fitz": None}),
                patch.object(sys, "argv", ["check_report.py", str(docx), "--out", str(out)]),
                redirect_stdout(io.StringIO()),
                self.assertRaises(ImportError),
            ):
                check_report.main()
            self.assertFalse(stale_pdf.exists())

    def test_init_report_validation_and_non_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            with (
                patch.object(sys, "argv", ["init_report.py", "报告一-测试.md", "--dir", tmp]),
                redirect_stdout(io.StringIO()),
            ):
                self.assertEqual(init_report.main(), 0)
            src = Path(tmp) / "源稿" / "报告一-测试.md"
            self.assertTrue(src.is_file())
            self.assertTrue((Path(tmp) / "截图" / "报告一").is_dir())
            src.write_text("KEEP", encoding="utf-8")
            with (
                patch.object(sys, "argv", ["init_report.py", "报告一-测试", "--dir", tmp]),
                redirect_stdout(io.StringIO()),
            ):
                self.assertEqual(init_report.main(), 0)
            self.assertEqual(src.read_text(encoding="utf-8"), "KEEP")

            for bad_name in ("../escape", "a/b", ""):
                with self.assertRaises(SystemExit):
                    init_report._normalize_name(bad_name)
            self.assertEqual(init_report._normalize_name("-solo"), ("-solo", "-solo"))


@unittest.skipUnless(HAS_DOCX, "python-docx not installed")
class BuildReportTest(unittest.TestCase):
    def test_quotes_and_sectpr_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "src.md"
            out = Path(tmp) / "nested" / "out.docx"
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

    def test_parse_cover_inline_captions_and_table_order(self):
        exp_name, num, course, info = build_report.parse_cover(
            "<!--COVER\n《微机原理》实验报告（1）\n《定时器：看门狗实验》\n"
            "姓名：李四    日期：2026年 11月 11日\nCOVER-->"
        )
        self.assertEqual((exp_name, num, course), ("定时器：看门狗实验", "1", "微机原理"))
        self.assertNotIn("定时器", info)
        self.assertEqual(info["日期"], "2026年 11月 11日")

        self.assertEqual(build_report.pic_size_cm("nonexistent.png", max_w=3.0), 3.0)

        doc = Document()
        p = doc.add_paragraph()
        build_report.add_inline(p, '见 `图 R1-01` 与 "这是**重点**" 和 **`x="a"`**', fig_map={"R1-01": 1})
        self.assertEqual(p.text, '见 图 R1-01 与 \u201c这是重点\u201d 和 x="a"')

        code_p = doc.add_paragraph()
        code_p.paragraph_format.line_spacing = 1.0
        build_report.shade(code_p)
        ind = build_report.OxmlElement("w:ind")
        ind.set(qn("w:left"), "240")
        build_report._insert_ordered(code_p._p.get_or_add_pPr(), ind, build_report._PPR_ORDER)
        ppr_tags = [el.tag.rsplit("}", 1)[-1] for el in code_p._p.pPr]
        self.assertEqual(ppr_tags, ["shd", "spacing", "ind"])

        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "figs.md"
            out = Path(tmp) / "figs.docx"
            pics = "\n".join(f"![p{i}](missing{i}.png)" for i in range(4))
            src.write_text(
                VALID_SOURCE + f"\n{pics}\n图 R1-01　无加粗图注\n",
                encoding="utf-8",
            )
            with redirect_stdout(io.StringIO()):
                build_report.build(str(src), str(out), template=str(TEMPLATE))
            built = Document(str(out))
            self.assertEqual(len(built.tables), 1)
            tbl_tags = [el.tag.rsplit("}", 1)[-1] for el in built.tables[0]._tbl.tblPr]
            self.assertEqual(tbl_tags, sorted(tbl_tags, key=build_report._TBLPR_ORDER.index))
            cap_p = next(par for par in built.paragraphs if "图一" in par.text)
            self.assertTrue(cap_p.paragraph_format.keep_together)

    def test_patch_para_guards_and_dry_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            docx_path = Path(tmp) / "doc.docx"
            patches_path = Path(tmp) / "patches.json"
            doc = Document()
            doc.add_paragraph("第一段原文")
            p_break = doc.add_paragraph("含分页")
            p_break.add_run().add_break(build_report.WD_BREAK.PAGE)
            doc.save(str(docx_path))

            patches_path.write_text(json.dumps({"-1": "BAD"}), encoding="utf-8")
            with (
                patch.object(sys, "argv", ["patch_para.py", str(docx_path), str(patches_path)]),
                self.assertRaises(SystemExit),
            ):
                patch_para.main()

            patches_path.write_text(json.dumps({"1": "BAD"}), encoding="utf-8")
            with (
                patch.object(sys, "argv", ["patch_para.py", str(docx_path), str(patches_path)]),
                self.assertRaises(SystemExit),
            ):
                patch_para.main()

            patches_path.write_text(json.dumps({"0": "改写后的 `x=1` 文本"}), encoding="utf-8")
            with (
                patch.object(sys, "argv", ["patch_para.py", str(docx_path), str(patches_path), "--dry-run"]),
                redirect_stdout(io.StringIO()),
            ):
                self.assertEqual(patch_para.main(), 0)
            self.assertEqual(Document(str(docx_path)).paragraphs[0].text, "第一段原文")

            with (
                patch.object(sys, "argv", ["patch_para.py", str(docx_path), str(patches_path)]),
                redirect_stdout(io.StringIO()),
            ):
                self.assertEqual(patch_para.main(), 0)
            self.assertEqual(Document(str(docx_path)).paragraphs[0].text, "改写后的 x=1 文本")
            self.assertEqual(os.listdir(tmp).count("doc.docx"), 1)


if __name__ == "__main__":
    unittest.main()
