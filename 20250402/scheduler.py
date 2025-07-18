import schedule
import time
from pathlib import Path


def clean_old_reports():
    """清理7天前的报告"""
    report_dir = Path("reports")
    cutoff = time.time() - 7 * 24 * 60 * 60

    for f in report_dir.glob("**/*"):
        if f.stat().st_mtime < cutoff:
            if f.is_dir():
                shutil.rmtree(f)
            else:
                f.unlink()


# 启动定时任务
schedule.every().day.at("03:00").do(clean_old_reports)

if __name__ == "__main__":
    while True:
        schedule.run_pending()
        time.sleep(60)