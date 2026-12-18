"""Tiện ích dòng lệnh sinh cặp khóa VAPID và CRON_SECRET cho .env / Vercel."""

from pathlib import Path
import secrets
import sys

THU_MUC_GOC = Path(__file__).resolve().parent.parent
if str(THU_MUC_GOC) not in sys.path:
    sys.path.insert(0, str(THU_MUC_GOC))

from may_chu.dich_vu.gui_thong_bao import sinh_cap_khoa_vapid


def main() -> None:
    cap_khoa = sinh_cap_khoa_vapid()
    cron_secret = secrets.token_urlsafe(24)
    print(f"VAPID_PUBLIC_KEY={cap_khoa['public_key']}")
    print(f"VAPID_PRIVATE_KEY={cap_khoa['private_key']}")
    print("VAPID_EMAIL=mailto:ban@example.com")
    print(f"CRON_SECRET={cron_secret}")


if __name__ == "__main__":
    main()
