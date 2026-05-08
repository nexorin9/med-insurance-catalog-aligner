"""FastAPI REST 接口"""
import os
import sys
from typing import Optional

from fastapi import FastAPI, File, HTTPException, Query, UploadFile

# 添加项目根目录到 sys.path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from src.db.init_db import DatabaseInitializer
from src.engine import AlignmentEngine
from src.loaders import HisDrugLoader, MedicareDrugLoader

# 创建 FastAPI 应用
app = FastAPI(
    title="医保目录对码工具 API",
    description="对接HIS药品字典和医保目录，用模糊匹配引擎自动对齐药品编码",
    version="1.0.0"
)

# 全局引擎实例
engine: Optional[AlignmentEngine] = None


@app.on_event("startup")
async def startup_event():
    """应用启动时初始化"""
    global engine
    engine = AlignmentEngine()


@app.get("/")
async def root():
    """根路径 - API 信息"""
    return {
        "name": "医保目录对码工具 API",
        "version": "1.0.0",
        "description": "对接HIS药品字典和医保目录，用模糊匹配引擎自动对齐药品编码"
    }


@app.get("/health")
async def health_check():
    """
    健康检查接口

    检查引擎初始化状态和数据库连接
    """
    health_status = {
        "status": "ok",
        "engine": "initialized" if engine else "not_initialized",
        "database": {
            "connected": False,
            "error": None
        }
    }

    # 检查数据库连接
    try:
        db_initializer = DatabaseInitializer()
        conn = db_initializer.get_connection()
        # 执行简单查询验证连接
        cursor = conn.execute("SELECT 1 as test")
        cursor.fetchone()
        conn.close()
        health_status["database"]["connected"] = True
    except Exception as e:
        health_status["database"]["connected"] = False
        health_status["database"]["error"] = str(e)
        health_status["status"] = "degraded"

    # 如果引擎未初始化，状态为降级
    if not engine:
        health_status["status"] = "degraded"

    return health_status


@app.post("/align")
async def align_files(
    his_file: UploadFile = File(...),
    medicare_file: UploadFile = File(...),
    threshold: float = Query(0.5, ge=0.0, le=1.0, description="置信度阈值")
):
    """
    上传文件并执行对齐

    - **his_file**: HIS 药品字典文件（JSON/CSV）
    - **medicare_file**: 医保目录文件（JSON/CSV）
    - **threshold**: 置信度阈值（0.0-1.0）
    """
    if not engine:
        raise HTTPException(status_code=500, detail="引擎未初始化")

    # 保存上传的文件
    his_path = f"/tmp/his_{his_file.filename}"
    medicare_path = f"/tmp/medicare_{medicare_file.filename}"

    try:
        # 写入临时文件
        with open(his_path, "wb") as f:
            content = await his_file.read()
            f.write(content)

        with open(medicare_path, "wb") as f:
            content = await medicare_file.read()
            f.write(content)

        # 执行对齐
        results = engine.align_from_files(his_path, medicare_path)

        # 过滤结果
        filtered_results = [r for r in results if r.confidence >= threshold]

        # 获取统计信息
        stats = engine.get_stats(filtered_results)

        return {
            "stats": stats,
            "results": [r.to_dict() for r in filtered_results],
            "total": len(results),
            "filtered": len(filtered_results)
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        # 清理临时文件
        for path in [his_path, medicare_path]:
            if os.path.exists(path):
                os.remove(path)


@app.get("/query/{his_code}")
async def query_mapping(his_code: str):
    """
    查询指定 HIS 药品的对齐结果

    - **his_code**: HIS 药品编码
    """
    # TODO: 实现从数据库查询
    return {
        "his_code": his_code,
        "message": "查询功能需要台账数据库支持，当前版本暂未实现"
    }


@app.get("/stats")
async def get_stats(
    his_input: str = Query(..., description="HIS 药品字典文件路径"),
    medicare_input: str = Query(..., description="医保目录文件路径")
):
    """
    统计对齐情况

    - **his_input**: HIS 药品字典文件路径
    - **medicare_input**: 医保目录文件路径
    """
    try:
        his_loader = HisDrugLoader(his_input)
        medicare_loader = MedicareDrugLoader(medicare_input)

        his_drugs = his_loader.load()
        medicare_drugs = medicare_loader.load()

        # 统计同名匹配
        his_names = set(d.name for d in his_drugs)
        medicare_names = set(d.name for d in medicare_drugs)
        exact_matches = his_names & medicare_names

        return {
            "his_count": len(his_drugs),
            "medicare_count": len(medicare_drugs),
            "exact_name_matches": len(exact_matches),
            "exact_match_list": list(exact_matches)
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def run_server(host: str = "0.0.0.0", port: int = 8000):
    """运行 API 服务器"""
    import uvicorn
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    run_server()
