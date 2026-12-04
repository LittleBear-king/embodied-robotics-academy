import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


SOURCE = Path(__file__).resolve().with_name("service.c")
VERSION = b"joint-service 0.1.0\n"
USAGE = b"usage: joint-service --version | --help\n"


class ReceiptTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        compiler = shutil.which("cc")
        if compiler is None:
            raise RuntimeError("an existing native C11 compiler (cc) is required")
        temp = tempfile.TemporaryDirectory(prefix="le008-")
        cls.addClassCleanup(temp.cleanup)
        cls.work = Path(temp.name)
        cls.app = cls.work / "joint-service"
        env = {"PATH": os.defpath, "LC_ALL": "C", "TMPDIR": str(cls.work)}
        subprocess.run([compiler, "-std=c11", "-Wall", "-Wextra", "-Werror",
                        "-pedantic", str(SOURCE), "-o", str(cls.app)],
                       cwd=cls.work, env=env, check=True, timeout=30)

    def invoke(self, *args, extra_env=None):
        env = {"LC_ALL": "C", **(extra_env or {})}
        result = subprocess.run([str(self.app), *args], cwd=self.work, env=env,
                                stdin=subprocess.DEVNULL, capture_output=True, timeout=5)
        return result.returncode, result.stdout, result.stderr

    def test_version_is_exact_and_repeatable(self):
        for _ in range(2):
            self.assertEqual(self.invoke("--version"), (0, VERSION, b""))

    def test_environment_does_not_supply_version(self):
        self.assertEqual(self.invoke("--version", extra_env={"JOINT_VERSION": "wrong"}),
                         (0, VERSION, b""))

    def test_help(self):
        self.assertEqual(self.invoke("--help"), (0, USAGE, b""))

    def test_invalid_arguments_never_report_version(self):
        for args in [(), ("--vers",), ("--version", "extra"), ("--Version",),
                     ("--help", "--version"), ("",)]:
            with self.subTest(args=args):
                self.assertEqual(self.invoke(*args), (2, b"", USAGE))

    def test_stdout_failure_returns_error(self):
        readonly = self.work / "read-only-stdout.txt"
        readonly.write_bytes(b"")
        with readonly.open("rb") as out:
            result = subprocess.run([str(self.app), "--version"], cwd=self.work,
                                    env={"LC_ALL": "C"}, stdin=subprocess.DEVNULL,
                                    stdout=out, stderr=subprocess.PIPE, timeout=5)
        self.assertEqual((result.returncode, result.stderr), (1, b"joint-service: output failed\n"))
        self.assertEqual(readonly.read_bytes(), b"")
