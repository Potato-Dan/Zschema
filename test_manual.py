"""手动测试脚本"""

import json
from pathlib import Path
from scenario2abacus.pipeline import generate

# 测试用例
test_cases = [
    "计算块体晶体的单点能量，使用自旋极化",
    "优化一个表面slab的结构",
    "计算一个块体晶体，开启SOC，做结构优化",
    "计算一个分子的能量，只用Gamma点",
]

for i, text in enumerate(test_cases, 1):
    print(f"\n{'='*60}")
    print(f"测试用例 {i}: {text}")
    print('='*60)
    
    out_dir = f"test_output_{i}"
    valuelist, plan = generate(text, out_dir, use_llm=False)
    
    print(f"\n生成的 valuelist:")
    print(json.dumps(valuelist, ensure_ascii=False, indent=2))
    
    print(f"\n生成的 plan (摘要):")
    print(f"  calculation: {plan['derived'].get('calculation')}")
    print(f"  warnings: {len(plan.get('warnings', []))} 个")
    print(f"  conflicts: {len(plan.get('conflicts', []))} 个")
    
    # 检查文件
    out_path = Path(out_dir)
    files = ['INPUT', 'STRU', 'KPT', 'valuelist.json', 'plan.json']
    for f in files:
        exists = (out_path / f).exists()
        print(f"  {f}: {'OK' if exists else 'MISSING'}")

