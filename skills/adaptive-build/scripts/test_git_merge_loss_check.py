#!/usr/bin/env python3
"""Exercise the public command against isolated, deliberately mismerged Git trees."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CHECK = Path(__file__).resolve().with_name("git_merge_loss_check.py")


def block(name, n=10):
    return "".join(f"{name}_{i} = 'value {i}'\n" for i in range(n))


OLD, NEW, LOCAL = map(block, ("original", "incoming", "local"))


class MergeChecks(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(GIT_CEILING_DIRECTORIES=str(self.root.parent),
                        GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
                        GIT_AUTHOR_NAME="Fixture", GIT_COMMITTER_NAME="Fixture",
                        GIT_AUTHOR_EMAIL="test@example.invalid", GIT_COMMITTER_EMAIL="test@example.invalid")
        self.git("init", "-q")
        self.git("symbolic-ref", "HEAD", "refs/heads/topic")

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.repo, env=self.env, text=True).strip()

    def commit(self, files, *parents):
        # Each fixture supplies a full snapshot so the resolution is deterministic.
        self.git("read-tree", "--empty")
        for path, content in files.items():
            if content is None:
                continue
            dest = self.repo / path
            dest.parent.mkdir(exist_ok=True, parents=True)
            dest.write_bytes(content.encode())
            self.git("add", "-f", "--", path)
        args = [arg for parent in parents for arg in ("-p", parent)]
        return self.git("commit-tree", self.git("write-tree"), *args, "-m", "fixture")

    def history(self, original, left, right, merged):
        base = self.commit(original)
        ours = self.commit(dict(left, **{"topic.txt": "separate work"}), base)
        self.target = self.commit(right, base)
        self.git("update-ref", "refs/heads/main", self.target)
        self.merge = self.commit(merged, ours, self.target)
        self.git("update-ref", "HEAD", self.merge)

    def repair(self, files):
        self.git("update-ref", "HEAD", self.commit(files, "HEAD"))

    def check(self, status=0, *args):
        run = subprocess.run([sys.executable, str(CHECK), *args], cwd=self.repo, env=self.env,
                             text=True, capture_output=True)
        self.assertEqual(status, run.returncode, run.stdout + run.stderr)
        self.assertNotIn("Traceback", run.stderr)
        if "--json" in args:
            result = json.loads(run.stdout)
            self.assertEqual(result["ok"], status == 0)
            return result
        if status == 0:
            self.assertIn("OK [LOSS CHECK]", run.stdout)
        elif status == 1:
            self.assertIn("REFUSED [", run.stdout)
        return run.stdout

    def chain(self, path, original, left, right, merged, partial, restored):
        self.history(*({path: content} for content in (original, left, right, merged)))
        self.assertIn("REFUSED [MERGE LOSS]", self.check(1))
        self.repair({path: partial})
        self.assertIn("STOP", self.check(1))
        self.repair({path: restored})
        self.assertIn("RESOLVED", self.check())
        self.check(1, "--head", self.merge)

    def test_added(self):
        self.chain("lib/price.py", None, None, NEW, None, block("incoming", 2), NEW)

    def test_deleted(self):
        self.chain("src/index.ts", OLD, OLD, None, OLD, OLD, None)

    def test_reverted(self):
        self.chain("app.go", OLD, NEW, OLD, OLD, block("incoming", 4), NEW)

    def test_one_sided_block(self):
        self.chain("a b.ts", OLD, OLD, OLD+NEW, OLD, OLD+block("incoming", 4), OLD+NEW)

    def test_disjoint(self):
        self.chain("main.py", OLD, LOCAL+OLD, OLD+NEW, LOCAL+OLD,
                   LOCAL+OLD+block("incoming", 4), LOCAL+OLD+NEW)

    def test_disjoint_reverted_deletion(self):
        self.chain("src/a.go", OLD+NEW, LOCAL+OLD+NEW, OLD, LOCAL+OLD+NEW,
                   LOCAL+OLD+block("incoming", 1), LOCAL+OLD)

    def test_disjoint_function_extracted_to_helper(self):
        function = ("def calculate_total(items):\n"
                    "    subtotal = sum(items)\n"
                    "    discount = subtotal // 10\n"
                    "    return subtotal - discount\n")
        middle = block("middle")
        base = {"app.py": OLD+middle, "existing.py": function}
        feature = {**base, "app.py": function+OLD+middle+LOCAL}
        target = {**base, "app.py": OLD+NEW+middle, "template.py": function}
        merged = {**target, "app.py": OLD+NEW+middle+LOCAL}
        self.history(base, feature, target, merged)
        self.assertIn("STOP", self.check(1))
        self.repair({**merged, "existing.py": function+NEW})
        self.assertIn("STOP", self.check(1))
        for n in (1, 2):
            with self.subTest(stub_lines=n):
                self.repair({**merged, "helper.py": "".join(function.splitlines(True)[:n])})
                self.assertIn("STOP", self.check(1))
        self.repair({**merged, "helper.py": function})
        self.check()

    def test_dual_add(self):
        self.chain("theme.scss", None, LOCAL, NEW, None, LOCAL, LOCAL+NEW)

    def test_second_merge_after_fix(self):
        self.history({}, {}, {"a.py": NEW}, {})
        self.check(1)
        self.repair({"a.py": NEW})
        other = self.commit({"a.py": NEW, "b.go": LOCAL}, self.target)
        self.git("update-ref", "refs/heads/main", other)
        self.git("update-ref", "HEAD", self.commit({"a.py": NEW, "b.go": LOCAL}, "HEAD", other))
        self.assertEqual(self.check(0, "--json")["merges"], 2)

    def test_stale_base_excludes_upstream_merges(self):
        base = self.commit({})
        previous = self.commit({"main.py": OLD}, base)
        incoming = self.commit({"lost.py": block("lost")}, base)
        broken = self.commit({"main.py": OLD}, previous, incoming)
        upstream = self.commit({"main.py": OLD+NEW}, broken)
        self.assertIn("STOP", self.check(1, "--base", base, "--head", upstream))
        feature = self.commit({"feature.py": LOCAL}, base)
        merge = self.commit({"feature.py": LOCAL, "main.py": OLD+NEW}, feature, upstream)
        self.git("update-ref", "HEAD", merge)
        result = self.check(0, "--base", base, "--json")
        self.assertEqual(result["merges"], 1)
        self.assertTrue(result["ok"])
        self.assertEqual(result["findings"], [dict(level="READ", merge=broken, path="",
            reason="non-first-parent merge in range skipped; inspect directly or narrow --base")])

    def test_relocation_and_stub(self):
        self.history({}, {}, {"old.py": NEW}, {})
        self.check(1)
        for n, status in ((7, 0), (2, 1), (6, 0), (5, 1)):
            self.repair({"new.py": block("incoming", n)})
            self.check(status)

    def test_changed_file_relocation(self):
        self.history({"old.go": OLD}, {"old.go": OLD}, {"old.go": OLD+NEW}, {})
        self.check(1)
        for n, status in ((7, 1), (8, 0)):
            self.repair({"new.go": block("incoming", n)})
            self.check(status)

    def test_existing_target_copy_is_not_a_move(self):
        duplicate = {"unrelated.py": NEW}
        self.history({}, {}, dict(duplicate, **{"lost.py": NEW}), duplicate)
        self.check(1)

    def test_existing_lines_are_not_new(self):
        other = {"new.ts": block("incoming", 8)}
        self.history(other, other, dict(other, **{"old.ts": NEW}), other)
        self.repair({"new.ts": NEW + LOCAL})
        self.check(1)

    def test_style_selectors(self):
        body = "".join(f"  padding-left: {i}px;\n" for i in range(10)) + "}\n"
        for ext in ("css", "scss", "less"):
            with self.subTest(ext=ext):
                self.history({}, {}, {"old."+ext: ".box {\n"+body}, {})
                self.repair({"new."+ext: ".card {\n"+body})
                self.check(1)
                self.repair({"new."+ext: ".box {\n"+body+"/* moved */\n"})
                self.check()

    def test_merge_of_identical_additions(self):
        self.chain("same.rs", None, NEW, NEW, None, LOCAL, NEW)

    def test_tiny_relocation_requires_exact_match(self):
        one = block("single", 1)
        self.history({}, {}, {"small.py": one}, {})
        self.repair({"other.py": one+LOCAL})
        self.check(1)
        self.repair({"other.py": one})
        self.check()

    def test_move_after_revert(self):
        self.history({"a.py": OLD}, {"a.py": OLD}, {"a.py": NEW}, {"a.py": OLD})
        self.check(1)
        self.repair({"b.py": NEW})
        self.check()

    def test_overlap(self):
        self.history({"x.py": OLD}, {"x.py": LOCAL}, {"x.py": NEW}, {"x.py": LOCAL})
        self.assertIn("READ [MERGE CHECK]", self.check())
        self.assertEqual([f["level"] for f in self.check(0, "--json")["findings"]], ["READ"])

    def test_rewritten_merge(self):
        self.history({"x.py": OLD}, {"x.py": LOCAL+OLD}, {"x.py": OLD+NEW},
                     {"x.py": LOCAL+OLD+block("alternative")})
        self.assertIn("READ [MERGE CHECK]", self.check())

    def test_headers_and_prefix(self):
        headers = ("@generated", "Code generated by compiler", "DO NOT EDIT", "auto-generated")
        def files(body):
            return {f"code/{i}.go": "// "+title+"\n"+body for i, title in enumerate(headers)}
        self.history(files(OLD), files(LOCAL+OLD), files(OLD+NEW), files(LOCAL+OLD))
        self.check()
        def plain(body):
            return {"out/gen.go": body}
        self.history(plain(OLD), plain(LOCAL+OLD), plain(OLD+NEW), plain(LOCAL+OLD))
        self.check(1)
        self.check(0, "--ignore-generated", "out/")

    def test_directory_prefix_and_header_boundary(self):
        def files(body):
            return {"outlier/app.ts": "//" + "x"*1200 + "@generated\n" + body}
        self.history(files(OLD), files(LOCAL+OLD), files(OLD+NEW), files(LOCAL+OLD))
        self.check(1, "--ignore-generated", "out/")
        self.check(0, "--ignore-generated", "outlier/")

    def test_new_tests_and_forbidden_globs(self):
        self.history({}, {}, {}, {})
        self.repair({"tests/test_foo.py": NEW, "src/foo.test.ts": LOCAL, "scratch/temp.txt": OLD})
        self.check()
        self.assertIn("REFUSED [FORBIDDEN PATHS]", self.check(1, "--forbid-path-glob", "scratch/*"))
        result = self.check(1, "--forbid-path-glob", "*.test.ts", "tests/*", "--json")
        self.assertEqual(result["forbidden"], ["src/foo.test.ts", "tests/test_foo.py"])

    def test_acknowledge_only_merge(self):
        self.history({}, {}, {"removed.ts": NEW}, {})
        self.check(1)
        result = self.check(0, "--allow-merge", self.merge[:9], "--json")
        self.assertEqual(result["findings"][0]["level"], "ALLOWED")
        self.repair({"scratch.py": NEW})
        self.check(1, "--allow-merge", self.merge, "--forbid-path-glob", "*.py")
        self.check(2, "--allow-merge", "invalid")

    def test_json_clean_and_base_selection(self):
        base = self.commit({})
        self.git("update-ref", "refs/heads/main", base)
        self.git("update-ref", "HEAD", self.commit({"x.py": NEW}, base))
        self.assertEqual(self.check(0, "--json"), dict(ok=True, base=base, head=self.git("rev-parse", "HEAD"),
                                                      merges=0, findings=[], forbidden=[]))
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        self.assertEqual(self.check(0, "--json")["base"], self.git("rev-parse", "HEAD"))

    def test_invalid_input(self):
        self.assertIn("error", self.check(2, "--repo", str(self.root), "--json"))
        self.check(2, "--base", "missing")
        self.check(2, "--paths", "../outside")

    def test_scope_binary_and_noise(self):
        self.history({}, {}, {"src/a.py": NEW, "src2/b.go": LOCAL, "lib/binary.ts": "a\0b",
                              "lib/vendor/a.py": OLD, "dist/x.py": OLD, "lib/ignored.txt": NEW}, {})
        self.check(0, "--paths", "lib", "dist")
        result = self.check(1, "--paths", "./src/", "--json")
        self.assertEqual(result["findings"], [dict(level="STOP", path="src/a.py", merge=self.merge,
                                                   reason="added file missing or incomplete")])

    def test_import_and_comment_changes_are_advisory(self):
        change = "from example import helper\n# long comment here\nuse core::example;\n"
        self.history({"x.py": OLD}, {"x.py": OLD}, {"x.py": OLD+change}, {"x.py": OLD})
        self.assertIn("READ [MERGE CHECK]", self.check())

    def test_forbidden_inside_skipped_directories(self):
        self.history({}, {}, {}, {})
        files = {"dist/b.txt": NEW, "build/c.js": NEW, "scratch/vendor/a.py": NEW}
        self.repair(files)
        flags = ("--forbid-path-glob", "dist/*", "build/*", "scratch/vendor/*", "--json")
        self.assertEqual(self.check(1, *flags)["forbidden"], sorted(files))
        self.assertEqual(self.check(1, "--paths", "dist", *flags)["forbidden"], ["dist/b.txt"])

    def test_unrelated_conflict_resolution_does_not_hide_loss(self):
        middle = block("middle")
        for start, end in (("", NEW), (NEW, "")):
            with self.subTest(deletion=bool(start)):
                self.history(*({"a.py": body} for body in (
                    OLD+middle+start, LOCAL+middle+start, block("right")+middle+end,
                    block("combined")+middle+start)))
                self.assertIn("STOP", self.check(1))

    def test_conflict_does_not_hide_single_independent_line(self):
        middle = block("middle")
        single = block("independent", 1)
        self.history(*({"a.py": body} for body in (
            OLD+middle, LOCAL+middle, NEW+middle+single, block("combined")+middle)))
        self.assertIn("STOP", self.check(1))

    def test_one_sided_rewrite_only_excuses_overlapping_patch(self):
        for start, end in (("", NEW), (NEW, "")):
            with self.subTest(deletion=bool(start)):
                base = {"a.py": OLD+start}
                self.history(base, base, {"a.py": OLD+end}, {"a.py": LOCAL+OLD+start})
                self.assertIn("STOP", self.check(1))
        self.history({"a.py": OLD}, {"a.py": OLD}, {"a.py": OLD+NEW}, {"a.py": OLD+LOCAL})
        self.assertIn("READ", self.check())

    def test_skipped_merge_list_is_bounded(self):
        root = self.commit({})
        tip = root
        skipped = []
        for i in range(7):
            other = self.commit({str(i): "a"}, root)
            tip = self.commit({}, tip, other)
            skipped.append(tip)
        merge = self.commit({}, self.commit({"topic": "b"}, root), tip)
        result = self.check(0, "--base", root, "--head", merge, "--json")
        rows = result["findings"]
        self.assertEqual(len(rows), 5)
        self.assertTrue(all(f["level"] == "READ" and f["merge"] in skipped for f in rows))
        self.assertIn("7 total", rows[0]["reason"])

    def test_git_rename_with_peer_line_deletions(self):
        self.git("update-ref", "HEAD", self.commit({"old.py": OLD+NEW}))
        self.git("checkout", "-q", "-b", "main")
        (self.repo / "old.py").write_text(OLD+block("incoming", 5))
        self.git("commit", "-qam", "remove five lines")
        self.git("checkout", "-q", "topic")
        self.git("mv", "old.py", "new.py")
        self.git("commit", "-qm", "rename")
        self.git("merge", "--no-edit", "main")
        self.assertEqual((self.repo / "new.py").read_text(), OLD+block("incoming", 5))
        self.assertIn("renamed file merged with other-side edits", self.check())

    def test_unrelated_deleted_path_does_not_excuse_loss(self):
        self.history({"old.py": OLD}, {"new.py": NEW}, {"old.py": LOCAL},
                     {"new.py": block("incoming", 3)})
        self.assertIn("STOP", self.check(1))

    def test_short_modified_file_deleted_or_moved(self):
        self.history({"a.py": "a=1\n"}, {"a.py": "a=2\n"}, {"a.py": "a=3\n"}, {})
        self.assertIn("two-sided modified file deleted in merge", self.check(1))
        self.history({"a.py": OLD}, {"a.py": LOCAL+OLD}, {"a.py": OLD+NEW}, {"b.py": LOCAL+OLD+NEW})
        self.assertIn("relocated", self.check())

    def test_short_change_missing_after_partial_repair(self):
        self.history({"a.py": "a=1\n"}, {"a.py": "a=2\n"}, {"a.py": "a=3\n"}, {})
        self.repair({"a.py": "a=2\n"})
        self.assertIn("READ", self.check())

    def test_half_restored_added_file(self):
        self.history({}, {}, {"a.py": NEW}, {})
        for n in (5, 9):
            self.repair({"a.py": block("incoming", n)})
            self.check(1)
        self.repair({"a.py": NEW+LOCAL})
        self.assertIn("RESOLVED", self.check())

    def test_single_line_and_short_restorations(self):
        for body in (block("one", 1), "a=1\na=1\n"):
            with self.subTest(body=body):
                self.history({}, {}, {"a.py": body}, {})
                self.repair({"a.py": "a=1\n"})
                self.check(1)
                self.repair({"a.py": body+LOCAL})
                self.assertIn("RESOLVED", self.check())

    def test_restored_file_must_keep_deletions(self):
        for extra in ("", NEW):
            with self.subTest(pure_deletion=not extra):
                base = {"a.py": OLD+LOCAL}
                self.history(base, base, {"a.py": OLD+extra}, {})
                self.repair({"a.py": OLD+extra+LOCAL})
                self.check(1)
                self.repair({"a.py": OLD+extra+block("later")})
                self.assertIn("RESOLVED", self.check())

    def test_edited_target_copy_is_not_a_move(self):
        for copy, edited in ((NEW, NEW+LOCAL), (NEW+"# target copy\n", NEW)):
            with self.subTest(exact=edited == NEW):
                self.history({}, {"lost.py": NEW}, {"other.py": copy}, {"other.py": edited})
                findings = self.check(1, "--json")["findings"]
                self.assertIn("lost.py", [f["path"] for f in findings if f["level"] == "STOP"])

    def test_generated_markers_only_in_header_comments(self):
        for prefix in ('warning = "Do not edit"\n', 'x=1\n// @generated\n', '\n'*25+'// @generated\n'):
            with self.subTest(prefix=prefix):
                self.history(*({"a.ts": prefix+body} for body in (OLD, LOCAL+OLD, OLD+NEW, LOCAL+OLD)))
                self.check(1)
        def files(body):
            return {f"{i}.ts": "  "+token+" @generated\n"+body
                    for i, token in enumerate(("//", "/*", "*", "#", "--", "<!--", ";"))}
        self.history(files(OLD), files(LOCAL+OLD), files(OLD+NEW), files(LOCAL+OLD))
        self.assertIn("READ", self.check())

    def test_ignore_generated_boundaries(self):
        self.history(*({"outlier/code/a.ts": s} for s in (OLD, LOCAL+OLD, OLD+NEW, LOCAL+OLD)))
        self.check(1, "--ignore-generated", "out")
        self.check(0, "--ignore-generated", r"outlier\code")
        for value in ("", ".", "./", ".\\"):
            with self.subTest(value=value):
                self.check(2, "--ignore-generated", value)

    def test_paths_on_windows_and_missing_scope(self):
        self.history({}, {"src/core/x.py": NEW}, {}, {})
        self.check(1, "--paths", r"src\core")
        self.check(2, "--paths", r"..\outside")
        self.check(2, "--paths", r"C:\outside")
        self.assertIn("requested --paths matched no tracked files",
                      self.check(2, "--paths", "scr", "--json")["error"])
        self.repair({"doc.txt": "tracked"})
        self.check(0, "--paths", "doc.txt")
        self.check(2, "--base", "HEAD", "--paths", "scr")

    def test_unrelated_parent_histories(self):
        left = self.commit({"a.py": OLD})
        right = self.commit({"b.py": NEW})
        merge = self.commit({}, left, right)
        self.assertIn("unrelated histories", self.check(0, "--base", left, "--head", merge))

    def test_criss_cross_merge_bases(self):
        base = self.commit({})
        left = self.commit({"a.py": OLD}, base)
        right = self.commit({"b.py": NEW}, base)
        a = self.commit({}, left, right)
        b = self.commit({}, right, left)
        merge = self.commit({}, a, b)
        self.assertIn("multiple merge bases", self.check(0, "--base", a, "--head", merge))

    def test_diff_cap(self):
        for n, status in ((1980, 1), (1981, 0)):
            body = block("bulk", n)
            self.history(*({"a.py": s} for s in (body, LOCAL+body, body+NEW+NEW, LOCAL+body)))
            output = self.check(status)
            if not status:
                self.assertIn("file exceeds 2000-line diff cap; review manually", output)

    def test_one_sided_cap(self):
        large = block("bulk", 2001)
        base = {"a.py": large}
        self.history(base, base, {"a.py": large+NEW}, {"a.py": LOCAL+large})
        self.assertIn("file exceeds 2000-line diff cap; review manually", self.check())

    def test_legacy_stdout_encoding(self):
        self.history({}, {"日本.py": NEW}, {}, {})
        self.env["PYTHONIOENCODING"] = "cp1252:strict"
        self.assertIn(r"\u65e5", self.check(1))
        self.assertEqual(self.check(1, "--json")["findings"][0]["path"], "日本.py")

    def test_one_sided_helper_extraction(self):
        original = {"a.py": OLD}
        self.history(original, original, {"a.py": OLD+NEW}, {**original, "helper.py": NEW})
        self.assertIn("relocated", self.check())


if __name__ == "__main__":
    unittest.main(verbosity=2)
