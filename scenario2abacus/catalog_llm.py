"""Catalog LLM 生成器"""

import json
import sys
import io
from typing import Dict, Any, Optional, List
from pathlib import Path

from .schema import SCHEMA, get_slot_values, get_all_slots
from .catalog_validate import validate_catalog
from .catalog_schema import ALLOWED_INPUT_SETTINGS_KEYS

# 设置 Windows 控制台编码
if sys.platform == 'win32':
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')
    except AttributeError:
        pass

def build_catalog_prompt(
    schema: Dict[str, Any],
    existing_catalog: Optional[Dict[str, Any]] = None,
    errors: Optional[List[str]] = None
) -> str:
    """
    构建 catalog 生成的 LLM prompt
    
    Args:
        schema: SCHEMA 字典
        existing_catalog: 已有的 catalog（用于纠错）
        errors: 错误列表（用于纠错）
    
    Returns:
        prompt 字符串
    """
    if errors:
        # 纠错模式
        prompt = """你之前生成的 catalog 有错误，请根据以下错误列表逐条修正：

错误列表：
"""
        for i, error in enumerate(errors, 1):
            prompt += f"{i}. {error}\n"
        
        prompt += f"""

请修正以下 catalog（只输出修正后的完整 JSON，不要其他文字）：\n"""
        prompt += json.dumps(existing_catalog, ensure_ascii=False, indent=2)
        prompt += "\n\n修正要求：\n"
    else:
        # 首次生成模式
        prompt = """你是一个 ABACUS 计算软件专家。请生成一个 value catalog JSON 文件，描述每个 value 选项对应的 INPUT 参数补丁和说明。

要求：
1. 只能输出 JSON，不要额外文本
2. 顶层必须包含所有 slot（按以下顺序）
3. 每个 slot 的数组必须包含该 slot 的全部 option（按 schema 顺序）
4. 每个 item 必须有 "option" 字段，option 值必须精确等于 schema 枚举
5. 若某个 option 没有任何需要写入 INPUT 的参数补丁，则 item 不允许出现 "input_settings" 字段（绝对禁止 input_settings: {}）
6. input_settings 必须是 "ABACUS INPUT 参数键 -> 值" 的字典（只允许简单标量/数组，不允许嵌套对象）
7. note 字段可选，但不要写"ABACUS 默认读取名为 STRU 的文件"这类无效信息。note 要么说明约束/风险，要么说明需要用户补充的内容

Schema（每个 slot 的 option 列表）：
"""
    
    # 添加 schema 信息
    for slot in get_all_slots():
        values = get_slot_values(slot)
        prompt += f"\n{slot}: {json.dumps(values, ensure_ascii=False)}\n"
    
    if not errors:
        prompt += """
特殊约束（必须遵守）：
1. structure_source['从文件导入结构'] 不允许出现 input_settings
2. system_form['表面/薄膜（slab）'] 的 input_settings 必须至少包含：
   - symmetry: 0
   - dip_cor_flag: 1
   - efield_flag: 1
   - vdw_method: "d3_bj"
3. system_form['分子/团簇（非周期）'] 的 input_settings 必须至少包含：
   - symmetry: 0
   - gamma_only: 1
4. task['单点/自洽（SCF）'] 的 input_settings 必须至少包含：
   - scf_thr: 1e-7
   - scf_nmax: 100
5. task['结构优化（relax）'] 和 task['晶胞优化（cell-relax）'] 的 input_settings 必须至少包含：
   - relax_method: "bfgs_trad"

允许的 input_settings key（部分）：
"""
        prompt += ", ".join(sorted(list(ALLOWED_INPUT_SETTINGS_KEYS))[:20]) + ", ...\n"
        prompt += "\n（支持 out_* 前缀的键）\n"
    
    prompt += """
请输出完整的 JSON，格式如下：
{
  "system_form": [
    {"option": "...", "input_settings": {...}, "note": "..."},
    {"option": "..."}   # 没有参数补丁时，不要写 input_settings
  ],
  ...
}

只输出 JSON，不要其他文字。
"""
    
    return prompt

def generate_fallback_catalog() -> Dict[str, Any]:
    """
    生成最小可用的 fallback catalog（无 LLM 时使用）
    
    Returns:
        catalog 字典
    """
    catalog = {}
    
    for slot in get_all_slots():
        values = get_slot_values(slot)
        catalog[slot] = []
        
        for option in values:
            item = {"option": option}
            
            # 根据语义约束添加 input_settings
            if slot == "system_form":
                if option == "表面/薄膜（slab）":
                    item["input_settings"] = {
                        "symmetry": 0,
                        "dip_cor_flag": 1,
                        "efield_flag": 1,
                        "vdw_method": "d3_bj"
                    }
                elif option == "分子/团簇（非周期）":
                    item["input_settings"] = {
                        "symmetry": 0,
                        "gamma_only": 1
                    }
            
            elif slot == "task":
                if option == "单点/自洽（SCF）":
                    item["input_settings"] = {
                        "scf_thr": 1e-7,
                        "scf_nmax": 100
                    }
                elif option in ["结构优化（relax）", "晶胞优化（cell-relax）"]:
                    item["input_settings"] = {
                        "relax_method": "bfgs_trad"
                    }
            
            elif slot == "structure_source":
                if option == "从文件导入结构":
                    # 不允许出现 input_settings
                    pass
            
            catalog[slot].append(item)
    
    return catalog

def generate_catalog_with_llm(
    llm_func,
    out_path: Optional[str] = None,
    max_rounds: int = 3
) -> Dict[str, Any]:
    """
    使用 LLM 生成 catalog，带自动纠错
    
    Args:
        llm_func: LLM 调用函数，签名：llm_func(prompt: str) -> str
        out_path: 输出文件路径（可选）
        max_rounds: 最大纠错轮数
    
    Returns:
        catalog 字典
    """
    if llm_func is None:
        catalog = generate_fallback_catalog()
        if out_path:
            Path(out_path).write_text(
                json.dumps(catalog, ensure_ascii=False, indent=2),
                encoding='utf-8'
            )
        return catalog
    
    catalog = None
    errors = None
    
    for round_num in range(max_rounds):
        prompt = build_catalog_prompt(SCHEMA, catalog, errors)
        
        try:
            response = llm_func(prompt)
            
            # 提取 JSON
            response = response.strip()
            start = response.find('{')
            end = response.rfind('}') + 1
            if start == -1 or end == 0:
                errors = [f"第 {round_num + 1} 轮：无法找到 JSON"]
                continue
            
            json_str = response[start:end]
            catalog = json.loads(json_str)
            
            # 校验
            is_valid, errors = validate_catalog(catalog)
            if is_valid:
                if out_path:
                    Path(out_path).write_text(
                        json.dumps(catalog, ensure_ascii=False, indent=2),
                        encoding='utf-8'
                    )
                return catalog
            
            # 如果还有轮数，继续纠错
            if round_num < max_rounds - 1:
                print(f"第 {round_num + 1} 轮校验失败，进行纠错...", file=sys.stderr)
        
        except json.JSONDecodeError as e:
            errors = [f"第 {round_num + 1} 轮：JSON 解析失败: {e}"]
        except Exception as e:
            errors = [f"第 {round_num + 1} 轮：发生错误: {e}"]
    
    # 如果所有轮数都失败，返回 fallback
    print(f"LLM 生成失败，使用 fallback catalog", file=sys.stderr)
    catalog = generate_fallback_catalog()
    if out_path:
        Path(out_path).write_text(
            json.dumps(catalog, ensure_ascii=False, indent=2),
            encoding='utf-8'
        )
    return catalog

def main():
    """命令行入口"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="生成 value catalog JSON 文件"
    )
    parser.add_argument(
        "--out",
        type=str,
        default="value_catalog.json",
        help="输出文件路径（默认: value_catalog.json）"
    )
    parser.add_argument(
        "--no-llm",
        action="store_true",
        help="不使用 LLM，使用 fallback catalog"
    )
    
    args = parser.parse_args()
    
    llm_func = None if args.no_llm else None  # 需要用户自己接入 LLM
    
    try:
        catalog = generate_catalog_with_llm(llm_func, args.out)
        print(f"成功生成 catalog: {args.out}")
        print(f"包含 {len(catalog)} 个 slot")
        return 0
    except Exception as e:
        print(f"错误: {e}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())

