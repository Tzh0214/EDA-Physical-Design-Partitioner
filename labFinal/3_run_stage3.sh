#!/bin/bash
echo "==================================================="
echo "  Stage 3: topology constraint and multihub result"
echo "==================================================="
python3 scripts/evaluate_stage3.py
python3 scripts/evaluate_stage3_hard_balanced.py
python3 scripts/evaluate_stage3_multihub.py
