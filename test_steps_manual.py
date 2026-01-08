"""手动测试 steps 功能"""

import tempfile
import shutil
from pathlib import Path
from scenario2abacus.param_map import job_class_from_valuelist, build_steps, build_input_params, StepSpec
from scenario2abacus.planner import plan_from_valuelist
from scenario2abacus.abacus_emit.input_file import render_input

# 测试 band
print("=" * 60)
print("测试 BAND")
print("=" * 60)
valuelist_band = {
    "properties": ["算能带"],
    "task": "单点/自洽（SCF）",
    "k_scheme": "k点：自动（按密度/间距）"
}
job_class = job_class_from_valuelist(valuelist_band)
print(f"job_class: {job_class}")
steps = build_steps(valuelist_band)
print(f"steps 数量: {len(steps)}")
for step in steps:
    print(f"  - {step.step_id}: calculation={step.calculation}, kpt_kind={step.kpt_kind}, kpt_filename={step.kpt_filename}")
    print(f"    input_patch: {step.input_patch}")

plan = plan_from_valuelist(valuelist_band)
for step in steps:
    step_plan = plan.copy()
    step_plan["derived"]["calculation"] = step.calculation
    params = build_input_params(step_plan, valuelist_band, step)
    print(f"\n{step.step_id} INPUT 参数:")
    for k, v in sorted(params.items()):
        print(f"  {k} = {v}")

# 测试 scf
print("\n" + "=" * 60)
print("测试 SCF")
print("=" * 60)
valuelist_scf = {
    "properties": [],
    "task": "单点/自洽（SCF）",
    "k_scheme": "k点：自动（按密度/间距）"
}
job_class = job_class_from_valuelist(valuelist_scf)
print(f"job_class: {job_class}")
steps = build_steps(valuelist_scf)
print(f"steps 数量: {len(steps)}")
for step in steps:
    print(f"  - {step.step_id}: calculation={step.calculation}")

# 测试 k 方案互斥
print("\n" + "=" * 60)
print("测试 k 方案互斥")
print("=" * 60)
valuelist_gamma = {
    "properties": [],
    "task": "单点/自洽（SCF）",
    "k_scheme": "k点：只算Γ点（Gamma-only）"
}
plan_gamma = plan_from_valuelist(valuelist_gamma)
step = StepSpec("01_scf", "scf", "mesh", "KPT", {})
params = build_input_params(plan_gamma, valuelist_gamma, step)
print("Gamma-only 参数:")
print(f"  gamma_only: {params.get('gamma_only')}")
print(f"  kpoint_file: {params.get('kpoint_file', 'NOT SET')}")
print(f"  kspacing: {params.get('kspacing', 'NOT SET')}")

valuelist_kspacing = {
    "properties": [],
    "task": "单点/自洽（SCF）",
    "k_scheme": "k点：自动（按密度/间距）"
}
plan_kspacing = plan_from_valuelist(valuelist_kspacing)
params2 = build_input_params(plan_kspacing, valuelist_kspacing, step)
print("\nKspacing 参数:")
print(f"  gamma_only: {params2.get('gamma_only', 'NOT SET')}")
print(f"  kpoint_file: {params2.get('kpoint_file', 'NOT SET')}")
print(f"  kspacing: {params2.get('kspacing')}")

print("\n测试完成！")

