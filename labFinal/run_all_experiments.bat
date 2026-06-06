@echo off
echo ===================================================
echo   Generated + MFS2
echo ===================================================
python scripts\evaluate_stage1.py
python scripts\evaluate_stage2.py
python scripts\evaluate_stage3.py
python scripts\evaluate_stage3_hard_balanced.py
python scripts\evaluate_stage3_multihub.py
python scripts\evaluate_stage4.py
