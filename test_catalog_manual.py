"""手动测试 catalog 功能"""

import json
from scenario2abacus.catalog_llm import generate_fallback_catalog, generate_catalog_with_llm
from scenario2abacus.catalog_validate import validate_catalog

def test_fallback():
    """测试 fallback catalog"""
    print("测试 fallback catalog...")
    catalog = generate_fallback_catalog()
    
    # 校验格式
    is_valid, errors = validate_catalog(catalog)
    if not is_valid:
        print(f"  [FAIL] 校验失败: {errors}")
        return False
    
    print("  [OK] 格式校验通过")
    
    # 检查无 input_settings: {}
    has_empty = False
    for slot_name, slot_items in catalog.items():
        for item in slot_items:
            if "input_settings" in item and len(item["input_settings"]) == 0:
                print(f"  [FAIL] 发现空的 input_settings: {slot_name}[{item.get('option')}]")
                has_empty = True
    if not has_empty:
        print("  [OK] 无空的 input_settings")
    
    # 检查 slab 强制参数
    system_form = catalog["system_form"]
    slab_item = next((item for item in system_form if item["option"] == "表面/薄膜（slab）"), None)
    if slab_item and "input_settings" in slab_item:
        settings = slab_item["input_settings"]
        if (settings.get("symmetry") == 0 and 
            settings.get("dip_cor_flag") == 1 and
            settings.get("efield_flag") == 1 and
            settings.get("vdw_method") == "d3_bj"):
            print("  [OK] slab 强制参数正确")
        else:
            print(f"  [FAIL] slab 强制参数不正确: {settings}")
            return False
    else:
        print("  [FAIL] slab 缺少 input_settings")
        return False
    
    # 检查 molecule 强制参数
    molecule_item = next((item for item in system_form if item["option"] == "分子/团簇（非周期）"), None)
    if molecule_item and "input_settings" in molecule_item:
        settings = molecule_item["input_settings"]
        if settings.get("symmetry") == 0 and settings.get("gamma_only") == 1:
            print("  [OK] molecule 强制参数正确")
        else:
            print(f"  [FAIL] molecule 强制参数不正确: {settings}")
            return False
    else:
        print("  [FAIL] molecule 缺少 input_settings")
        return False
    
    # 检查 SCF 强制参数
    task = catalog["task"]
    scf_item = next((item for item in task if item["option"] == "单点/自洽（SCF）"), None)
    if scf_item and "input_settings" in scf_item:
        settings = scf_item["input_settings"]
        if "scf_thr" in settings and "scf_nmax" in settings:
            print("  [OK] SCF 强制参数存在")
        else:
            print(f"  [FAIL] SCF 强制参数不完整: {settings}")
            return False
    else:
        print("  [FAIL] SCF 缺少 input_settings")
        return False
    
    # 检查 relax 强制参数
    relax_item = next((item for item in task if item["option"] == "结构优化（relax）"), None)
    if relax_item and "input_settings" in relax_item:
        if relax_item["input_settings"].get("relax_method") == "bfgs_trad":
            print("  [OK] relax 强制参数正确")
        else:
            print(f"  [FAIL] relax 强制参数不正确: {relax_item['input_settings']}")
            return False
    else:
        print("  [FAIL] relax 缺少 input_settings")
        return False
    
    # 检查 structure_source['从文件导入结构'] 无 input_settings
    structure_source = catalog["structure_source"]
    file_item = next((item for item in structure_source if item["option"] == "从文件导入结构"), None)
    if file_item and "input_settings" not in file_item:
        print("  [OK] structure_source['从文件导入结构'] 无 input_settings")
    else:
        print("  [FAIL] structure_source['从文件导入结构'] 不应该有 input_settings")
        return False
    
    return True

def test_validate():
    """测试校验器"""
    print("\n测试校验器...")
    
    # 测试缺少 slot
    catalog1 = {"system_form": []}
    is_valid, errors = validate_catalog(catalog1)
    if not is_valid and len(errors) > 0:
        print("  [OK] 正确检测到缺少 slot")
    else:
        print("  [FAIL] 未检测到缺少 slot")
        return False
    
    # 测试空的 input_settings
    catalog2 = generate_fallback_catalog()
    catalog2["system_form"][0]["input_settings"] = {}
    is_valid, errors = validate_catalog(catalog2)
    if not is_valid and any("不允许为空字典" in e for e in errors):
        print("  [OK] 正确检测到空的 input_settings")
    else:
        print("  [FAIL] 未检测到空的 input_settings")
        return False
    
    return True

if __name__ == "__main__":
    print("=" * 60)
    print("Catalog 功能测试")
    print("=" * 60)
    
    results = []
    results.append(test_fallback())
    results.append(test_validate())
    
    print("\n" + "=" * 60)
    if all(results):
        print("所有测试通过！")
    else:
        print("部分测试失败")
    print("=" * 60)

