"""校验 single/multi 规则 + 冲突检测（SOC x relax等）+ key 校验"""

import json
from pathlib import Path
from typing import Dict, Any, List, Tuple, Set

from .schema import get_slot_type

def validate_valuelist(valuelist: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """
    校验 valuelist 是否符合规则
    
    Returns:
        (is_valid, warnings)
    """
    warnings = []
    
    # 检查 single 类型只能有一个值
    for slot, value in valuelist.items():
        if slot == "evidence":
            continue
        
        slot_type = get_slot_type(slot)
        if slot_type == "single":
            if isinstance(value, list):
                warnings.append(f"{slot} 是 single 类型，但提供了列表")
            elif value is not None and not isinstance(value, str):
                warnings.append(f"{slot} 的值类型不正确")
        else:  # multi
            if not isinstance(value, list):
                warnings.append(f"{slot} 是 multi 类型，但提供了非列表值")
    
    # 冲突检测：SOC + relax/cell-relax/MD
    method_options = valuelist.get("method_options", [])
    task = valuelist.get("task")
    
    has_soc = "考虑自旋轨道耦合（SOC）" in method_options
    conflict_tasks = ["结构优化（relax）", "晶胞优化（cell-relax）", "分子动力学（MD）"]
    
    if has_soc and task in conflict_tasks:
        warnings.append(
            f"冲突：SOC（自旋轨道耦合）与 {task} 的组合。"
            f"SOC 下无法计算力/应力，需要用户确认或改为单点计算（SCF）。"
        )
    
    is_valid = len(warnings) == 0
    return is_valid, warnings

def generate_coupling_notes(valuelist: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    生成耦合解释 note_items（用于 plan.json）
    
    Args:
        valuelist: 值列表
    
    Returns:
        note_items 列表
    """
    notes = []
    
    # Gamma-only 与 算能带 的冲突
    k_scheme = valuelist.get("k_scheme")
    properties = valuelist.get("properties", [])
    
    if k_scheme == "k点：只算Γ点（Gamma-only）" and "算能带" in properties:
        notes.append({
            "id": "gamma_only_conflict_with_band",
            "type": "conflict",
            "message": "Gamma-only 与能带计算冲突：Gamma-only 只有 Γ 点，无法提供线性 k 路径，需要切换到 Line(KLINES) 模式",
            "because": ["Gamma-only 只有 Γ 点，无法提供线性 k 路径"]
        })
    
    # SOC 与 relax/cell-relax/MD 的冲突
    method_options = valuelist.get("method_options", [])
    task = valuelist.get("task")
    
    if "考虑自旋轨道耦合（SOC）" in method_options and task in ["结构优化（relax）", "晶胞优化（cell-relax）", "分子动力学（MD）"]:
        notes.append({
            "id": "validate_soc_conflict_with_force",
            "type": "conflict",
            "message": "SOC 与结构优化/MD 组合可能导致力/应力处理受限，需要用户确认",
            "because": ["SOC 下无法计算力/应力，无法进行结构优化或 MD"],
            "adds_keys": ["lspinorb"]
        })
    
    return notes

def load_catalog() -> Dict[str, List[str]]:
    """
    加载 ABACUS catalog（INPUT/STRU/KPT keys）
    
    Returns:
        {"input_keys": [...], "stru_keys": [...], "kpt_keys": [...]}
    """
    catalog_dir = Path(__file__).parent / "catalog"
    catalog = {}
    
    # 加载 INPUT keys
    input_keys_file = catalog_dir / "input_keys.json"
    if input_keys_file.exists():
        catalog["input_keys"] = json.loads(input_keys_file.read_text(encoding='utf-8'))
    else:
        catalog["input_keys"] = []
    
    # 加载 STRU keys
    stru_keys_file = catalog_dir / "stru_keys.json"
    if stru_keys_file.exists():
        catalog["stru_keys"] = json.loads(stru_keys_file.read_text(encoding='utf-8'))
    else:
        catalog["stru_keys"] = []
    
    # 加载 KPT catalog（可能是字典格式）
    kpt_keys_file = catalog_dir / "kpt_keys.json"
    if kpt_keys_file.exists():
        kpt_data = json.loads(kpt_keys_file.read_text(encoding='utf-8'))
        if isinstance(kpt_data, dict) and "keys" in kpt_data:
            catalog["kpt_keys"] = kpt_data["keys"]
        elif isinstance(kpt_data, list):
            catalog["kpt_keys"] = kpt_data
        else:
            catalog["kpt_keys"] = []
    else:
        catalog["kpt_keys"] = []
    
    return catalog

def validate_mapping_keys(mapping_kb: Dict[str, Any], raise_on_error: bool = True) -> Tuple[bool, List[str]]:
    """
    校验 mapping_kb 中出现的所有 key 都在 catalog 里
    
    只校验 input/stru 的 *_keys，不校验 kpt.spec（这是内部元信息，不是 ABACUS key）
    
    Args:
        mapping_kb: mapping_kb 字典
        raise_on_error: 如果发现未知 key，是否抛出异常（默认 True）
    
    Returns:
        (is_valid, errors) - errors 是未知 key 的列表
    """
    catalog = load_catalog()
    input_keys_set = set(catalog.get("input_keys", []))
    stru_keys_set = set(catalog.get("stru_keys", []))
    
    errors = []
    unknown_keys = set()
    
    # 遍历所有 slot 和 value
    for slot, slot_values in mapping_kb.items():
        for value_name, effect in slot_values.items():
            # 检查 input keys
            input_req_keys = effect.get("input", {}).get("required_keys", [])
            input_rec_keys = effect.get("input", {}).get("recommended_keys", [])
            input_cond_keys = []
            for cond in effect.get("input", {}).get("conditional_keys", []):
                input_cond_keys.extend(cond.get("add_keys", []))
            
            all_input_keys = set(input_req_keys + input_rec_keys + input_cond_keys)
            for key in all_input_keys:
                if key not in input_keys_set:
                    unknown_keys.add(key)
                    errors.append(f"mapping_kb[{slot}][{value_name}].input: 未知 key '{key}' 不在 input_keys.json 中")
            
            # 检查 stru keys（如果开始使用）
            stru_req_keys = effect.get("stru", {}).get("required_keys", [])
            stru_rec_keys = effect.get("stru", {}).get("recommended_keys", [])
            all_stru_keys = set(stru_req_keys + stru_rec_keys)
            for key in all_stru_keys:
                if key not in stru_keys_set and key != "need_file":  # need_file 是内部字段
                    unknown_keys.add(key)
                    errors.append(f"mapping_kb[{slot}][{value_name}].stru: 未知 key '{key}' 不在 stru_keys.json 中")
            
            # 不校验 kpt.spec（这是内部元信息，不是 ABACUS key）
    
    is_valid = len(errors) == 0
    
    if not is_valid and raise_on_error:
        raise ValueError(f"发现 {len(unknown_keys)} 个未知 key: {sorted(unknown_keys)}\n错误详情:\n" + "\n".join(errors[:10]))
    
    return is_valid, errors

