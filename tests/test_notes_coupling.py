"""测试 plan.json 的 notes 耦合解释功能"""

import pytest
from scenario2abacus.planner import plan_from_valuelist


def test_gamma_only_with_band_conflict_note():
    """测试：Gamma-only 与算能带 的冲突 note"""
    valuelist = {
        "system_form": "块体晶体/固体（周期）",
        "task": "单点/自洽（SCF）",
        "properties": ["算能带"],
        "k_scheme": "k点：只算Γ点（Gamma-only）",
        "method_options": [],
        "structure_source": "我直接给晶格参数+原子坐标"
    }
    
    plan = plan_from_valuelist(valuelist, has_ground_state_density=False)
    
    # 断言 plan["notes"] 存在
    assert "notes" in plan, "plan 应该包含 notes 字段"
    
    notes = plan["notes"]
    assert isinstance(notes, list), "notes 应该是列表"
    
    # 查找 conflict 类型的 note
    conflict_notes = [n for n in notes if n.get("type") == "conflict"]
    assert len(conflict_notes) > 0, "应该包含 conflict 类型的 note"
    
    # 检查是否有 Gamma-only 与 band 的冲突
    gamma_conflict = None
    for note in conflict_notes:
        if "gamma_only_conflict_with_band" in note.get("id", ""):
            gamma_conflict = note
            break
    
    assert gamma_conflict is not None, "应该包含 gamma_only_conflict_with_band 的 note"
    assert "KLINES" in gamma_conflict.get("message", "") or "线性" in gamma_conflict.get("message", ""), \
        f"message 应该提到 KLINES 或线性路径: {gamma_conflict.get('message')}"


def test_slab_coupling_notes():
    """测试：slab 的耦合解释 note"""
    valuelist = {
        "system_form": "表面/薄膜（slab）",
        "task": "单点/自洽（SCF）",
        "properties": [],
        "k_scheme": "k点：自动（按密度/间距）",
        "method_options": [],
        "structure_source": "我直接给晶格参数+原子坐标"
    }
    
    plan = plan_from_valuelist(valuelist, has_ground_state_density=False)
    
    notes = plan.get("notes", [])
    
    # 查找 slab 相关的 coupling/tip note
    slab_notes = [n for n in notes if "slab" in n.get("id", "").lower() or "slab" in n.get("message", "").lower()]
    
    assert len(slab_notes) > 0, "应该包含 slab 相关的耦合解释 note"
    
    # 检查 adds_keys 只包含 key 字符串（没有 value）
    for note in slab_notes:
        adds_keys = note.get("adds_keys", [])
        if adds_keys:
            for key in adds_keys:
                assert isinstance(key, str), f"adds_keys 中的元素应该是字符串: {key}"
                # 确保不是 key->value 格式
                assert ":" not in key or key.count(":") == 0, f"adds_keys 不应该包含值: {key}"


def test_notes_deduplication_and_sorting():
    """测试：notes 去重与排序规则"""
    valuelist = {
        "system_form": "表面/薄膜（slab）",
        "task": "结构优化（relax）",
        "properties": ["算能带"],
        "k_scheme": "k点：只算Γ点（Gamma-only）",
        "method_options": ["考虑自旋轨道耦合（SOC）"],
        "structure_source": "我直接给晶格参数+原子坐标"
    }
    
    plan = plan_from_valuelist(valuelist, has_ground_state_density=False)
    
    notes = plan.get("notes", [])
    
    # 检查去重：按 id 去重
    seen_ids = set()
    for note in notes:
        note_id = note.get("id")
        if note_id:
            assert note_id not in seen_ids, f"notes 应该去重，但发现重复 id: {note_id}"
            seen_ids.add(note_id)
    
    # 检查排序：conflict > coupling > requires > tip
    type_order = {"conflict": 0, "coupling": 1, "requires": 2, "tip": 3}
    for i in range(len(notes) - 1):
        current_type = notes[i].get("type", "tip")
        next_type = notes[i + 1].get("type", "tip")
        current_order = type_order.get(current_type, 99)
        next_order = type_order.get(next_type, 99)
        assert current_order <= next_order, \
            f"notes 应该按类型排序，但 {current_type}({current_order}) 在 {next_type}({next_order}) 之后"


def test_band_requires_notes():
    """测试：算能带 的 requires note"""
    valuelist = {
        "system_form": "块体晶体/固体（周期）",
        "task": "单点/自洽（SCF）",
        "properties": ["算能带"],
        "k_scheme": "k点：自动（按密度/间距）",
        "method_options": [],
        "structure_source": "我直接给晶格参数+原子坐标"
    }
    
    plan = plan_from_valuelist(valuelist, has_ground_state_density=False)
    
    notes = plan.get("notes", [])
    
    # 查找 requires 类型的 note
    requires_notes = [n for n in notes if n.get("type") == "requires"]
    
    # 应该包含 ground_state_density 和 k_line_path 的 requires
    ground_state_note = None
    k_line_note = None
    
    for note in requires_notes:
        note_id = note.get("id", "")
        if "ground_state_density" in note_id:
            ground_state_note = note
        if "k_line_path" in note_id:
            k_line_note = note
    
    assert ground_state_note is not None, "应该包含 ground_state_density 的 requires note"
    assert k_line_note is not None, "应该包含 k_line_path 的 requires note"
    
    # 检查 needs 字段
    assert "needs" in ground_state_note, "requires note 应该包含 needs 字段"
    assert "ground_state_density" in ground_state_note.get("needs", []), \
        "ground_state_density note 的 needs 应该包含 ground_state_density"


def test_note_text_rendering():
    """测试：note_text 渲染"""
    valuelist = {
        "system_form": "块体晶体/固体（周期）",
        "task": "单点/自洽（SCF）",
        "properties": ["算能带"],
        "k_scheme": "k点：自动（按密度/间距）",
        "method_options": [],
        "structure_source": "我直接给晶格参数+原子坐标"
    }
    
    plan = plan_from_valuelist(valuelist, has_ground_state_density=False)
    
    # 检查 note_text 存在
    assert "note_text" in plan, "plan 应该包含 note_text 字段"
    note_text = plan.get("note_text", "")
    assert isinstance(note_text, str), "note_text 应该是字符串"
    
    # note_text 应该包含 notes 中的信息
    if plan.get("notes"):
        # 至少应该有一些文本内容
        assert len(note_text) > 0, "note_text 不应该为空"

