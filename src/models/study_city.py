"""
图谱
"""
import pandas as pd
from core.importer import BaseImporter
from utils.file_utils import safe_read_csv

class StudyCityImporter(BaseImporter):
    """研学城市导入器"""
    
    def import_data(self):
        """导入研学城市数据"""
        print("正在导入研学城市数据...")
        
        file_path = self.get_file_path("study_cities.csv")
        df = safe_read_csv(file_path)
        
        if not self.validate_data(df, required_columns=['id', 'name', 'longitude', 'latitude']):
            print("研学城市数据验证失败，跳过导入")
            return 0
        
        df = df.fillna('')
        
        query = """
        UNWIND $data AS row
        CREATE (c:StudyCity {
            city_id: row.id,
            name: row.name,
            longitude: row.longitude,
            latitude: row.latitude,
            description: row.description
        })
        """
        
        data = df.to_dict('records')
        self.db.execute_query(query, {"data": data})
        print(f"成功导入 {len(df)} 个研学城市")
        return len(df)