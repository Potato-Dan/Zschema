"""无 LLM 时的启发式选择（基于关键词 + 默认值）"""

from typing import Dict, List, Optional
from .schema import get_slot_type, get_slot_values
from .recall import recall_candidates

def heuristic_select(text: str, candidates: Dict[str, List[str]]) -> Dict[str, any]:
    """
    启发式选择：基于关键词匹配选择值
    
    Args:
        text: 输入文本
        candidates: {slot: [候选值列表]}
    
    Returns:
        valuelist 字典
    """
    result = {}
    text_lower = text.lower()
    
    for slot, cand_list in candidates.items():
        slot_type = get_slot_type(slot)
        
        if slot_type == "single":
            # 选择第一个候选（通常是最相关的）
            if cand_list:
                result[slot] = cand_list[0]
            else:
                # 默认值
                all_values = get_slot_values(slot)
                result[slot] = all_values[0] if all_values else None
        else:  # multi
            # 选择所有匹配的候选
            selected = []
            for value in cand_list:
                # 简单关键词匹配
                keywords = _get_value_keywords(slot, value)
                if any(kw.lower() in text_lower or kw in text for kw in keywords):
                    selected.append(value)
            result[slot] = selected if selected else []
    
    return result

def _get_value_keywords(slot: str, value: str) -> List[str]:
    """获取某个 value 的关键词（简化版）"""
    from .recall import KEYWORD_MAP
    return KEYWORD_MAP.get(slot, {}).get(value, [value])

