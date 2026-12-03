
import os
import sys
import operator
import subprocess

from pathlib import Path
from typing import Annotated

from dotenv import load_dotenv
from typing_extensions import TypedDict

from langchain_core.messages import AnyMessage, SystemMessage
from langchain_core.tools import tool
from langchain_groq import ChatGroq

from langgraph.graph import START, END, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition


# --------------------------------------------------
# 1. Environment configuration
# --------------------------------------------------

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY is missing from environment variables")


# --------------------------------------------------
# 2. Workspace configuration
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
WORKSPACE = (BASE_DIR / "chat_gpt").resolve()

WORKSPACE.mkdir(parents=True, exist_ok=True)


def get_safe_path(filename: str) -> Path:
    """
    Resolve a filename inside the chat_gpt workspace.
    Prevent access outside the workspace.
    """

    requested_path = Path(filename)

    if requested_path.is_absolute():
        raise ValueError("Absolute paths are not allowed.")

    safe_path = (WORKSPACE / requested_path).resolve()

    if not safe_path.is_relative_to(WORKSPACE):
        raise ValueError("Access outside chat_gpt/ is not allowed.")

    return safe_path


# --------------------------------------------------
# 3. Define tools
# --------------------------------------------------

@tool
def create_file(filename: str, content: str) -> str:
    """
    Create a file inside the chat_gpt workspace.

    filename: Relative filename, such as binary_search.py
    content: Complete file content.
    """

    try:
        file_path = get_safe_path(filename)

        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(content, encoding="utf-8")

        return f"File created successfully: {file_path.relative_to(WORKSPACE)}"

    except Exception as error:
        return f"File creation failed: {error}"


@tool
def read_file(filename: str) -> str:
    """
    Read an existing file from the chat_gpt workspace.
    """

    try:
        file_path = get_safe_path(filename)

        if not file_path.is_file():
            return f"File not found: {filename}"

        return file_path.read_text(encoding="utf-8")

    except Exception as error:
        return f"File reading failed: {error}"


@tool
def list_files() -> str:
    """
    List files inside the chat_gpt workspace.
    """

    try:
        files = [
            str(path.relative_to(WORKSPACE))
            for path in WORKSPACE.rglob("*")
            if path.is_file()
        ]

        return "\n".join(files) if files else "Workspace is empty."

    except Exception as error:
        return f"Could not list files: {error}"


@tool
def run_python_file(filename: str) -> str:
    """
    Execute a Python file inside the chat_gpt workspace.

    filename: Relative Python filename, such as binary_search.py.
    """

    try:
        file_path = get_safe_path(filename)

        if not file_path.is_file():
            return f"Python file not found: {filename}"

        if file_path.suffix.lower() != ".py":
            return "Only Python files can be executed."

        result = subprocess.run(
            [sys.executable, str(file_path)],
            cwd=str(WORKSPACE),
            capture_output=True,
            text=True,
            timeout=30,
            shell=False
        )

        output = result.stdout
        errors = result.stderr

        response = f"Exit code: {result.returncode}\n"

        if output:
            response += f"\nOutput:\n{output}"

        if errors:
            response += f"\nErrors:\n{errors}"

        return response

    except subprocess.TimeoutExpired:
        return "Execution timed out after 30 seconds."

    except Exception as error:
        return f"Execution failed: {error}"


# --------------------------------------------------
# 4. Register tools
# --------------------------------------------------

TOOLS = [
    create_file,
    read_file,
    list_files,
    run_python_file
]


# --------------------------------------------------
# 5. Initialize Groq
# --------------------------------------------------

llm = ChatGroq(
    api_key=GROQ_API_KEY,
    model="openai/gpt-oss-20b",
    temperature=0,
    max_retries=2
)

llm_with_tools = llm.bind_tools(TOOLS)


# --------------------------------------------------
# 6. Define LangGraph state
# --------------------------------------------------

class MessagesState(TypedDict):
    messages: Annotated[list[AnyMessage], operator.add]
    llm_calls: int


# --------------------------------------------------
# 7. System prompt
# --------------------------------------------------

SYSTEM_PROMPT = """
You are an AI coding assistant controlled through voice.

Your job is to understand the user's request and use the
available tools when necessary.

IMPORTANT RULES:

1. All generated files must be inside chat_gpt/.
2. Never use shell commands.
3. Use create_file to create files.
4. Use read_file to inspect existing files.
5. Use list_files to inspect the workspace.
6. Use run_python_file to execute Python files.
7. When creating a program, generate complete and executable code.
8. After executing a program, explain its output and errors.
9. Do not claim a file was created or executed unless the tool confirms it.
10. If no tool is required, answer normally.

For creating and executing a Python program:
- First create the file.
- Then execute it using run_python_file.
- Finally explain the result.
"""


# --------------------------------------------------
# 8. LLM node
# --------------------------------------------------

def llm_call(state: MessagesState) -> dict:
    """
    Ask the LLM to respond or call an appropriate tool.
    """

    response = llm_with_tools.invoke(
        [
            SystemMessage(content=SYSTEM_PROMPT),
            *state["messages"]
        ]
    )

    return {
        "messages": [response],
        "llm_calls": state.get("llm_calls", 0) + 1
    }


# --------------------------------------------------
# 9. Build LangGraph workflow
# --------------------------------------------------

agent_builder = StateGraph(MessagesState)

agent_builder.add_node("llm_call", llm_call)

agent_builder.add_node(
    "tools",
    ToolNode(TOOLS, handle_tool_errors=True)
)

agent_builder.add_edge(START, "llm_call")

agent_builder.add_conditional_edges(
    "llm_call",
    tools_condition
)

agent_builder.add_edge("tools", "llm_call")


# --------------------------------------------------
# 10. Compile graph with MongoDB checkpointer
# --------------------------------------------------

def create_chat_graph(checkpointer):
    return agent_builder.compile(
        checkpointer=checkpointer
    )
