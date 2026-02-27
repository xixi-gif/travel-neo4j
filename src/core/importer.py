from abc import ABC, abstractmethod
from core.database import Neo4jConnection
from config.settings import settings
from utils.file_utils import safe_read_csv
import pandas as pd
from pathlib import Path

class BaseImporter(ABC):
    """研学数据导入器基类"""
    
    def __init__(self, db_connection):
        self.db = db_connection
        self.data_dir = settings.get_study_data_dir()
    
    @abstractmethod
    def import_data(self):
        """导入数据抽象方法"""
        pass
    
    def validate_data(self, df, required_columns=None):
        """数据验证"""
        if df is None or df.empty:
            print("✗ 数据为空或不存在")
            return False
        
        if required_columns:
            missing_columns = [col for col in required_columns if col not in df.columns]
            if missing_columns:
                print(f"✗ 缺少必要列: {missing_columns}")
                return False
        
        return True
    
    def get_file_path(self, filename):
        """获取文件路径"""
        return self.data_dir / filename