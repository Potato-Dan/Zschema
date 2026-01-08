"""手动测试 notes 耦合解释功能"""

import json
from scenario2abacus.planner import plan_from_valuelist

def test_gamma_only_with_band():
    """测试：Gamma-only 与算能带 的冲突 note"""
    print("=" * 60)
    print("测试 1: Gamma-only 与算能带 的冲突 note")
    print("=" * 60)
    
    valuelist = {
        "system_form": "块体晶体/固体（周期）",
        "task": "单点/自洽（SCF）",
        "properties": ["算能带"],
        "k_scheme": "k点：只算Γ点（Gamma-only）",
        "method_options": [],
        "structure_source": "我直接给晶格参数+原子坐标"
    }
    
    plan = plan_from_valuelist(valuelist, has_ground_state_density=False)
    
    notes = plan.get("notes", [])
    print(f"notes 数量: {len(notes)}")
    
    # 查找 conflict 类型的 note
    conflict_notes = [n for n in notes if n.get("type") == "conflict"]
    print(f"conflict notes: {len(conflict_notes)}")
    
    for note in conflict_notes:
        if "gamma_only" in note.get("id", ""):
            print(f"\n找到冲突 note:")
            print(json.dumps(note, indent=2, ensure_ascii=False))
            assert "KLINES" in note.get("message", "") or "线性" in note.get("message", ""), \
                f"message 应该提到 KLINES 或线性路径"
            print("[OK] 测试通过\n")
            return
    
    print("[FAIL] 未找到 gamma_only_conflict_with_band 的 note\n")

def test_slab_coupling():
    """测试：slab 的耦合解释 note"""
    print("=" * 60)
    print("测试 2: slab 的耦合解释 note")
    print("=" * 60)
    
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
    print(f"notes 数量: {len(notes)}")
    
    # 查找 slab 相关的 note
    slab_notes = [n for n in notes if "slab" in n.get("id", "").lower() or "slab" in n.get("message", "").lower()]
    print(f"slab notes: {len(slab_notes)}")
    
    if slab_notes:
        for note in slab_notes:
            print(f"\n找到 slab note:")
            print(json.dumps(note, indent=2, ensure_ascii=False))
            adds_keys = note.get("adds_keys", [])
            if adds_keys:
                for key in adds_keys:
                    assert isinstance(key, str), f"adds_keys 应该是字符串: {key}"
                    assert ":" not in key, f"adds_keys 不应该包含值: {key}"
        print("[OK] 测试通过\n")
    else:
        print("[FAIL] 未找到 slab 相关的 note\n")

def test_notes_structure():
    """测试：notes 结构和排序"""
    print("=" * 60)
    print("测试 3: notes 结构和排序")
    print("=" * 60)
    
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
    print(f"notes 数量: {len(notes)}")
    
    # 检查去重
    seen_ids = set()
    for note in notes:
        note_id = note.get("id")
        if note_id:
            assert note_id not in seen_ids, f"发现重复 id: {note_id}"
            seen_ids.add(note_id)
    
    print(f"去重后的 notes: {len(notes)}")
    
    # 检查排序
    type_order = {"conflict": 0, "coupling": 1, "requires": 2, "tip": 3}
    for i, note in enumerate(notes):
        note_type = note.get("type", "tip")
        print(f"  [{i}] {note_type}: {note.get('id', 'no-id')}")
    
    # 验证排序
    for i in range(len(notes) - 1):
        current_type = notes[i].get("type", "tip")
        next_type = notes[i + 1].get("type", "tip")
        current_order = type_order.get(current_type, 99)
        next_order = type_order.get(next_type, 99)
        assert current_order <= next_order, \
            f"排序错误: {current_type}({current_order}) 在 {next_type}({next_order}) 之后"
    
    print("[OK] 测试通过\n")

if __name__ == "__main__":
    try:
        test_gamma_only_with_band()
        test_slab_coupling()
        test_notes_structure()
        print("=" * 60)
        print("所有测试通过！")
        print("=" * 60)
    except Exception as e:
        print(f"\n[FAIL] 测试失败: {e}")
        import traceback
        traceback.print_exc()

