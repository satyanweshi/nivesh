import os
import subprocess
import json
import tempfile
from RestrictedPython import compile_restricted
from RestrictedPython.Eval import default_guarded_getiter
from RestrictedPython.Guards import safer_getattr


class SandboxExecutor:
    MAX_EXECUTION_TIME = int(os.environ.get("SANDBOX_MAX_EXECUTION_TIME", "30"))
    MAX_MEMORY_MB = int(os.environ.get("SANDBOX_MAX_MEMORY_MB", "512"))
    MAX_OUTPUT_CHARS = int(os.environ.get("SANDBOX_MAX_OUTPUT_CHARS", "10000"))

    def run(self, code, language="python", timeout=None, context=None):
        timeout = timeout or self.MAX_EXECUTION_TIME
        context = context or {}

        if language == "python":
            return self._execute_python(code, timeout, context)
        else:
            return {"error": f"Unsupported language: {language}"}

    def _execute_python(self, code, timeout, context):
        wrapper = self._wrap_code(code, context)

        with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=True) as f:
            f.write(wrapper)
            f.flush()

            try:
                result = subprocess.run(
                    ["python", f.name],
                    capture_output=True,
                    text=True,
                    timeout=timeout,
                    env=self._sandbox_env(),
                )

                output = result.stdout[: self.MAX_OUTPUT_CHARS]
                error = result.stderr[: self.MAX_OUTPUT_CHARS] if result.stderr else None

                if result.returncode != 0:
                    return {"success": False, "error": error, "output": output}

                try:
                    parsed = json.loads(output.strip().split("\n")[-1])
                    return {"success": True, "result": parsed}
                except json.JSONDecodeError:
                    return {"success": True, "output": output}

            except subprocess.TimeoutExpired:
                return {"success": False, "error": f"Execution timed out after {timeout}s"}
            except Exception as e:
                return {"success": False, "error": str(e)}

    def _wrap_code(self, code, context):
        context_json = json.dumps(context)
        return f"""
import json
import sys

context = json.loads('{context_json}')
result = None

try:
{self._indent(code, 4)}
except Exception as e:
    result = {{"error": str(e)}}

if result is not None:
    print(json.dumps(result))
"""

    def _indent(self, code, spaces):
        indent = " " * spaces
        return "\n".join(indent + line for line in code.strip().split("\n"))

    def _sandbox_env(self):
        return {
            "PYTHONPATH": "",
            "HOME": "/tmp",
            "PATH": os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin"),
        }