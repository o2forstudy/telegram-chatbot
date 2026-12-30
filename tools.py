from langchain_core.tools import tool


@tool
def add_numbers(a: int, b: int) -> int:
    """Add two integers and return their sum."""
    return a + b


TOOLS = [add_numbers]
