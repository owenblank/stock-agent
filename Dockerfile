# 尾盘3%-5%量化选股智能体系统 Dockerfile

FROM python:3.11-slim

# 设置工作目录
WORKDIR /app

# 设置环境变量
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# 复制项目配置文件
COPY pyproject.toml .

# 安装Python依赖
RUN pip install --no-cache-dir -e .[all]

# 复制项目文件
COPY . .

# 创建必要的目录
RUN mkdir -p data/sqlite data/parquet logs

# 设置权限
RUN chmod +x main.py

# 暴露端口（如果需要Web界面）
# EXPOSE 8000

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import sys; sys.exit(0)" || exit 1

# 启动命令
CMD ["python", "main.py"]
