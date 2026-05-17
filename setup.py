from setuptools import setup, find_packages

setup(
    name="code-evolver-agent",
    version="0.1.0",
    description="Multi-Agent incremental code evolution and technical debt governance system",
    packages=find_packages(),
    python_requires=">=3.10",
    install_requires=[
        "openai>=1.30.0",
        "anthropic>=0.25.0",
        "faiss-cpu>=1.7.4",
        "tiktoken>=0.7.0",
        "pyyaml>=6.0",
        "gitpython>=3.1.43",
        "rich>=13.7.0",
        "click>=8.1.7",
        "pydantic>=2.7.0",
        "tree-sitter>=0.21.0",
        "networkx>=3.3",
    ],
    entry_points={
        "console_scripts": [
            "code-evolver=code_evolver.__main__:cli",
        ],
    },
)
