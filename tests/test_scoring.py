"""job-fit-skill 评分引擎回归:评分 / 边界 / 坏输入。

引擎以 pip 包 jobhunter-engine(钉 v1.0.0)安装,import 名是 match_engine。
CLI 断言走 `python -m match_engine`(与 ci.yml 同一安装源,不依赖 PATH)。
所有期望值都从 v1.0.0 实际行为实测得出,不是拍脑袋;引擎升级 tag 时本文件同步钉新值。
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest
from match_engine import (VERDICT_LABELS, WEIGHTS, contains_kw, explain_match,
                          format_report, score_jd, verdict_for)

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "example"
JD = (EXAMPLE / "jd-sample.txt").read_text(encoding="utf-8")
CFG = json.loads((EXAMPLE / "config.sample.json").read_text(encoding="utf-8"))
EXPECTED = (EXAMPLE / "expected-output.txt").read_text(encoding="utf-8")
TITLE = "AI应用工程师"
KWARGS = {"salary": "15-25K", "city": "深圳", "cfg": CFG}


def run_cli(*args):
    return subprocess.run([sys.executable, "-m", "match_engine", *[str(a) for a in args]],
                          capture_output=True, text=True)


# ═══════════ 评分 ═══════════

def test_example_total_and_verdict():
    r = explain_match(TITLE, JD, **KWARGS)
    assert r["total"] == 88
    assert r["verdict"] == "strong_apply"


def test_format_report_byte_matches_expected_output():
    """README/CI 的逐字节比对承诺,在 API 层等价复现(仅差文件尾换行)。"""
    r = explain_match(TITLE, JD, **KWARGS)
    assert format_report(r) == EXPECTED.strip()


def test_report_is_readable():
    report = format_report(explain_match(TITLE, JD, **KWARGS))
    assert "岗位匹配报告" in report
    assert "总分: 88/100" in report
    assert "技能命中" in report
    assert "█" in report            # 分数条画出来了


def test_five_dimensions_match_weights():
    r = explain_match(TITLE, JD, **KWARGS)
    dims = r["dimensions"]
    assert set(dims) == {"technical", "direction", "experience", "culture", "location"}
    assert abs(sum(d["weight"] for d in dims.values()) - 1.0) < 1e-9
    assert abs(sum(d["weighted"] for d in dims.values()) - 87.7) < 0.01   # 加权原始值
    assert r["total"] == 88                                               # 四舍五入后的对外分数


def test_score_jd_target_role_boost():
    cfg = {"target_roles": ["AI应用工程师"], "skills": []}
    hit = score_jd("AI应用工程师", "负责模型落地", cfg)
    miss = score_jd("前端开发工程师", "负责模型落地", cfg)
    assert hit == (30, "目标岗位:AI应用工程师")
    assert miss == (0, "无匹配")
    assert hit[0] > miss[0]


def test_skill_hits_are_capped():
    """skills 每命中一个 +5、封顶 +30:十个全中与样例 JD 同分(样例只命中 6 个已到顶)。"""
    many = " ".join(CFG["skills"] * 3)
    assert score_jd(TITLE, many, CFG)[0] == 60
    assert score_jd(TITLE, JD, CFG)[0] == 60


def test_contains_kw_case_insensitive():
    assert contains_kw("资深Python工程师", "python") is True
    assert contains_kw("go开发", "Python") is False


# ═══════════ 边界 ═══════════

@pytest.mark.parametrize("total, expected", [
    (75, "strong_apply"), (74, "apply"),
    (60, "apply"), (59, "consider"),
    (45, "consider"), (44, "skip"),
    (0, "skip"), (100, "strong_apply"),
])
def test_verdict_band_boundaries(total, expected):
    assert verdict_for(total) == expected
    assert expected in VERDICT_LABELS


def test_empty_jd_still_scores():
    r = explain_match(TITLE, "", **KWARGS)
    assert (r["total"], r["verdict"]) == (71, "apply")


def test_unrelated_jd_lands_in_low_bands():
    r = explain_match("会计助理", "负责日常报销凭证整理，要求熟悉财务软件和Excel",
                      salary="6-8K", city="深圳", cfg=CFG)
    assert (r["total"], r["verdict"]) == (52, "consider")
    assert r["total"] < 60


def test_non_primary_city_lowers_location_only():
    sz = explain_match(TITLE, JD, **KWARGS)
    hb = explain_match(TITLE, JD, salary="15-25K", city="哈尔滨", cfg=CFG)
    assert sz["dimensions"]["location"]["score"] == 90
    assert hb["dimensions"]["location"]["score"] == 50
    assert hb["dimensions"]["location"]["weighted"] < sz["dimensions"]["location"]["weighted"]


# ═══════════ 坏输入 ═══════════

def test_config_partial_and_empty_both_work():
    """config.sample.json 只有 skills+target_roles 两个键；空 dict 也应回退默认。

    2026-12-25 分数从 88 改为 84：引擎不再把「深圳」写死成 primary 城市
    （v1.1.0 起）。空配置下没有 city_pools，location 维度按中性 50 分计
    （原来是硬编码 90），90-50=40 分 × 10% 权重 = 4 分，88-4=84。
    这是产品语义变更，不是回归：传入声明了深圳 primary 的配置仍然得 88。
    """
    assert explain_match(TITLE, JD, salary="15-25K", city="深圳", cfg={})["total"] == 84
    # cfg=None 走引擎自带默认词表(与 sample 词表不同),本 JD 无匹配 → 0 分
    assert score_jd(TITLE, JD, None) == (0, "无匹配")
    assert explain_match(TITLE, JD, salary="15-25K", city="深圳", cfg=None)["total"] == 84


def test_missing_title_arg_exits_2():
    p = run_cli()
    assert p.returncode == 2
    assert "required" in p.stderr


def test_missing_desc_file_exits_2():
    """v1.1.0 起：不可读的 JD 文件按 argparse 约定返回 2 并给出可读错误，
    不再抛 FileNotFoundError 栈退出 1。"""
    p = run_cli(TITLE, "--desc-file", EXAMPLE / "no-such-file.txt",
                "--config", EXAMPLE / "config.sample.json")
    assert p.returncode == 2, p.stderr
    assert "JD文件无法读取" in p.stderr


def test_malformed_config_json_exits_2(tmp_path):
    """v1.1.0 起：坏配置返回 2 + 可读错误，不再抛 JSONDecodeError 栈。"""
    bad = tmp_path / "bad.json"
    bad.write_text("{broken", encoding="utf-8")
    p = run_cli(TITLE, "--desc-file", EXAMPLE / "jd-sample.txt", "--config", bad)
    assert p.returncode == 2, p.stderr
    assert "不是有效UTF-8 JSON" in p.stderr


def test_empty_jd_file_exits_0_with_readable_report(tmp_path):
    empty = tmp_path / "empty.txt"
    empty.write_text("", encoding="utf-8")
    p = run_cli(TITLE, "--desc-file", empty,
                "--salary", "15-25K", "--city", "深圳", "--config", EXAMPLE / "config.sample.json")
    assert p.returncode == 0
    assert "岗位匹配报告" in p.stdout
    assert "总分" in p.stdout
