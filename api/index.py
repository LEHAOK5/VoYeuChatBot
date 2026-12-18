"""Điểm khởi chạy Serverless duy nhất trên Vercel cho ứng dụng Vợ yêu."""

from pathlib import Path
import sys

THU_MUC_GOC = Path(__file__).resolve().parent.parent
if str(THU_MUC_GOC) not in sys.path:
    sys.path.insert(0, str(THU_MUC_GOC))

from may_chu.ung_dung import app

__all__ = ["app"]
