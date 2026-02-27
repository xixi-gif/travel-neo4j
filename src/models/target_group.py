"""
图谱
"""
import pandas as pd
from core.importer import BaseImporter
from utils.file_utils import safe_read_csv

class TargetGroupImporter(BaseImporter):
    """目标人群导入器"""
    
    def import_data(self):
        """导入目标人群数据"""
        print("正在导入目标人群数据...")
        
        file_path = self.get_file_path("target_groups.csv")
        df = safe_read_csv(file_path)
        
        if not self.validate_data(df, required_columns=['id', 'group_name', 'age_range']):
            print("目标人群数据验证失败，跳过导入")
            return 0
        
        df = df.fillna('')
        
        query = """
        UNWIND $data AS row
        CREATE (g:TargetGroup {
            group_id: row.id,
            group_name: row.group_name,
            age_range: row.age_range
        })
        """
        
        data = df.to_dict('records')
        self.db.execute_query(query, {"data": data})
        print(f"成功导入 {len(df)} 个目标人群类别")
        return len(df)