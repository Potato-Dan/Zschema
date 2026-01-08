"""Catalog 校验器"""

from typing import Dict, Any, List, Tuple
from .schema import SCHEMA, get_slot_values, get_all_slots
from .catalog_schema import is_allowed_key

def validate_catalog(catalog: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """
    校验 catalog 是否符合格式和语义约束
    
    Returns:
        (is_valid, errors)
    """
    errors = []
    
    # A. 格式约束
    all_slots = get_all_slots()
    
    # 1. 顶层必须包含所有 slot
    for slot in all_slots:
        if slot not in catalog:
            errors.append(f"缺少顶层 slot: {slot}")
    
    # 2. 每个 slot 必须是数组
    for slot in all_slots:
        if slot not in catalog:
            continue
        if not isinstance(catalog[slot], list):
            errors.append(f"{slot} 必须是数组，实际类型: {type(catalog[slot])}")
            continue
        
        # 3. 每个 slot 的数组必须包含该 slot 的全部 option（按 schema 顺序）
        expected_values = get_slot_values(slot)
        actual_options = [item.get("option") for item in catalog[slot] if isinstance(item, dict)]
        
        # 检查数量
        if len(catalog[slot]) != len(expected_values):
            errors.append(f"{slot} 数组长度不匹配：期望 {len(expected_values)}，实际 {len(catalog[slot])}")
        
        # 检查每个 option 是否存在
        for expected_option in expected_values:
            if expected_option not in actual_options:
                errors.append(f"{slot} 缺少 option: {expected_option}")
        
        # 4. 检查每个 item 的格式
        for i, item in enumerate(catalog[slot]):
            if not isinstance(item, dict):
                errors.append(f"{slot}[{i}] 必须是对象")
                continue
            
            # 必须有 "option" 字段
            if "option" not in item:
                errors.append(f"{slot}[{i}] 缺少 'option' 字段")
                continue
            
            # option 值必须精确等于 schema 枚举
            option_value = item["option"]
            if option_value not in expected_values:
                errors.append(f"{slot}[{i}] option 值不在 schema 中: {option_value}")
            
            # 检查 input_settings
            if "input_settings" in item:
                input_settings = item["input_settings"]
                
                # 不允许空字典
                if not isinstance(input_settings, dict):
                    errors.append(f"{slot}[{i}] input_settings 必须是字典")
                elif len(input_settings) == 0:
                    errors.append(f"{slot}[{i}] input_settings 不允许为空字典 {{}}")
                else:
                    # 检查 key 是否在白名单中
                    for key in input_settings.keys():
                        if not is_allowed_key(key):
                            errors.append(f"{slot}[{i}] input_settings 包含不允许的 key: {key}")
                    
                    # 检查值类型（只允许简单标量/数组，不允许嵌套对象）
                    for key, value in input_settings.items():
                        if isinstance(value, dict):
                            errors.append(f"{slot}[{i}] input_settings.{key} 不允许嵌套对象")
    
    # B. 语义约束
    structure_source = catalog.get("structure_source", [])
    for item in structure_source:
        if not isinstance(item, dict):
            continue
        option = item.get("option")
        if option == "从文件导入结构":
            if "input_settings" in item:
                errors.append(f"structure_source['从文件导入结构'] 不允许出现 input_settings")
    
    system_form = catalog.get("system_form", [])
    for item in system_form:
        if not isinstance(item, dict):
            continue
        option = item.get("option")
        input_settings = item.get("input_settings", {})
        
        if option == "表面/薄膜（slab）":
            required_keys = ["symmetry", "dip_cor_flag", "efield_flag", "vdw_method"]
            for key in required_keys:
                if key not in input_settings:
                    errors.append(f"system_form['表面/薄膜（slab）'] 必须包含 input_settings.{key}")
            if input_settings.get("symmetry") != 0:
                errors.append(f"system_form['表面/薄膜（slab）'] input_settings.symmetry 必须为 0")
            if input_settings.get("dip_cor_flag") != 1:
                errors.append(f"system_form['表面/薄膜（slab）'] input_settings.dip_cor_flag 必须为 1")
            if input_settings.get("efield_flag") != 1:
                errors.append(f"system_form['表面/薄膜（slab）'] input_settings.efield_flag 必须为 1")
            if input_settings.get("vdw_method") != "d3_bj":
                errors.append(f"system_form['表面/薄膜（slab）'] input_settings.vdw_method 必须为 'd3_bj'")
        
        elif option == "分子/团簇（非周期）":
            required_keys = ["symmetry", "gamma_only"]
            for key in required_keys:
                if key not in input_settings:
                    errors.append(f"system_form['分子/团簇（非周期）'] 必须包含 input_settings.{key}")
            if input_settings.get("symmetry") != 0:
                errors.append(f"system_form['分子/团簇（非周期）'] input_settings.symmetry 必须为 0")
            if input_settings.get("gamma_only") != 1:
                errors.append(f"system_form['分子/团簇（非周期）'] input_settings.gamma_only 必须为 1")
    
    task = catalog.get("task", [])
    for item in task:
        if not isinstance(item, dict):
            continue
        option = item.get("option")
        input_settings = item.get("input_settings", {})
        
        if option == "单点/自洽（SCF）":
            if "scf_thr" not in input_settings:
                errors.append(f"task['单点/自洽（SCF）'] 必须包含 input_settings.scf_thr")
            if "scf_nmax" not in input_settings:
                errors.append(f"task['单点/自洽（SCF）'] 必须包含 input_settings.scf_nmax")
        
        elif option in ["结构优化（relax）", "晶胞优化（cell-relax）"]:
            if "relax_method" not in input_settings:
                errors.append(f"task['{option}'] 必须包含 input_settings.relax_method")
            if input_settings.get("relax_method") != "bfgs_trad":
                errors.append(f"task['{option}'] input_settings.relax_method 必须为 'bfgs_trad'")
    
    # 检查 note 是否包含无效信息
    for slot in all_slots:
        if slot not in catalog:
            continue
        for item in catalog[slot]:
            if not isinstance(item, dict):
                continue
            note = item.get("note", "")
            if note and "ABACUS 默认读取名为 STRU 的文件" in note:
                errors.append(f"{slot}[{item.get('option')}] note 包含无效的默认信息")
    
    is_valid = len(errors) == 0
    return is_valid, errors

