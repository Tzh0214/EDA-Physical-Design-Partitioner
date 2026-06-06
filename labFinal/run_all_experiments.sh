#!/bin/bash
echo "==================================================="
echo "  Generated + MFS2"
echo "==================================================="
python3 scripts/evaluate_stage1.py
python3 scripts/evaluate_stage2.py
python3 scripts/evaluate_stage3.py
python3 scripts/evaluate_stage3_hard_balanced.py
python3 scripts/evaluate_stage3_multihub.py
python3 scripts/evaluate_stage4.py
