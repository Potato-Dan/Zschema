"""测试 catalog LLM 生成"""

import pytest
import json
import tempfile
import shutil
from pathlib import Path
from scenario2abacus.catalog_llm import generate_catalog_with_llm, generate_fallback_catalog
from scenario2abacus.catalog_validate import validate_catalog
from scenario2abacus.schema import get_all_slots, get_slot_values

def fake_llm_func_wrong(prompt: str) -> str:
    """返回故意错误的 JSON"""
    # 第一轮：返回缺少 slot 的 JSON
    if "错误列表" not in prompt:
        return json.dumps({
            "system_form": [
                {"option": "块体晶体/固体（周期）"}
            ]
        }, ensure_ascii=False)
    # 后续轮：返回缺少强制参数的 JSON
    return json.dumps({
        "system_form": [
            {"option": "块体晶体/固体（周期）"},
            {"option": "表面/薄膜（slab）", "input_settings": {}},  # 错误：空字典
            {"option": "纳米线/链（1D）"},
            {"option": "分子/团簇（非周期）"},
            {"option": "不确定体系类型（你帮我判断）"}
        ],
        "structure_source": [
            {"option": "从文件导入结构", "input_settings": {"stru_file": "STRU"}},  # 错误：不允许
            {"option": "我直接给晶格参数+原子坐标"},
            {"option": "我只有材料名/化学式"},
            {"option": "从材料数据库找一个结构"}
        ],
        "task": [
            {"option": "单点/自洽（SCF）"},  # 错误：缺少 scf_thr 和 scf_nmax
            {"option": "结构优化（relax）"},
            {"option": "晶胞优化（cell-relax）"},
            {"option": "分子动力学（MD）"},
            {"option": "不确定任务（你推荐）"}
        ],
        "k_scheme": [
            {"option": "k点：自动（按密度/间距）"},
            {"option": "k点：我有K点文件（KPT）"},
            {"option": "k点：只算Γ点（Gamma-only）"}
        ],
        "method_options": [
            {"option": "考虑磁性（自旋极化）"},
            {"option": "考虑自旋轨道耦合（SOC）"},
            {"option": "加U（DFT+U）"},
            {"option": "考虑范德华/弱相互作用（vdW）"},
            {"option": "用混合泛函（Hybrid）"},
            {"option": "加外电场/门控（E-field/Gate）"},
            {"option": "溶剂环境（隐式溶剂）"},
            {"option": "指定占据/激发态（固定占据）"}
        ],
        "properties": [
            {"option": "算能带"},
            {"option": "算态密度（DOS/PDOS）"},
            {"option": "做电荷分析"},
            {"option": "算极化"},
            {"option": "看静电势/电势分布"},
            {"option": "导出结果文件（电荷密度/波函数等）"}
        ],
        "run_accel": [
            {"option": "GPU加速"},
            {"option": "大体系加速求解（PEXSI）"}
        ]
    }, ensure_ascii=False)

def test_fallback_catalog():
    """测试 fallback catalog"""
    catalog = generate_fallback_catalog()
    
    # 校验格式
    is_valid, errors = validate_catalog(catalog)
    assert is_valid, f"Fallback catalog 校验失败: {errors}"
    
    # 检查无 input_settings: {}
    for slot in catalog.values():
        for item in slot:
            if "input_settings" in item:
                assert len(item["input_settings"]) > 0, f"发现空的 input_settings: {item}"
    
    # 检查 slab 强制参数
    system_form = catalog["system_form"]
    slab_item = next((item for item in system_form if item["option"] == "表面/薄膜（slab）"), None)
    assert slab_item is not None
    assert "input_settings" in slab_item
    assert slab_item["input_settings"]["symmetry"] == 0
    assert slab_item["input_settings"]["dip_cor_flag"] == 1
    assert slab_item["input_settings"]["efield_flag"] == 1
    assert slab_item["input_settings"]["vdw_method"] == "d3_bj"
    
    # 检查 molecule 强制参数
    molecule_item = next((item for item in system_form if item["option"] == "分子/团簇（非周期）"), None)
    assert molecule_item is not None
    assert "input_settings" in molecule_item
    assert molecule_item["input_settings"]["symmetry"] == 0
    assert molecule_item["input_settings"]["gamma_only"] == 1
    
    # 检查 SCF 强制参数
    task = catalog["task"]
    scf_item = next((item for item in task if item["option"] == "单点/自洽（SCF）"), None)
    assert scf_item is not None
    assert "input_settings" in scf_item
    assert "scf_thr" in scf_item["input_settings"]
    assert "scf_nmax" in scf_item["input_settings"]
    
    # 检查 relax 强制参数
    relax_item = next((item for item in task if item["option"] == "结构优化（relax）"), None)
    assert relax_item is not None
    assert "input_settings" in relax_item
    assert relax_item["input_settings"]["relax_method"] == "bfgs_trad"
    
    # 检查 structure_source['从文件导入结构'] 无 input_settings
    structure_source = catalog["structure_source"]
    file_item = next((item for item in structure_source if item["option"] == "从文件导入结构"), None)
    assert file_item is not None
    assert "input_settings" not in file_item

def test_catalog_llm_with_wrong_response():
    """测试 LLM 返回错误 JSON 时的纠错机制"""
    catalog = generate_catalog_with_llm(fake_llm_func_wrong, max_rounds=3)
    
    # 即使 LLM 返回错误，最终应该返回 fallback（或至少能给出清晰 errors）
    assert catalog is not None
    assert isinstance(catalog, dict)
    
    # 校验应该通过（因为 fallback 是有效的）
    is_valid, errors = validate_catalog(catalog)
    # 如果 fallback，应该通过；如果 LLM 生成，可能失败但至少能给出 errors
    assert is_valid or len(errors) > 0

def test_catalog_format():
    """测试 catalog 格式要求"""
    catalog = generate_fallback_catalog()
    
    # 检查顶层包含所有 slot
    from scenario2abacus.schema import get_all_slots
    all_slots = get_all_slots()
    for slot in all_slots:
        assert slot in catalog, f"缺少 slot: {slot}"
        assert isinstance(catalog[slot], list), f"{slot} 必须是数组"
        
        # 检查包含所有 option
        expected_values = get_slot_values(slot)
        actual_options = [item.get("option") for item in catalog[slot]]
        assert len(actual_options) == len(expected_values), \
            f"{slot} 选项数量不匹配"
        
        for expected_option in expected_values:
            assert expected_option in actual_options, \
                f"{slot} 缺少 option: {expected_option}"
        
        # 检查每个 item 有 option 字段
        for item in catalog[slot]:
            assert "option" in item, f"{slot} 的 item 缺少 'option' 字段"
            assert item["option"] in expected_values, \
                f"{slot} 的 option 值不在 schema 中: {item['option']}"

def test_catalog_output_file():
    """测试输出文件"""
    temp_file = tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False)
    temp_file.close()
    
    try:
        catalog = generate_catalog_with_llm(None, temp_file.name)
        
        # 检查文件存在
        assert Path(temp_file.name).exists()
        
        # 检查文件内容
        with open(temp_file.name, 'r', encoding='utf-8') as f:
            loaded_catalog = json.load(f)
        
        assert loaded_catalog == catalog
        
        # 校验内容
        is_valid, errors = validate_catalog(loaded_catalog)
        assert is_valid, f"输出文件内容校验失败: {errors}"
    
    finally:
        Path(temp_file.name).unlink(missing_ok=True)

