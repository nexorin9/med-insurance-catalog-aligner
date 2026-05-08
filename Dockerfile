# 医保目录对码工具 - Docker 镜像
FROM python:3.10-slim

# 设置工作目录
WORKDIR /app

# 安装构建依赖（用于某些需要编译的包）
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件
COPY requirements.txt .

# 安装 Python 依赖
RUN pip install --no-cache-dir -r requirements.txt

# 复制项目代码
COPY src/ ./src/
COPY data/ ./data/
COPY config.yaml.example .
COPY tests/ ./tests/

# 创建必要的目录
RUN mkdir -p /app/logs

# 设置环境变量
ENV PYTHONUNBUFFERED=1
ENV LOG_LEVEL=INFO

# 暴露端口（API 服务）
EXPOSE 8000

# 默认入口：API 服务
CMD ["python", "-m", "uvicorn", "src.api:app", "--host", "0.0.0.0", "--port", "8000"]

# 备用入口说明：
# CLI 模式：docker run --rm med-insurance-catalog-aligner python -m src.cli align -i data/sample_his_drugs.json -m data/sample_medicare_drugs.json
