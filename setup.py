"""安装配置"""

from setuptools import setup, find_packages

setup(
    name="scenario2abacus",
    version="0.1.0",
    description="从自然语言场景生成 ABACUS 计算输入目录",
    packages=find_packages(),
    python_requires=">=3.8",
    extras_require={
        "openai": ["openai>=1.0.0"],
    },
    entry_points={
        "console_scripts": [
            "scenario2abacus=scenario2abacus.cli:main",
        ],
    },
)

