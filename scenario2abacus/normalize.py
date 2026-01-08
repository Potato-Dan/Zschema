"""归一化：确保输出一定是 schema 中的标准 value"""

from typing import Dict, Any, Optional
from .schema import SCHEMA, get_slot_type, get_slot_values

def normalize_valuelist(valuelist: Dict[str, Any]) -> Dict[str, Any]:
    """
    归一化 valuelist，确保所有值都在 schema 枚举中
    
    Args:
        valuelist: 原始 valuelist
    
    Returns:
        归一化后的 valuelist
    """
    normalized = {}
    
    for slot, value in valuelist.items():
        if slot == "evidence":
            normalized[slot] = value
            continue
        
        if slot not in SCHEMA:
            continue
        
        slot_type = get_slot_type(slot)
        valid_values = get_slot_values(slot)
        
        if slot_type == "single":
            if value is None:
                normalized[slot] = None
            elif value in valid_values:
                normalized[slot] = value
            else:
                # 不在枚举中，设为 None
                normalized[slot] = None
        else:  # multi
            if not isinstance(value, list):
                normalized[slot] = []
            else:
                # 过滤掉不在枚举中的值
                normalized[slot] = [v for v in value if v in valid_values]
    
    return normalized

