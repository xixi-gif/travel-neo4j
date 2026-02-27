import os
from pathlib import Path

class Settings:
    # Neo4j配置
    NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    NEO4J_USERNAME = os.getenv("NEO4J_USERNAME", "neo4j")
    NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "linjiaxin")
    
    # 数据目录配置
    BASE_DIR = Path(__file__).parent.parent.parent  # 项目根目录
    DATA_DIR = BASE_DIR / "data"
    STUDY_PROJECT = "A001"  # 研学项目ID

    
    @classmethod
    def get_study_data_dir(cls):
        """获取研学数据目录"""
        return cls.DATA_DIR / cls.STUDY_PROJECT
    


settings = Settings()