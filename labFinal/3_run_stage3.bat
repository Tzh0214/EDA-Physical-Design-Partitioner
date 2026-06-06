@echo off
echo ===================================================
echo   Stage 3: topology constraint and multihub result
echo ===================================================
python scripts\evaluate_stage3.py
python scripts\evaluate_stage3_hard_balanced.py
python scripts\evaluate_stage3_multihub.py
