import os
import sys
from unittest import case
from dotenv import load_dotenv
from google import genai
from google.genai import types
from functions.get_files_info import schema_get_files_info
from functions.write_file import schema_write_file
from functions.get_file_content import schema_get_file_content
from functions.run_python_file import schema_run_python_file
from functions.get_files_info import get_files_info
from functions.write_file import write_file
from functions.get_file_content import get_file_content
from functions.run_python_file import run_python_file

def checkArgs(args):
    if len(args) < 2:
        print('Usage: python main.py <"Question"> [--verbose]')
        sys.exit(1)

def call_function(function_call_part, verbose=False):
    if verbose:
        print(f"Calling function: {function_call_part.name}({function_call_part.args})")
    else:
        print(f" - Calling function: {function_call_part.name}")
    if function_call_part is not None:
        function_call_part.args['working_directory'] = './'
        function_result = None
        match function_call_part.name:
            case "get_files_info":
                function_result = get_files_info(**function_call_part.args)
            case "get_file_content":
                function_result = get_file_content(**function_call_part.args)
            case "write_file":
                function_result = write_file(**function_call_part.args)
            case "run_python_file":
                function_result = run_python_file(**function_call_part.args)
            case _:
                return types.Content(
                    role="tool",
                    parts=[
                        types.Part.from_function_response(
                            name=function_call_part.name,
                            response={"error": f"Unknown function: {function_call_part.name}"},
                        )
                    ],
                )
        return types.Content(
            role="tool",
            parts=[
                types.Part.from_function_response(
                    name=function_call_part.name,
                    response={"result": function_result},
                )
            ],
        )
    return types.FunctionCall(**function_call_part)

def main():
    checkArgs(sys.argv)
    system_prompt = """
You are a helpful AI coding agent.

When a user asks a question or makes a request, make a function call plan. You can perform the following operations:

- List files and directories
- Read file contents
- Execute Python files with optional arguments
- Write or overwrite files

All paths you provide should be relative to the working directory. You do not need to specify the working directory in your function calls as it is automatically injected for security reasons.
"""
    user_prompt = sys.argv[1]
    messages = [
        types.Content(role="user", parts=[types.Part(text=user_prompt)]),
    ]
    if len(sys.argv) > 2 and sys.argv[2] == '--verbose':
        verbose = True
    else:
        verbose = False
    if verbose:
        print(f"User prompt: {user_prompt}")
    available_functions = types.Tool(
        function_declarations=[
            schema_get_files_info,
            schema_write_file,
            schema_get_file_content,
            schema_run_python_file,
        ]
    )   
    load_dotenv()
    api_key = os.environ.get("GEMINI_API_KEY")
    client = genai.Client(api_key=api_key)
    maxcount = 20
    lastresponse = ""
    while maxcount > 0:
        response = client.models.generate_content(
            model='gemini-2.0-flash-001', contents=messages,
            config=types.GenerateContentConfig(tools=[available_functions], system_instruction=system_prompt),
        )
        for candidate in response.candidates:
            messages.append(candidate.content)
        function_call_part = response.function_calls[0] if response.function_calls else None
        if function_call_part is not None:
            call_result = call_function(function_call_part, verbose=verbose)
            messages.append(types.Content(
                role="user",
                parts=[
                    types.Part.from_function_response(
                        name=call_result.parts[0].function_response.name,
                        response={"result": call_result.parts[0].function_response.response['result']},
                    )
                ],
            ))
        if response.text is None:
            print(f"Final response:\n{lastresponse}")
            break
        else:
            lastresponse = response.text

        maxcount -= 1
    #    print(call_result.parts[0].function_response.response['result'])
    
    if verbose:
        print(f'Prompt tokens: {response.usage_metadata.prompt_token_count}')
        print(f'Response tokens: {response.usage_metadata.candidates_token_count}')

if __name__ == "__main__":
    main()
