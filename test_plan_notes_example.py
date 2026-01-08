"""生成 plan.json 的 notes 示例"""

import json
from scenario2abacus.planner import plan_from_valuelist

# 示例 1: Gamma-only + 算能带（冲突）
print("=" * 60)
print("示例 1: Gamma-only + 算能带（冲突）")
print("=" * 60)
valuelist1 = {
    "system_form": "块体晶体/固体（周期）",
    "task": "单点/自洽（SCF）",
    "properties": ["算能带"],
    "k_scheme": "k点：只算Γ点（Gamma-only）",
    "method_options": [],
    "structure_source": "我直接给晶格参数+原子坐标"
}
plan1 = plan_from_valuelist(valuelist1, has_ground_state_density=False)
print("notes 数量:", len(plan1.get("notes", [])))
print("\n前 3 条 notes:")
for i, note in enumerate(plan1.get("notes", [])[:3]):
    print(f"\n[{i}] {note.get('type')}: {note.get('id')}")
    print(json.dumps(note, indent=2, ensure_ascii=False))

# 示例 2: slab 体系（耦合解释）
print("\n" + "=" * 60)
print("示例 2: slab 体系（耦合解释）")
print("=" * 60)
valuelist2 = {
    "system_form": "表面/薄膜（slab）",
    "task": "单点/自洽（SCF）",
    "properties": [],
    "k_scheme": "k点：自动（按密度/间距）",
    "method_options": [],
    "structure_source": "我直接给晶格参数+原子坐标"
}
plan2 = plan_from_valuelist(valuelist2, has_ground_state_density=False)
print("notes 数量:", len(plan2.get("notes", [])))
print("\n所有 notes:")
for i, note in enumerate(plan2.get("notes", [])):
    print(f"\n[{i}] {note.get('type')}: {note.get('id')}")
    print(json.dumps(note, indent=2, ensure_ascii=False))

print("\n" + "=" * 60)
print("note_text 预览:")
print("=" * 60)
print(plan2.get("note_text", "")[:300])

