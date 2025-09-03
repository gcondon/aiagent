import os
import subprocess
from google.genai import types

schema_run_python_file = types.FunctionDeclaration(
    name="run_python_file",
    description="Executes a Python file in the specified directory, constrained to the working directory.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "file_path": types.Schema(
                type=types.Type.STRING,
                description="The python file to run, relative to the working directory.",
            ),
            "args": types.Schema(
                type=types.Type.ARRAY,
                items=types.Schema(
                    type=types.Type.STRING,
                    description="Arguments to pass to the python file.",
                ),
            ),
        },
    ),
)

def run_python_file(working_directory, file_path, args=[]):
    try:
        rel_path = os.path.join(working_directory, file_path)
        abs_working = os.path.abspath(working_directory)
        abs_path = os.path.abspath(rel_path)
        if not abs_path.startswith(abs_working):
            return f'Error: Cannot execute "{file_path}" as it is outside the permitted working directory'
        if not os.path.isfile(rel_path):
            return f'Error: File "{file_path}" not found.'    
        if not file_path.endswith(".py"):
            return f'Error: "{file_path}" is not a Python file.'
        completed_process = subprocess.run(["python3", rel_path] + args, capture_output=True, text=True, timeout=30)
        result = ""
        if len(completed_process.stderr) == 0 and len(completed_process.stdout) == 0:
            result += "No output produced."
        if len(completed_process.stdout) > 0:
            result += f"STDOUT: {completed_process.stdout}\n"
        if len(completed_process.stderr) > 0:
            result += f"STDERR: {completed_process.stderr}\n"
        if completed_process.returncode != 0:
            result += f"Process exited with code {completed_process.returncode}"

        return result
    except Exception as e:
        return f"Error: executing Python file: {e}"