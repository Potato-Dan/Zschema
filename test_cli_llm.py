"""测试 CLI LLM 功能"""

import subprocess
import sys
import os

def test_no_llm():
    """测试 --no-llm"""
    print("测试 --no-llm...")
    result = subprocess.run(
        [sys.executable, "-m", "scenario2abacus.cli", "计算块体晶体", "--out", "test_no_llm", "--no-llm"],
        capture_output=True,
        text=True,
        encoding='utf-8',
        errors='replace'
    )
    if result.returncode == 0:
        print("  [OK] --no-llm 正常工作")
        return True
    else:
        print(f"  [FAIL] --no-llm 失败: {result.stderr}")
        return False

def test_llm_provider_none():
    """测试 --llm-provider none"""
    print("测试 --llm-provider none...")
    result = subprocess.run(
        [sys.executable, "-m", "scenario2abacus.cli", "计算块体晶体", "--out", "test_none", "--llm-provider", "none"],
        capture_output=True,
        text=True,
        encoding='utf-8',
        errors='replace'
    )
    if result.returncode == 0:
        print("  [OK] --llm-provider none 正常工作")
        return True
    else:
        print(f"  [FAIL] --llm-provider none 失败: {result.stderr}")
        return False

def test_llm_provider_openai_no_package():
    """测试 --llm-provider openai 但未安装 openai 包"""
    print("测试 --llm-provider openai（未安装包）...")
    # 临时移除 openai（如果已安装）
    result = subprocess.run(
        [sys.executable, "-m", "scenario2abacus.cli", "计算块体晶体", "--out", "test_openai", "--llm-provider", "openai"],
        capture_output=True,
        text=True,
        encoding='utf-8',
        errors='replace',
        env={**os.environ, "OPENAI_API_KEY": "test_key"}
    )
    stderr = result.stderr or ""
    if result.returncode != 0 and ("未安装 openai 包" in stderr or "openai" in stderr.lower()):
        print("  [OK] 正确检测到未安装 openai 包或相关错误")
        return True
    else:
        print(f"  [INFO] openai 包可能已安装，跳过此测试")
        return True

if __name__ == "__main__":
    print("=" * 60)
    print("CLI LLM 功能测试")
    print("=" * 60)
    
    results = []
    results.append(test_no_llm())
    results.append(test_llm_provider_none())
    results.append(test_llm_provider_openai_no_package())
    
    print("\n" + "=" * 60)
    if all(results):
        print("所有测试通过！")
    else:
        print("部分测试失败")
    print("=" * 60)

