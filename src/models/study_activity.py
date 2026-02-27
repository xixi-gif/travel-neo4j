"""
图谱
"""
import pandas as pd
from core.importer import BaseImporter
from utils.file_utils import safe_read_csv

class StudyActivityImporter(BaseImporter):
    """研学活动导入器"""
    
    def import_data(self):
        """导入研学活动数据"""
        print("正在导入研学活动数据...")
        
        file_path = self.get_file_path("study_activities.csv")
        df = safe_read_csv(file_path)
        
        if not self.validate_data(df, required_columns=['id', 'name', 'suitable_duration']):
            print("研学活动数据验证失败，跳过导入")
            return 0
        
        df = df.fillna('')
        
        query = """
        UNWIND $data AS row
        CREATE (a:StudyActivity {
            activity_id: row.id,
            name: row.name,
            suitable_duration: row.suitable_duration
        })
        """
        
        data = df.to_dict('records')
        self.db.execute_query(query, {"data": data})
        print(f"成功导入 {len(df)} 个研学活动")
        return len(df)