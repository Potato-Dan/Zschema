"""LLM 选择器：只允许从候选中选；必须输出严格 JSON"""

import json
from typing import Dict, List, Optional, Any

def build_llm_prompt(text: str, candidates: Dict[str, List[str]]) -> str:
    """
    构建 LLM prompt，要求从候选中选择
    
    Args:
        text: 用户输入的自然语言文本
        candidates: {slot: [候选值列表]}
    
    Returns:
        prompt 字符串
    """
    prompt = f"""你是一个材料计算专家。用户输入了一段自然语言描述：

"{text}"

请从以下候选值中为每个 slot 选择最合适的值。注意：
1. single 类型的 slot 只能选一个值（或 null）
2. multi 类型的 slot 可以选多个值（数组）
3. 必须严格从候选列表中选择，不能自己创造值
4. 如果无法确定，single 类型返回 null，multi 类型返回空数组 []
5. 必须输出有效的 JSON 格式

候选值：
"""
    for slot, cand_list in candidates.items():
        prompt += f"\n{slot} (候选): {json.dumps(cand_list, ensure_ascii=False)}\n"
    
    prompt += """
请输出 JSON 格式，包含以下字段：
{
  "system_form": null 或 "候选值之一",
  "structure_source": null 或 "候选值之一",
  "task": null 或 "候选值之一",
  "k_scheme": null 或 "候选值之一",
  "method_options": ["候选值1", "候选值2", ...],
  "properties": ["候选值1", "候选值2", ...],
  "run_accel": ["候选值1", "候选值2", ...],
  "evidence": {
    "system_form": "从原文中截取的短片段（如果有）",
    "structure_source": "从原文中截取的短片段（如果有）",
    ...
  }
}

只输出 JSON，不要其他文字。
"""
    return prompt

def parse_llm_response(response: str, candidates: Dict[str, List[str]]) -> Optional[Dict[str, Any]]:
    """
    解析 LLM 响应，验证是否在候选中
    
    Args:
        response: LLM 返回的文本
        candidates: 候选值字典
    
    Returns:
        解析后的 valuelist 字典，如果解析失败返回 None
    """
    try:
        # 尝试提取 JSON（可能 LLM 返回了其他文字）
        response = response.strip()
        # 查找第一个 { 和最后一个 }
        start = response.find('{')
        end = response.rfind('}') + 1
        if start == -1 or end == 0:
            return None
        
        json_str = response[start:end]
        data = json.loads(json_str)
        
        # 验证并过滤：确保所有值都在候选中
        result = {}
        for slot, cand_list in candidates.items():
            if slot not in data:
                continue
            
            value = data[slot]
            if value is None:
                result[slot] = None
            elif isinstance(value, list):
                # multi 类型：过滤不在候选中的值
                result[slot] = [v for v in value if v in cand_list]
            else:
                # single 类型：验证是否在候选中
                if value in cand_list:
                    result[slot] = value
                else:
                    result[slot] = None
        
        # 添加 evidence（如果有）
        if "evidence" in data:
            result["evidence"] = data["evidence"]
        else:
            result["evidence"] = {}
        
        return result
    except (json.JSONDecodeError, KeyError, TypeError) as e:
        return None

def llm_select(text: str, candidates: Dict[str, List[str]], llm_func=None) -> Optional[Dict[str, Any]]:
    """
    调用 LLM 进行选择
    
    Args:
        text: 用户输入文本
        candidates: 候选值字典
        llm_func: LLM 调用函数，签名：llm_func(prompt: str) -> str
    
    Returns:
        valuelist 字典，如果 LLM 不可用或失败返回 None
    """
    if llm_func is None:
        return None
    
    prompt = build_llm_prompt(text, candidates)
    try:
        response = llm_func(prompt)
        return parse_llm_response(response, candidates)
    except Exception as e:
        return None

