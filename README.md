
## 技术栈

- **数据库**: Neo4j 图数据库
- **编程语言**: Python 3.7+
- **主要库**: 
  - `neo4j`: Neo4j官方Python驱动
  - `pandas`: 数据处理和分析
- **数据格式**: CSV


### 环境要求

- Python 3.7+
- Neo4j 4.0+ (推荐4.4或更高版本)
- 至少 2GB 可用内存

## 首次设置
1. 克隆/下载项目代码
2. 创建虚拟环境: `python -m venv yanxue_venv`
3. 激活虚拟环境: `yanxue_venv\Scripts\activate` (Win) / `source yanxue_venv/bin/activate` (Mac/Linux)
4. 安装依赖: `pip install -r requirements.txt`
5. config/settings.py修改密码

## 日常使用
1. 打开VS Code
2. 打开项目文件夹
3. 激活虚拟环境（终端中运行激活命令）
4. 开始开发！

## 常用命令
- 激活环境: `yanxue_venv\Scripts\activate` (Win) / `source yanxue_venv/bin/activate` (Mac/Linux)

- 启动neo4j: 1.管理员运行终端，进入 Neo4j bin 目录，如`cd "C:\Program Files\neo4j-community-5.26.8\bin"`2.`neo4j.bat console`




## 快速开始

```bash
# 1. 第二阶段：构建知识图谱（已完成）
python src/tu_pu_main.py


# 2. 第三阶段：TSP生成基础研学路以及路线优化与筛选（待改进）
python src/path_planner_main.py


# 3. 迭代优化