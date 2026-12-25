#!/usr/bin/env bash
# 一键跑通:有引擎直接评分,没引擎先装(钉 v1.1.0 tag,与 CI 同源),再输出可读报告。
set -e
cd "$(dirname "$0")/.."

if ! python3 -c "import match_engine" >/dev/null 2>&1; then
    echo "[demo] 未找到评分引擎,安装 jobhunter-engine v1.1.0 …"
    if ! python3 -m pip install "jobhunter-engine @ git+https://github.com/Liooo0/jobhunter-engine.git@v1.1.0" >/dev/null 2>&1; then
        echo "[demo] 引擎安装失败,请手动执行: pip install \"jobhunter-engine @ git+https://github.com/Liooo0/jobhunter-engine.git@v1.1.0\"" >&2
        exit 1
    fi
fi

exec python3 -m match_engine "AI应用工程师" \
    --desc-file example/jd-sample.txt \
    --salary "15-25K" --city 深圳 \
    --config example/config.sample.json
