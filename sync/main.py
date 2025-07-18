# main.py
import os
import time
import logging
import yaml
import mysql.connector
from mysql.connector import errorcode
from datetime import datetime
from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from typing import List, Dict, Any, Optional
from pydantic import BaseModel
from dotenv import load_dotenv
import threading
import uuid

# 加载环境变量
load_dotenv()

# 初始化FastAPI应用
app = FastAPI(title="数据库同步平台", description="生产库到测试库数据同步系统")

# 配置静态文件和模板
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# 初始化日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("data_sync.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


# 全局状态
class SyncStatus:
    RUNNING = "running"
    COMPLETED = "completed"
    ERROR = "error"
    IDLE = "idle"


current_sync = {
    "status": SyncStatus.IDLE,
    "start_time": None,
    "end_time": None,
    "progress": 0,
    "message": "等待同步任务",
    "log": [],
    "current_table": "",
    "table_progress": 0,
    "total_tables": 0,
    "completed_tables": 0
}


# 配置模型
class SyncConfig(BaseModel):
    source_db: Dict[str, str]
    target_db: Dict[str, str]
    tables: List[Dict[str, Any]]
    sensitive_rules: Dict[str, str] = {}


# 数据库同步类
class DataSyncPlatform:
    def __init__(self, config: SyncConfig):
        self.config = config
        self.source_conn = None
        self.target_conn = None
        self.sensitive_rules = config.sensitive_rules

    def connect_databases(self) -> bool:
        """连接源数据库和目标数据库"""
        try:
            # 生产库连接
            self.source_conn = mysql.connector.connect(
                host=self.config.source_db['host'],
                port=self.config.source_db.get('port', 3306),
                user=self.config.source_db['user'],
                password=os.getenv('SOURCE_DB_PASSWORD'),
                database=self.config.source_db['database']
            )

            # 测试库连接
            self.target_conn = mysql.connector.connect(
                host=self.config.target_db['host'],
                port=self.config.target_db.get('port', 3306),
                user=self.config.target_db['user'],
                password=os.getenv('TARGET_DB_PASSWORD'),
                database=self.config.target_db['database']
            )

            logger.info("数据库连接成功")
            return True
        except mysql.connector.Error as err:
            logger.error(f"数据库连接失败: {err}")
            current_sync["message"] = f"数据库连接失败: {err}"
            current_sync["status"] = SyncStatus.ERROR
            return False

    def disconnect_databases(self):
        """关闭数据库连接"""
        if self.source_conn:
            self.source_conn.close()
        if self.target_conn:
            self.target_conn.close()
        logger.info("数据库连接已关闭")

    def apply_data_masking(self, value, rule_type):
        """应用数据脱敏规则"""
        if not value:
            return value

        if rule_type == 'name':
            return value[:1] + '*' * (len(value) - 1)
        elif rule_type == 'phone':
            return value[:3] + '****' + value[-4:] if len(value) > 7 else value
        elif rule_type == 'email':
            if '@' in value:
                user, domain = value.split('@')
                return user[:2] + '***@' + domain
            return value
        elif rule_type == 'hash':
            return f"HASHED_{hash(value)}"
        elif rule_type == 'null':
            return None
        elif rule_type == 'mask':
            return "******"
        return value

    def get_table_columns(self, table_name):
        """获取表的列信息"""
        with self.source_conn.cursor(dictionary=True) as cursor:
            cursor.execute(f"SHOW COLUMNS FROM {table_name}")
            return [col['Field'] for col in cursor.fetchall()]

    def sync_table(self, table_config):
        """同步单个表数据"""
        table_name = table_config['name']
        batch_size = table_config.get('batch_size', 1000)
        sync_mode = table_config.get('mode', 'full')

        logger.info(f"开始同步表: {table_name} [{sync_mode}模式]")
        current_sync["current_table"] = table_name
        current_sync["message"] = f"同步表: {table_name} ({sync_mode}模式)"
        current_sync["log"].append(f"开始同步表: {table_name}")

        # 获取列信息
        columns = self.get_table_columns(table_name)
        sensitive_fields = table_config.get('sensitive_fields', {})

        # 处理增量同步
        where_clause = ""
        if sync_mode == 'incremental' and 'incremental_column' in table_config:
            inc_column = table_config['incremental_column']
            with self.target_conn.cursor() as cursor:
                cursor.execute(f"SELECT MAX({inc_column}) FROM {table_name}")
                last_value = cursor.fetchone()[0]
                if last_value:
                    where_clause = f"WHERE {inc_column} > '{last_value}'"

        # 计算源数据总数
        with self.source_conn.cursor() as cursor:
            cursor.execute(f"SELECT COUNT(*) FROM {table_name} {where_clause}")
            total_rows = cursor.fetchone()[0]

        if total_rows == 0:
            logger.info(f"表 {table_name} 没有需要同步的数据")
            current_sync["log"].append(f"表 {table_name} 没有需要同步的数据")
            current_sync["completed_tables"] += 1
            return

        # 准备目标表
        if sync_mode == 'full':
            self.prepare_target_table(table_name)

        # 分批读取和插入
        source_cursor = self.source_conn.cursor(buffered=True)
        target_cursor = self.target_conn.cursor()

        offset = 0
        inserted_count = 0
        updated_count = 0

        while offset < total_rows:
            source_cursor.execute(
                f"SELECT * FROM {table_name} {where_clause} "
                f"LIMIT {batch_size} OFFSET {offset}"
            )
            batch = source_cursor.fetchall()

            for row in batch:
                # 应用数据脱敏
                processed_row = list(row)
                for idx, col in enumerate(columns):
                    if col in sensitive_fields:
                        rule = sensitive_fields[col]
                        processed_row[idx] = self.apply_data_masking(
                            processed_row[idx], rule
                        )

                # 构建插入语句
                placeholders = ', '.join(['%s'] * len(columns))
                columns_str = ', '.join(columns)
                update_str = ', '.join([f"{col}=VALUES({col})" for col in columns])

                query = (
                    f"INSERT INTO {table_name} ({columns_str}) "
                    f"VALUES ({placeholders}) "
                    f"ON DUPLICATE KEY UPDATE {update_str}"
                )

                # 执行插入/更新
                try:
                    target_cursor.execute(query, processed_row)
                    if target_cursor.rowcount == 1:
                        inserted_count += 1
                    else:
                        updated_count += 1
                except mysql.connector.Error as err:
                    error_msg = f"数据插入失败: {err}\nQuery: {query}"
                    logger.error(error_msg)
                    current_sync["log"].append(error_msg)

            self.target_conn.commit()
            offset += batch_size

            # 更新进度
            table_progress = min(100, int(offset / total_rows * 100))
            current_sync["table_progress"] = table_progress
            time.sleep(0.1)  # 模拟处理时间，实际中可移除

        source_cursor.close()
        target_cursor.close()

        logger.info(
            f"表 {table_name} 同步完成: "
            f"新增 {inserted_count} 行, 更新 {updated_count} 行, "
            f"总计 {inserted_count + updated_count} 行"
        )
        current_sync["log"].append(
            f"表 {table_name} 同步完成: 新增 {inserted_count} 行, 更新 {updated_count} 行"
        )
        current_sync["completed_tables"] += 1
        current_sync["progress"] = int((current_sync["completed_tables"] / current_sync["total_tables"]) * 100)
        current_sync["table_progress"] = 0

    def prepare_target_table(self, table_name):
        """准备目标表（清空或重建）"""
        try:
            with self.target_conn.cursor() as cursor:
                # 清空表
                cursor.execute(f"TRUNCATE TABLE {table_name}")
                logger.info(f"已清空目标表: {table_name}")
                current_sync["log"].append(f"已清空目标表: {table_name}")
        except mysql.connector.Error as err:
            if err.errno == errorcode.ER_NO_SUCH_TABLE:
                # 表不存在则从源库复制结构
                self.clone_table_structure(table_name)
            else:
                error_msg = f"准备目标表失败: {err}"
                logger.error(error_msg)
                current_sync["log"].append(error_msg)

    def clone_table_structure(self, table_name):
        """克隆源表结构到目标库"""
        try:
            with self.source_conn.cursor() as src_cursor, \
                    self.target_conn.cursor() as tgt_cursor:

                # 获取创建表的SQL
                src_cursor.execute(f"SHOW CREATE TABLE {table_name}")
                create_sql = src_cursor.fetchone()[1]

                # 在目标库创建表
                tgt_cursor.execute(create_sql)
                self.target_conn.commit()
                logger.info(f"已在目标库创建表: {table_name}")
                current_sync["log"].append(f"已在目标库创建表: {table_name}")
        except mysql.connector.Error as err:
            error_msg = f"克隆表结构失败: {err}"
            logger.error(error_msg)
            current_sync["log"].append(error_msg)

    def run_sync(self):
        """运行整个同步过程"""
        if not self.connect_databases():
            return False

        try:
            for table_config in self.config.tables:
                self.sync_table(table_config)
                time.sleep(0.5)  # 表之间短暂延迟
        except Exception as e:
            error_msg = f"同步过程发生错误: {str(e)}"
            logger.error(error_msg)
            current_sync["log"].append(error_msg)
            current_sync["status"] = SyncStatus.ERROR
            return False
        finally:
            self.disconnect_databases()

        return True


# 后台同步线程
def run_sync_task(config_data: dict):
    try:
        config = SyncConfig(**config_data)
        current_sync["total_tables"] = len(config.tables)
        current_sync["completed_tables"] = 0
        current_sync["progress"] = 0

        sync_platform = DataSyncPlatform(config)
        if sync_platform.run_sync():
            current_sync["status"] = SyncStatus.COMPLETED
            current_sync["message"] = "同步任务完成"
            current_sync["end_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            current_sync["log"].append("同步任务成功完成")
        else:
            current_sync["status"] = SyncStatus.ERROR
            current_sync["message"] = "同步任务失败"
            current_sync["end_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    except Exception as e:
        current_sync["status"] = SyncStatus.ERROR
        current_sync["message"] = f"任务执行异常: {str(e)}"
        current_sync["end_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        logger.exception("同步任务异常")


# 默认配置
DEFAULT_CONFIG = {
    "source_db": {
        "host": "localhost",
        "port": 3306,
        "user": "prod_user",
        "database": "production_db"
    },
    "target_db": {
        "host": "localhost",
        "port": 3306,
        "user": "test_user",
        "database": "test_db"
    },
    "sensitive_rules": {
        "name": "partial",
        "phone": "mask",
        "email": "partial",
        "password": "hash"
    },
    "tables": [
        {
            "name": "users",
            "mode": "full",
            "batch_size": 1000,
            "sensitive_fields": {
                "full_name": "name",
                "phone_number": "phone",
                "email": "email",
                "password": "hash"
            }
        },
        {
            "name": "orders",
            "mode": "incremental",
            "incremental_column": "last_updated",
            "sensitive_fields": {
                "customer_email": "email",
                "credit_card": "mask"
            }
        }
    ]
}


# API路由
@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """首页"""
    return templates.TemplateResponse("index.html", {
        "request": request,
        "sync_status": current_sync,
        "config": DEFAULT_CONFIG
    })


@app.post("/start-sync")
async def start_sync(config_data: dict):
    """启动同步任务"""
    if current_sync["status"] == SyncStatus.RUNNING:
        return {"status": "error", "message": "已有任务正在运行"}

    # 重置状态
    current_sync["status"] = SyncStatus.RUNNING
    current_sync["start_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    current_sync["end_time"] = None
    current_sync["progress"] = 0
    current_sync["message"] = "同步任务启动中..."
    current_sync["log"] = ["同步任务开始"]
    current_sync["current_table"] = ""
    current_sync["table_progress"] = 0
    current_sync["total_tables"] = 0
    current_sync["completed_tables"] = 0

    # 在后台线程中运行同步任务
    thread = threading.Thread(target=run_sync_task, args=(config_data,))
    thread.daemon = True
    thread.start()

    return {"status": "success", "message": "同步任务已启动"}


@app.get("/sync-status")
async def get_sync_status():
    """获取同步状态"""
    return {
        "status": current_sync["status"],
        "start_time": current_sync["start_time"],
        "end_time": current_sync["end_time"],
        "progress": current_sync["progress"],
        "message": current_sync["message"],
        "current_table": current_sync["current_table"],
        "table_progress": current_sync["table_progress"],
        "total_tables": current_sync["total_tables"],
        "completed_tables": current_sync["completed_tables"],
        "log": current_sync["log"][-20:]  # 返回最近的20条日志
    }


@app.post("/reset-sync")
async def reset_sync():
    """重置同步状态"""
    current_sync["status"] = SyncStatus.IDLE
    current_sync["start_time"] = None
    current_sync["end_time"] = None
    current_sync["progress"] = 0
    current_sync["message"] = "等待同步任务"
    current_sync["log"] = []
    current_sync["current_table"] = ""
    current_sync["table_progress"] = 0
    current_sync["total_tables"] = 0
    current_sync["completed_tables"] = 0
    return {"status": "success", "message": "状态已重置"}


# 创建必要的目录
os.makedirs("templates", exist_ok=True)
os.makedirs("static/css", exist_ok=True)
os.makedirs("static/js", exist_ok=True)

# 创建HTML模板
with open("templates/index.html", "w") as f:
    f.write("""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>数据库同步平台</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css">
    <style>
        body {
            background-color: #f5f7fb;
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
        }
        .card {
            border-radius: 12px;
            box-shadow: 0 4px 12px rgba(0,0,0,0.05);
            border: none;
            margin-bottom: 20px;
        }
        .header {
            background: linear-gradient(135deg, #6a11cb 0%, #2575fc 100%);
            color: white;
            padding: 30px 0;
            margin-bottom: 30px;
            border-radius: 0 0 20px 20px;
        }
        .sync-status-card {
            background-color: #ffffff;
        }
        .progress {
            height: 25px;
            margin: 15px 0;
        }
        .table-progress {
            height: 15px;
            margin: 10px 0;
        }
        .log-container {
            max-height: 300px;
            overflow-y: auto;
            background-color: #1e1e1e;
            color: #d4d4d4;
            padding: 15px;
            border-radius: 8px;
            font-family: monospace;
            font-size: 14px;
        }
        .log-entry {
            margin-bottom: 5px;
            line-height: 1.4;
        }
        .log-timestamp {
            color: #9cdcfe;
        }
        .config-section {
            background-color: #f8f9fa;
            padding: 20px;
            border-radius: 10px;
            margin-bottom: 20px;
        }
        .btn-sync {
            background: linear-gradient(135deg, #6a11cb 0%, #2575fc 100%);
            border: none;
            padding: 10px 25px;
            font-size: 18px;
            font-weight: bold;
            border-radius: 50px;
            transition: all 0.3s;
        }
        .btn-sync:hover {
            transform: translateY(-3px);
            box-shadow: 0 7px 14px rgba(50, 50, 93, 0.1), 0 3px 6px rgba(0, 0, 0, 0.08);
        }
        .status-badge {
            padding: 8px 15px;
            border-radius: 20px;
            font-weight: 600;
        }
        .status-running {
            background-color: #e6f7ff;
            color: #1890ff;
        }
        .status-completed {
            background-color: #f6ffed;
            color: #52c41a;
        }
        .status-error {
            background-color: #fff1f0;
            color: #f5222d;
        }
        .status-idle {
            background-color: #fafafa;
            color: #8c8c8c;
        }
        .table-container {
            max-height: 300px;
            overflow-y: auto;
        }
    </style>
</head>
<body>
    <div class="header text-center">
        <div class="container">
            <h1 class="display-4"><i class="fas fa-database me-3"></i>数据库同步平台</h1>
            <p class="lead">安全地将生产数据同步到测试环境，支持数据脱敏</p>
        </div>
    </div>

    <div class="container">
        <div class="row">
            <div class="col-lg-8">
                <div class="card sync-status-card">
                    <div class="card-header bg-white">
                        <h4 class="mb-0"><i class="fas fa-sync-alt me-2"></i>同步状态</h4>
                    </div>
                    <div class="card-body">
                        <div class="d-flex justify-content-between align-items-center mb-3">
                            <div>
                                <span>状态: </span>
                                <span id="status-badge" class="status-badge status-idle">等待中</span>
                            </div>
                            <div id="timer" class="text-muted">
                                <i class="fas fa-clock me-1"></i><span id="duration">00:00:00</span>
                            </div>
                        </div>

                        <div class="mb-3">
                            <div class="d-flex justify-content-between">
                                <span>总体进度</span>
                                <span id="overall-progress-text">0%</span>
                            </div>
                            <div class="progress">
                                <div id="overall-progress" class="progress-bar progress-bar-striped progress-bar-animated" 
                                    role="progressbar" style="width: 0%" aria-valuenow="0" aria-valuemin="0" aria-valuemax="100"></div>
                            </div>
                        </div>

                        <div id="table-progress-section" class="mb-3" style="display: none;">
                            <div class="d-flex justify-content-between">
                                <span>当前表: <span id="current-table">-</span></span>
                                <span id="table-progress-text">0%</span>
                            </div>
                            <div class="progress table-progress">
                                <div id="table-progress" class="progress-bar bg-info" 
                                    role="progressbar" style="width: 0%" aria-valuenow="0" aria-valuemin="0" aria-valuemax="100"></div>
                            </div>
                        </div>

                        <div class="mb-3">
                            <div class="d-flex justify-content-between">
                                <span>同步详情</span>
                                <span>表: <span id="tables-progress">0/0</span></span>
                            </div>
                            <div class="log-container">
                                <div id="sync-log"></div>
                            </div>
                        </div>

                        <div class="d-grid gap-2 d-md-flex justify-content-md-center mt-4">
                            <button id="start-sync" class="btn btn-sync me-md-2">
                                <i class="fas fa-play-circle me-2"></i>开始同步
                            </button>
                            <button id="reset-sync" class="btn btn-secondary">
                                <i class="fas fa-redo me-2"></i>重置状态
                            </button>
                        </div>
                    </div>
                </div>
            </div>

            <div class="col-lg-4">
                <div class="card">
                    <div class="card-header bg-white">
                        <h4 class="mb-0"><i class="fas fa-cog me-2"></i>同步配置</h4>
                    </div>
                    <div class="card-body">
                        <div class="config-section">
                            <h5><i class="fas fa-database me-2"></i>数据库配置</h5>
                            <div class="mb-3">
                                <label class="form-label">生产数据库</label>
                                <input type="text" class="form-control" id="source-host" placeholder="主机" value="localhost">
                            </div>
                            <div class="mb-3">
                                <input type="text" class="form-control" id="source-db" placeholder="数据库名" value="production_db">
                            </div>

                            <div class="mb-3">
                                <label class="form-label">测试数据库</label>
                                <input type="text" class="form-control" id="target-host" placeholder="主机" value="localhost">
                            </div>
                            <div class="mb-3">
                                <input type="text" class="form-control" id="target-db" placeholder="数据库名" value="test_db">
                            </div>
                        </div>

                        <div class="config-section">
                            <h5><i class="fas fa-shield-alt me-2"></i>脱敏规则</h5>
                            <div class="row mb-2">
                                <div class="col-6">
                                    <label class="form-label">姓名</label>
                                    <select class="form-select" id="rule-name">
                                        <option value="name">部分隐藏</option>
                                        <option value="mask">完全隐藏</option>
                                        <option value="null">设为空</option>
                                    </select>
                                </div>
                                <div class="col-6">
                                    <label class="form-label">电话</label>
                                    <select class="form-select" id="rule-phone">
                                        <option value="phone">中间隐藏</option>
                                        <option value="mask">完全隐藏</option>
                                        <option value="null">设为空</option>
                                    </select>
                                </div>
                            </div>
                            <div class="row">
                                <div class="col-6">
                                    <label class="form-label">邮箱</label>
                                    <select class="form-select" id="rule-email">
                                        <option value="email">部分隐藏</option>
                                        <option value="mask">完全隐藏</option>
                                        <option value="null">设为空</option>
                                    </select>
                                </div>
                                <div class="col-6">
                                    <label class="form-label">密码</label>
                                    <select class="form-select" id="rule-password">
                                        <option value="hash">哈希处理</option>
                                        <option value="mask">完全隐藏</option>
                                        <option value="null">设为空</option>
                                    </select>
                                </div>
                            </div>
                        </div>

                        <div class="config-section">
                            <h5><i class="fas fa-table me-2"></i>表配置</h5>
                            <div class="table-container">
                                <table class="table table-sm">
                                    <thead>
                                        <tr>
                                            <th>表名</th>
                                            <th>模式</th>
                                            <th>操作</th>
                                        </tr>
                                    </thead>
                                    <tbody id="tables-list">
                                        <tr>
                                            <td>users</td>
                                            <td>全量</td>
                                            <td><button class="btn btn-sm btn-outline-primary">编辑</button></td>
                                        </tr>
                                        <tr>
                                            <td>orders</td>
                                            <td>增量</td>
                                            <td><button class="btn btn-sm btn-outline-primary">编辑</button></td>
                                        </tr>
                                    </tbody>
                                </table>
                            </div>
                            <button class="btn btn-outline-primary btn-sm w-100">
                                <i class="fas fa-plus me-1"></i>添加表
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        </div>

        <footer class="text-center text-muted py-4 mt-5">
            <p>数据库同步平台 &copy; 2023 | 安全可靠的数据同步解决方案</p>
        </footer>
    </div>

    <script src="https://code.jquery.com/jquery-3.6.0.min.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
    <script>
        $(document).ready(function() {
            let syncTimer = null;
            let startTime = null;

            // 更新状态显示
            function updateStatusDisplay(status) {
                const badge = $('#status-badge');
                badge.removeClass('status-idle status-running status-completed status-error');

                switch(status) {
                    case 'running':
                        badge.addClass('status-running').text('运行中');
                        $('#start-sync').prop('disabled', true);
                        break;
                    case 'completed':
                        badge.addClass('status-completed').text('已完成');
                        $('#start-sync').prop('disabled', false);
                        stopTimer();
                        break;
                    case 'error':
                        badge.addClass('status-error').text('错误');
                        $('#start-sync').prop('disabled', false);
                        stopTimer();
                        break;
                    default: // idle
                        badge.addClass('status-idle').text('等待中');
                        $('#start-sync').prop('disabled', false);
                        stopTimer();
                }
            }

            // 更新计时器
            function updateTimer() {
                if (!startTime) return;

                const now = new Date();
                const diff = Math.floor((now - startTime) / 1000);

                const hours = Math.floor(diff / 3600);
                const minutes = Math.floor((diff % 3600) / 60);
                const seconds = diff % 60;

                const timeStr = `${hours.toString().padStart(2, '0')}:${minutes.toString().padStart(2, '0')}:${seconds.toString().padStart(2, '0')}`;
                $('#duration').text(timeStr);
            }

            // 启动计时器
            function startTimer() {
                startTime = new Date();
                syncTimer = setInterval(updateTimer, 1000);
            }

            // 停止计时器
            function stopTimer() {
                if (syncTimer) {
                    clearInterval(syncTimer);
                    syncTimer = null;
                }
            }

            // 获取同步状态
            function fetchSyncStatus() {
                $.get('/sync-status', function(data) {
                    updateStatusDisplay(data.status);

                    // 更新进度
                    $('#overall-progress').css('width', data.progress + '%');
                    $('#overall-progress-text').text(data.progress + '%');

                    // 更新表进度
                    if (data.current_table) {
                        $('#table-progress-section').show();
                        $('#current-table').text(data.current_table);
                        $('#table-progress').css('width', data.table_progress + '%');
                        $('#table-progress-text').text(data.table_progress + '%');
                    } else {
                        $('#table-progress-section').hide();
                    }

                    // 更新表计数
                    if (data.total_tables > 0) {
                        $('#tables-progress').text(`${data.completed_tables}/${data.total_tables}`);
                    }

                    // 更新日志
                    if (data.log && data.log.length > 0) {
                        let logHtml = '';
                        data.log.forEach(entry => {
                            // 从日志中提取时间戳和消息
                            const parts = entry.split(' - ');
                            let timestamp = '';
                            let message = entry;

                            if (parts.length >= 3) {
                                timestamp = parts[0] + ' - ' + parts[1];
                                message = parts.slice(2).join(' - ');
                            }

                            logHtml += `<div class="log-entry">
                                <span class="log-timestamp">${timestamp}</span> ${message}
                            </div>`;
                        });
                        $('#sync-log').html(logHtml);

                        // 滚动到底部
                        const logContainer = $('.log-container')[0];
                        logContainer.scrollTop = logContainer.scrollHeight;
                    }

                    // 如果正在运行，继续轮询
                    if (data.status === 'running') {
                        setTimeout(fetchSyncStatus, 1000);
                    }
                });
            }

            // 开始同步
            $('#start-sync').click(function() {
                // 构建配置对象
                const config = {
                    source_db: {
                        host: $('#source-host').val(),
                        database: $('#source-db').val(),
                        user: "prod_user",  // 实际应用中应从输入获取
                        port: 3306
                    },
                    target_db: {
                        host: $('#target-host').val(),
                        database: $('#target-db').val(),
                        user: "test_user", // 实际应用中应从输入获取
                        port: 3306
                    },
                    sensitive_rules: {
                        name: $('#rule-name').val(),
                        phone: $('#rule-phone').val(),
                        email: $('#rule-email').val(),
                        password: $('#rule-password').val()
                    },
                    tables: [
                        {
                            name: "users",
                            mode: "full",
                            batch_size: 1000,
                            sensitive_fields: {
                                full_name: $('#rule-name').val(),
                                phone_number: $('#rule-phone').val(),
                                email: $('#rule-email').val(),
                                password: $('#rule-password').val()
                            }
                        },
                        {
                            name: "orders",
                            mode: "incremental",
                            incremental_column: "last_updated",
                            sensitive_fields: {
                                customer_email: $('#rule-email').val(),
                                credit_card: "mask"
                            }
                        }
                    ]
                };

                // 发送请求
                $.post('/start-sync', JSON.stringify(config), {
                    contentType: 'application/json'
                }).done(function(response) {
                    if (response.status === 'success') {
                        startTimer();
                        fetchSyncStatus();
                    } else {
                        alert(response.message);
                    }
                });
            });

            // 重置状态
            $('#reset-sync').click(function() {
                $.post('/reset-sync', function() {
                    location.reload();
                });
            });

            // 初始状态
            fetchSyncStatus();
        });
    </script>
</body>
</html>
""")

# 创建CSS文件
with open("static/css/style.css", "w") as f:
    f.write("""/* 自定义样式可以放在这里 */
body {
    padding-top: 20px;
    background-color: #f8f9fa;
}
""")

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=6000)