# logger.py
from loguru import logger
import sys
import os
from datetime import datetime


def setup_logging(app):
    """简单日志配置"""
    # 创建日志目录
    log_dir = app.config.get("LOG_DIR", "logs")
    os.makedirs(log_dir, exist_ok=True)

    # 清除默认配置
    logger.remove()

    # 控制台输出（开发环境）
    if app.debug:
        logger.add(
            sys.stderr,
            format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
            level="INFO",
            colorize=True
        )

    # 文件日志（所有环境）
    logger.add(
        os.path.join(log_dir, "app.log"),
        rotation="1 day",  # 每天轮转
        retention="7 days",  # 保留7天
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{line} - {message}",
        level="INFO",
        encoding="utf-8",
        enqueue=True  # 多进程安全
    )

    # 记录启动信息
    logger.info("\n" + "=" * 50)
    logger.info(f"App Started at {datetime.now()}")
    logger.info(f"Environment: {app.config.get('ENV', 'production')}")
    logger.info("=" * 50 + "\n")