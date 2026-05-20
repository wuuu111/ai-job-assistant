def generation_to_markdown(title: str, output: str) -> str:
    return f"# {title}\n\n{output.strip()}\n"
