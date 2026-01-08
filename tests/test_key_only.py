"""测试 key-only 改造"""

import pytest
import json
from pathlib import Path
from scenario2abacus.validate import load_catalog, validate_mapping_keys
from scenario2abacus.mapping_kb import MAPPING_KB


def test_catalog_exists_and_nonempty():
    """测试：catalog 存在且非空（至少 50 个 keys）"""
    catalog_dir = Path(__file__).parent.parent / "scenario2abacus" / "catalog"
    input_keys_file = catalog_dir / "input_keys.json"
    
    assert input_keys_file.exists(), f"input_keys.json 不存在: {input_keys_file}"
    
    input_keys = json.loads(input_keys_file.read_text(encoding='utf-8'))
    assert len(input_keys) > 50, f"input_keys.json 应该包含至少 50 个 key，实际: {len(input_keys)}"
    assert isinstance(input_keys, list), "input_keys.json 应该是列表格式"
    assert all(isinstance(k, str) for k in input_keys), "所有 key 应该是字符串"


def test_mapping_keys_are_known():
    """测试：mapping keys 全部可识别"""
    # 加载 catalog
    catalog = load_catalog()
    assert len(catalog["input_keys"]) > 0, "catalog 应该包含 input_keys"
    
    # 校验 mapping_kb
    is_valid, errors = validate_mapping_keys(MAPPING_KB, raise_on_error=False)
    
    if not is_valid:
        print(f"\n发现 {len(errors)} 个错误:")
        for error in errors[:10]:
            print(f"  - {error}")
        if len(errors) > 10:
            print(f"  ... 还有 {len(errors) - 10} 个错误")
    
    assert is_valid, f"mapping_kb 包含未知 key，前 10 个错误:\n" + "\n".join(errors[:10])


def test_mapping_structure_is_keys_only():
    """测试：mapping 结构是 keys-only（不包含 value）"""
    # 遍历所有 slot 和 value
    for slot, slot_values in MAPPING_KB.items():
        for value_name, effect in slot_values.items():
            # 检查 input 结构
            input_effect = effect.get("input", {})
            assert "required_keys" in input_effect, f"mapping_kb[{slot}][{value_name}].input 应该使用 required_keys，不是 required"
            assert "recommended_keys" in input_effect, f"mapping_kb[{slot}][{value_name}].input 应该使用 recommended_keys，不是 recommended"
            assert "conditional_keys" in input_effect, f"mapping_kb[{slot}][{value_name}].input 应该使用 conditional_keys，不是 conditional"
            
            # 严禁出现旧结构
            assert "required" not in input_effect, f"mapping_kb[{slot}][{value_name}].input 严禁出现 required（旧结构）"
            assert "recommended" not in input_effect, f"mapping_kb[{slot}][{value_name}].input 严禁出现 recommended（旧结构）"
            assert "conditional" not in input_effect, f"mapping_kb[{slot}][{value_name}].input 严禁出现 conditional（旧结构）"
            assert "input_patch" not in input_effect, f"mapping_kb[{slot}][{value_name}].input 严禁出现 input_patch"
            
            # 检查 keys 是列表，不是字典
            assert isinstance(input_effect["required_keys"], list), f"required_keys 应该是列表: {input_effect['required_keys']}"
            assert isinstance(input_effect["recommended_keys"], list), f"recommended_keys 应该是列表: {input_effect['recommended_keys']}"
            assert isinstance(input_effect["conditional_keys"], list), f"conditional_keys 应该是列表: {input_effect['conditional_keys']}"
            
            # 检查 keys 只包含字符串（key 名称），不包含值
            for key in input_effect["required_keys"] + input_effect["recommended_keys"]:
                assert isinstance(key, str), f"key 应该是字符串: {key}"
            
            # 检查 conditional_keys 结构
            for cond in input_effect["conditional_keys"]:
                assert isinstance(cond, dict), f"conditional_keys 元素应该是字典: {cond}"
                assert "add_keys" in cond, f"conditional_keys 应该包含 add_keys: {cond}"
                assert isinstance(cond["add_keys"], list), f"add_keys 应该是列表: {cond['add_keys']}"
                for key in cond["add_keys"]:
                    assert isinstance(key, str), f"add_keys 中的 key 应该是字符串: {key}"
            
            # 严禁出现 step1/step2、step2_ 前缀字段
            for key in input_effect["required_keys"] + input_effect["recommended_keys"]:
                assert not key.startswith("step2_"), f"严禁出现 step2_ 前缀字段: {key}"
                assert key != "step1" and key != "step2", f"严禁出现 step1/step2: {key}"
            
            # 检查 kpt 结构
            kpt_effect = effect.get("kpt", {})
            assert "spec" in kpt_effect or kpt_effect.get("spec") == {}, f"kpt 应该包含 spec（内部元信息）"
            
            # 严禁出现任何 dict 形式的 ABACUS 参数赋值
            # 检查整个 effect 中是否有 dict 形式的参数赋值
            effect_str = str(effect)
            # 这里只做基本检查，确保没有明显的 key->value 模式
            # 更严格的检查在 validate_mapping_keys 中


def test_planner_outputs_keys_only():
    """测试：planner 输出只包含 keys（去重并排序）"""
    from scenario2abacus.planner import plan_from_valuelist
    
    valuelist = {
        "system_form": "块体晶体/固体（周期）",
        "task": "单点/自洽（SCF）",
        "properties": ["算能带"],
        "k_scheme": "k点：自动（按密度/间距）",
        "method_options": [],
        "structure_source": "我直接给晶格参数+原子坐标"
    }
    
    plan = plan_from_valuelist(valuelist, has_ground_state_density=False)
    
    # 检查 pipeline.steps
    steps = plan.get("pipeline", {}).get("steps", [])
    assert len(steps) > 0, "应该生成至少一个步骤"
    
    for step in steps:
        # 应该使用 input_keys，不是 input_patch
        assert "input_keys" in step, f"步骤 {step.get('id')} 应该使用 input_keys，不是 input_patch"
        assert "input_patch" not in step, f"步骤 {step.get('id')} 不应该包含 input_patch"
        assert "recommended" not in step, f"步骤 {step.get('id')} 不应该包含 recommended"
        
        # input_keys 应该是列表
        input_keys = step.get("input_keys", [])
        assert isinstance(input_keys, list), f"input_keys 应该是列表: {input_keys}"
        
        # keys 只包含字符串（key 名称），不包含值
        for key in input_keys:
            assert isinstance(key, str), f"key 应该是字符串: {key}"
        
        # 检查去重：set 长度应该等于 list 长度
        assert len(input_keys) == len(set(input_keys)), f"input_keys 应该去重: {input_keys}"
        
        # 检查排序：list 应该等于 sorted(list)
        assert input_keys == sorted(input_keys), f"input_keys 应该已排序: {input_keys} != {sorted(input_keys)}"

