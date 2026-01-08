"""命令行：python -m scenario2abacus.cli "..." --out run1 [--no-llm]"""

import argparse
import sys
import io
import os
from pathlib import Path
from typing import Optional, Callable
from .pipeline import generate

# 设置 Windows 控制台编码
if sys.platform == 'win32':
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')
    except AttributeError:
        pass

def create_openai_llm_func(model: str, base_url: Optional[str] = None) -> Callable[[str], str]:
    """
    创建 OpenAI LLM 函数
    
    Args:
        model: 模型名称（如 "gpt-4", "gpt-3.5-turbo"）
        base_url: API base URL（可选，默认使用 OpenAI 官方）
    
    Returns:
        llm_func(prompt: str) -> str
    """
    try:
        from openai import OpenAI
    except ImportError:
        print(
            "错误：未安装 openai 包。\n"
            "请运行：pip install openai\n"
            "或：pip install -e \".[openai]\"",
            file=sys.stderr
        )
        sys.exit(1)
    
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print(
            "错误：未设置 OPENAI_API_KEY 环境变量。\n"
            "请设置：export OPENAI_API_KEY=your_key_here\n"
            "Windows: set OPENAI_API_KEY=your_key_here",
            file=sys.stderr
        )
        sys.exit(1)
    
    client_kwargs = {"api_key": api_key}
    if base_url:
        client_kwargs["base_url"] = base_url
    client = OpenAI(**client_kwargs)
    
    def llm_func(prompt: str) -> str:
        """调用 OpenAI API"""
        try:
            response = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": "你是一个材料计算专家，擅长将自然语言描述转换为结构化的计算参数。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3
            )
            # 返回第一个 choice 的 message content
            content = response.choices[0].message.content
            if not content:
                raise ValueError("API 返回的 content 为空")
            return content
        except Exception as e:
            print(f"错误：调用 OpenAI API 失败: {e}", file=sys.stderr)
            raise
    
    return llm_func

def create_deepseek_llm_func(model: str, base_url: str) -> Callable[[str], str]:
    """
    创建 DeepSeek LLM 函数
    
    Args:
        model: 模型名称（默认 "deepseek-chat"）
        base_url: API base URL（默认 "https://api.deepseek.com"）
    
    Returns:
        llm_func(prompt: str) -> str
    """
    try:
        from openai import OpenAI
    except ImportError:
        print(
            "错误：未安装 openai 包。\n"
            "请运行：pip install openai\n"
            "或：pip install -e \".[openai]\"",
            file=sys.stderr
        )
        sys.exit(1)
    
    api_key = os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        print(
            "错误：未设置 DEEPSEEK_API_KEY 环境变量。\n"
            "请设置：export DEEPSEEK_API_KEY=your_key_here\n"
            "Windows: set DEEPSEEK_API_KEY=your_key_here",
            file=sys.stderr
        )
        sys.exit(1)
    
    client = OpenAI(api_key=api_key, base_url=base_url)
    
    def llm_func(prompt: str) -> str:
        """调用 DeepSeek API，支持 JSON 格式和降级重试"""
        try:
            # 第一次尝试：使用 response_format 强制 JSON 输出
            try:
                response = client.chat.completions.create(
                    model=model,
                    messages=[
                        {"role": "system", "content": "你是一个材料计算专家，擅长将自然语言描述转换为结构化的计算参数。请始终以 JSON 格式输出。"},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.3,
                    response_format={"type": "json_object"}
                )
                content = response.choices[0].message.content
                
                # 如果 content 为空，降级重试（不带 response_format）
                if not content:
                    print("警告：JSON 格式返回空内容，降级重试（不使用 JSON 格式）", file=sys.stderr)
                    response = client.chat.completions.create(
                        model=model,
                        messages=[
                            {"role": "system", "content": "你是一个材料计算专家，擅长将自然语言描述转换为结构化的计算参数。"},
                            {"role": "user", "content": prompt}
                        ],
                        temperature=0.3
                    )
                    content = response.choices[0].message.content
                
                if not content:
                    raise ValueError("API 返回的 content 为空")
                return content
            
            except Exception as e:
                # 如果 JSON 格式失败，降级重试（不带 response_format）
                if "response_format" in str(e) or "json" in str(e).lower():
                    print("警告：JSON 格式请求失败，降级重试（不使用 JSON 格式）", file=sys.stderr)
                    response = client.chat.completions.create(
                        model=model,
                        messages=[
                            {"role": "system", "content": "你是一个材料计算专家，擅长将自然语言描述转换为结构化的计算参数。"},
                            {"role": "user", "content": prompt}
                        ],
                        temperature=0.3
                    )
                    content = response.choices[0].message.content
                    if not content:
                        raise ValueError("API 返回的 content 为空")
                    return content
                else:
                    raise
        
        except Exception as e:
            print(f"错误：调用 DeepSeek API 失败: {e}", file=sys.stderr)
            raise
    
    return llm_func

def create_llm_func(provider: str, model: str, base_url: Optional[str] = None) -> Optional[Callable[[str], str]]:
    """
    根据 provider 创建 LLM 函数
    
    Args:
        provider: LLM 提供商（"none", "openai", "deepseek"）
        model: 模型名称
        base_url: API base URL（可选，仅用于 openai provider）
    
    Returns:
        llm_func 或 None
    """
    if provider == "none":
        return None
    elif provider == "openai":
        return create_openai_llm_func(model, base_url)
    elif provider == "deepseek":
        base_url = base_url or "https://api.deepseek.com"
        return create_deepseek_llm_func(model, base_url)
    else:
        print(f"错误：不支持的 LLM provider: {provider}", file=sys.stderr)
        sys.exit(1)

def main():
    parser = argparse.ArgumentParser(
        description="从自然语言场景生成 ABACUS 输入目录"
    )
    parser.add_argument(
        "text",
        type=str,
        help="自然语言描述文本"
    )
    parser.add_argument(
        "--out",
        type=str,
        required=True,
        help="输出目录路径"
    )
    parser.add_argument(
        "--no-llm",
        action="store_true",
        help="不使用 LLM，使用启发式方法（覆盖 --llm-provider）"
    )
    parser.add_argument(
        "--llm-provider",
        type=str,
        choices=["none", "openai", "deepseek"],
        default="none",
        help="LLM 提供商（默认: none）"
    )
    parser.add_argument(
        "--model",
        type=str,
        default=None,
        help="模型名称（默认: openai=gpt-4o, deepseek=deepseek-chat）"
    )
    parser.add_argument(
        "--base-url",
        type=str,
        default=None,
        help="API base URL（可选，仅用于 openai provider）"
    )
    parser.add_argument(
        "--structure-file",
        type=str,
        help="结构文件路径（可选）"
    )
    parser.add_argument(
        "--reuse-ground-state",
        type=str,
        metavar="<dir>",
        help="复用已有基态密度目录（设置后，band 计算将跳过 SCF 步骤）"
    )
    
    args = parser.parse_args()
    
    # 如果传了 --no-llm，强制不使用 LLM（优先级最高）
    if args.no_llm:
        use_llm = False
        llm_func = None
    else:
        # 根据 --llm-provider 决定
        # 设置默认 model
        if args.model is None:
            if args.llm_provider == "openai":
                model = "gpt-4o"
            elif args.llm_provider == "deepseek":
                model = "deepseek-chat"
            else:
                model = None
        else:
            model = args.model
        
        llm_func = create_llm_func(args.llm_provider, model, args.base_url)
        use_llm = (llm_func is not None)
    
    try:
        # 处理 --reuse-ground-state 参数
        has_ground_state = False
        ground_state_dir = None
        if args.reuse_ground_state:
            has_ground_state = True
            ground_state_dir = args.reuse_ground_state
        
        valuelist, plan = generate(
            args.text,
            args.out,
            use_llm=use_llm,
            llm_func=llm_func,
            structure_file=args.structure_file,
            has_ground_state_density=has_ground_state,
            ground_state_dir=ground_state_dir
        )
        
        print(f"✓ 成功生成 ABACUS 输入目录：{args.out}")
        print(f"  - INPUT, STRU, KPT 已生成")
        print(f"  - valuelist.json, plan.json 已生成")
        
        if plan.get("warnings"):
            print(f"\n⚠ 警告：")
            for warning in plan["warnings"]:
                print(f"  - {warning}")
        
        if plan.get("conflicts"):
            print(f"\n⚠ 冲突：")
            for conflict in plan["conflicts"]:
                print(f"  - {conflict.get('message', '未知冲突')}")
        
        return 0
    except Exception as e:
        print(f"✗ 错误：{e}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())

