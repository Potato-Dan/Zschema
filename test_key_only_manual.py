"""手动测试 key-only 改造"""

import sys
import json
from pathlib import Path
from scenario2abacus.validate import load_catalog, validate_mapping_keys
from scenario2abacus.mapping_kb import MAPPING_KB
from scenario2abacus.planner import plan_from_valuelist

def test_catalog_exists():
    """测试：catalog 存在且非空"""
    print("=" * 60)
    print("测试 1: catalog 存在且非空")
    print("=" * 60)
    
    catalog_dir = Path("scenario2abacus/catalog")
    input_keys_file = catalog_dir / "input_keys.json"
    
    assert input_keys_file.exists(), f"input_keys.json 不存在: {input_keys_file}"
    
    input_keys = json.loads(input_keys_file.read_text(encoding='utf-8'))
    print(f"input_keys.json: {len(input_keys)} keys")
    
    assert len(input_keys) > 20, f"应该包含至少 20 个 key，实际: {len(input_keys)}"
    assert isinstance(input_keys, list), "应该是列表格式"
    
    print(f"[OK] 测试通过\n")


def test_mapping_keys_validation():
    """测试：mapping keys 全部可识别"""
    print("=" * 60)
    print("测试 2: mapping keys 全部可识别")
    print("=" * 60)
    
    catalog = load_catalog()
    print(f"Catalog loaded: {len(catalog['input_keys'])} input keys")
    
    is_valid, errors = validate_mapping_keys(MAPPING_KB, raise_on_error=False)
    
    if errors:
        print(f"\n发现 {len(errors)} 个错误:")
        for error in errors[:5]:
            print(f"  - {error}")
    else:
        print("所有 keys 都在 catalog 中")
    
    assert is_valid, f"mapping_kb 包含未知 key，前 5 个错误:\n" + "\n".join(errors[:5])
    
    print(f"[OK] 测试通过\n")


def test_mapping_structure():
    """测试：mapping 结构是 keys-only"""
    print("=" * 60)
    print("测试 3: mapping 结构是 keys-only")
    print("=" * 60)
    
    band_effect = MAPPING_KB.get("properties", {}).get("算能带", {})
    
    input_effect = band_effect.get("input", {})
    assert "required_keys" in input_effect, "应该使用 required_keys"
    assert "recommended_keys" in input_effect, "应该使用 recommended_keys"
    assert isinstance(input_effect["recommended_keys"], list), "recommended_keys 应该是列表"
    
    print(f"算能带 recommended_keys: {input_effect['recommended_keys']}")
    
    # 检查 keys 只包含字符串（key 名称），不包含值
    for key in input_effect["recommended_keys"]:
        assert isinstance(key, str), f"key 应该是字符串: {key}"
    
    print(f"[OK] 测试通过\n")


def test_planner_outputs_keys_only():
    """测试：planner 输出只包含 keys"""
    print("=" * 60)
    print("测试 4: planner 输出 keys-only")
    print("=" * 60)
    
    valuelist = {
        "system_form": "块体晶体/固体（周期）",
        "task": "单点/自洽（SCF）",
        "properties": ["算能带"],
        "k_scheme": "k点：自动（按密度/间距）",
        "method_options": [],
        "structure_source": "我直接给晶格参数+原子坐标"
    }
    
    plan = plan_from_valuelist(valuelist, has_ground_state_density=False)
    
    steps = plan.get("pipeline", {}).get("steps", [])
    print(f"pipeline.steps 数量: {len(steps)}")
    
    for step in steps:
        print(f"\n步骤 {step['id']}:")
        assert "input_keys" in step, f"应该使用 input_keys，不是 input_patch"
        assert "input_patch" not in step, f"不应该包含 input_patch"
        
        input_keys = step.get("input_keys", [])
        print(f"  input_keys: {input_keys}")
        assert isinstance(input_keys, list), f"input_keys 应该是列表: {input_keys}"
        
        for key in input_keys:
            assert isinstance(key, str), f"key 应该是字符串: {key}"
    
    print(f"[OK] 测试通过\n")


if __name__ == "__main__":
    try:
        test_catalog_exists()
        test_mapping_keys_validation()
        test_mapping_structure()
        test_planner_outputs_keys_only()
        print("=" * 60)
        print("所有测试通过！")
        print("=" * 60)
    except Exception as e:
        print(f"\n[FAIL] 测试失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

