"""Slot 和 value 枚举定义"""

SCHEMA = {
    "system_form": {
        "type": "single",
        "values": [
            "块体晶体/固体（周期）",
            "表面/薄膜（slab）",
            "纳米线/链（1D）",
            "分子/团簇（非周期）",
            "不确定体系类型（你帮我判断）"
        ]
    },
    "structure_source": {
        "type": "single",
        "values": [
            "从文件导入结构",
            "我直接给晶格参数+原子坐标",
            "我只有材料名/化学式",
            "从材料数据库找一个结构"
        ]
    },
    "task": {
        "type": "single",
        "values": [
            "单点/自洽（SCF）",
            "结构优化（relax）",
            "晶胞优化（cell-relax）",
            "分子动力学（MD）",
            "不确定任务（你推荐）"
        ]
    },
    "k_scheme": {
        "type": "single",
        "values": [
            "k点：自动（按密度/间距）",
            "k点：我有K点文件（KPT）",
            "k点：只算Γ点（Gamma-only）"
        ]
    },
    "method_options": {
        "type": "multi",
        "values": [
            "考虑磁性（自旋极化）",
            "考虑自旋轨道耦合（SOC）",
            "加U（DFT+U）",
            "考虑范德华/弱相互作用（vdW）",
            "用混合泛函（Hybrid）",
            "加外电场/门控（E-field/Gate）",
            "溶剂环境（隐式溶剂）",
            "指定占据/激发态（固定占据）"
        ]
    },
    "properties": {
        "type": "multi",
        "values": [
            "算能带",
            "算态密度（DOS/PDOS）",
            "做电荷分析",
            "算极化",
            "看静电势/电势分布",
            "导出结果文件（电荷密度/波函数等）"
        ]
    },
    "run_accel": {
        "type": "multi",
        "values": [
            "GPU加速",
            "大体系加速求解（PEXSI）"
        ]
    }
}

def get_slot_type(slot: str) -> str:
    """获取 slot 类型：single 或 multi"""
    return SCHEMA[slot]["type"]

def get_slot_values(slot: str) -> list:
    """获取 slot 的所有可能值"""
    return SCHEMA[slot]["values"]

def get_all_slots() -> list:
    """获取所有 slot 名称"""
    return list(SCHEMA.keys())

