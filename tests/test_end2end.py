"""端到端测试：至少 8 个 B 用例"""

import pytest
import json
import tempfile
import shutil
from pathlib import Path
from scenario2abacus.pipeline import generate
from scenario2abacus.schema import SCHEMA, get_slot_values

# 测试用例
TEST_CASES = [
    {
        "name": "块体晶体单点计算",
        "text": "我想计算一个块体晶体的单点能量，使用自旋极化",
        "expected_slots": {
            "system_form": "块体晶体/固体（周期）",
            "task": "单点/自洽（SCF）",
            "method_options": ["考虑磁性（自旋极化）"]
        }
    },
    {
        "name": "表面结构优化",
        "text": "优化一个表面slab的结构，需要结构优化",
        "expected_slots": {
            "system_form": "表面/薄膜（slab）",
            "task": "结构优化（relax）"
        }
    },
    {
        "name": "SOC冲突检测",
        "text": "计算一个块体晶体，开启SOC，做结构优化",
        "expected_slots": {
            "system_form": "块体晶体/固体（周期）",
            "task": "结构优化（relax）",
            "method_options": ["考虑自旋轨道耦合（SOC）"]
        },
        "should_have_conflict": True
    },
    {
        "name": "分子体系Gamma点",
        "text": "计算一个分子的能量，只用Gamma点",
        "expected_slots": {
            "system_form": "分子/团簇（非周期）",
            "k_scheme": "k点：只算Γ点（Gamma-only）"
        }
    },
    {
        "name": "能带和DOS计算",
        "text": "计算块体晶体的能带结构和态密度",
        "expected_slots": {
            "system_form": "块体晶体/固体（周期）",
            "properties": ["算能带", "算态密度（DOS/PDOS）"]
        }
    },
    {
        "name": "晶胞优化",
        "text": "优化晶胞参数，需要晶胞优化",
        "expected_slots": {
            "task": "晶胞优化（cell-relax）"
        }
    },
    {
        "name": "vdW和混合泛函",
        "text": "计算一个表面体系，考虑范德华相互作用，使用混合泛函",
        "expected_slots": {
            "system_form": "表面/薄膜（slab）",
            "method_options": ["考虑范德华/弱相互作用（vdW）", "用混合泛函（Hybrid）"]
        }
    },
    {
        "name": "MD计算",
        "text": "对块体晶体做分子动力学模拟",
        "expected_slots": {
            "system_form": "块体晶体/固体（周期）",
            "task": "分子动力学（MD）"
        }
    },
    {
        "name": "从文件导入结构",
        "text": "从CIF文件导入结构，做单点计算",
        "expected_slots": {
            "structure_source": "从文件导入结构",
            "task": "单点/自洽（SCF）"
        }
    },
    {
        "name": "GPU加速",
        "text": "计算大体系，使用GPU加速",
        "expected_slots": {
            "run_accel": ["GPU加速"]
        }
    }
]

@pytest.fixture
def temp_dir():
    """临时目录"""
    dir_path = tempfile.mkdtemp()
    yield dir_path
    shutil.rmtree(dir_path)

def test_generate_creates_files(temp_dir):
    """测试生成的文件存在"""
    text = "计算块体晶体的单点能量"
    valuelist, plan = generate(text, temp_dir, use_llm=False)
    
    dir_path = Path(temp_dir)
    assert (dir_path / "INPUT").exists()
    assert (dir_path / "STRU").exists()
    assert (dir_path / "KPT").exists()
    assert (dir_path / "valuelist.json").exists()
    assert (dir_path / "plan.json").exists()

def test_valuelist_format(temp_dir):
    """测试 valuelist 格式正确"""
    text = "计算块体晶体的单点能量，使用自旋极化"
    valuelist, plan = generate(text, temp_dir, use_llm=False)
    
    # 检查所有字段都在 schema 中
    for slot in valuelist.keys():
        if slot == "evidence":
            continue
        assert slot in SCHEMA, f"{slot} 不在 schema 中"
    
    # 检查 single 类型
    for slot, value in valuelist.items():
        if slot == "evidence":
            continue
        slot_type = SCHEMA[slot]["type"]
        if slot_type == "single":
            assert value is None or isinstance(value, str), \
                f"{slot} 是 single 类型，但值不是字符串或 None"
            if value is not None:
                assert value in get_slot_values(slot), \
                    f"{slot} 的值 {value} 不在枚举中"
        else:  # multi
            assert isinstance(value, list), \
                f"{slot} 是 multi 类型，但值不是列表"
            for v in value:
                assert v in get_slot_values(slot), \
                    f"{slot} 的值 {v} 不在枚举中"

def test_single_slot_not_multiple(temp_dir):
    """测试 single slot 不会多选"""
    text = "计算块体晶体"
    valuelist, plan = generate(text, temp_dir, use_llm=False)
    
    for slot, value in valuelist.items():
        if slot == "evidence":
            continue
        if SCHEMA[slot]["type"] == "single":
            assert not isinstance(value, list), \
                f"{slot} 是 single 类型，但返回了列表"

def test_multi_slot_is_array(temp_dir):
    """测试 multi slot 是数组"""
    text = "计算块体晶体，考虑磁性和SOC，算能带和DOS"
    valuelist, plan = generate(text, temp_dir, use_llm=False)
    
    for slot, value in valuelist.items():
        if slot == "evidence":
            continue
        if SCHEMA[slot]["type"] == "multi":
            assert isinstance(value, list), \
                f"{slot} 是 multi 类型，但值不是列表"

def test_soc_relax_conflict(temp_dir):
    """测试 SOC + relax 冲突检测"""
    text = "计算块体晶体，开启SOC，做结构优化"
    valuelist, plan = generate(text, temp_dir, use_llm=False)
    
    # 手动设置确保是 SOC + relax（如果启发式没有识别）
    valuelist["method_options"] = ["考虑自旋轨道耦合（SOC）"]
    valuelist["task"] = "结构优化（relax）"
    
    # 重新生成 plan
    from scenario2abacus.planner import plan_from_valuelist
    plan = plan_from_valuelist(valuelist)
    
    # 检查是否有冲突
    has_soc = "考虑自旋轨道耦合（SOC）" in valuelist.get("method_options", [])
    is_relax = valuelist.get("task") == "结构优化（relax）"
    
    if has_soc and is_relax:
        assert len(plan.get("conflicts", [])) > 0, \
               f"SOC + relax 应该产生冲突，实际 conflicts: {plan.get('conflicts')}"
        # 检查冲突消息
        has_soc_message = any(
            "SOC" in str(c.get("message", "")) or "力/应力" in str(c.get("message", ""))
            for c in plan.get("conflicts", [])
        )
        assert has_soc_message, "冲突消息应该包含 SOC 或力/应力"

@pytest.mark.parametrize("test_case", TEST_CASES)
def test_specific_cases(temp_dir, test_case):
    """测试特定用例"""
    text = test_case["text"]
    valuelist, plan = generate(text, temp_dir, use_llm=False)
    
    # 检查期望的 slot 值
    expected_slots = test_case.get("expected_slots", {})
    for slot, expected_value in expected_slots.items():
        actual_value = valuelist.get(slot)
        if isinstance(expected_value, list):
            # multi 类型：检查是否包含所有期望值
            assert isinstance(actual_value, list), \
                f"{slot} 应该是列表"
            for ev in expected_value:
                assert ev in actual_value, \
                    f"{slot} 应该包含 {ev}，但实际是 {actual_value}"
        else:
            # single 类型
            assert actual_value == expected_value, \
                f"{slot} 期望 {expected_value}，实际 {actual_value}"
    
    # 检查冲突
    if test_case.get("should_have_conflict"):
        assert len(plan.get("conflicts", [])) > 0 or \
               len(plan.get("warnings", [])) > 0, \
               "应该产生冲突或警告"

def test_plan_json_structure(temp_dir):
    """测试 plan.json 结构"""
    text = "计算块体晶体"
    valuelist, plan = generate(text, temp_dir, use_llm=False)
    
    # 检查 plan 包含必要字段
    assert "derived" in plan
    assert "defaults" in plan
    assert "warnings" in plan
    assert "conflicts" in plan
    
    # 检查 derived 包含 calculation
    assert "calculation" in plan["derived"]

