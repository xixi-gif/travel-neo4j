"""
图谱
"""
import pandas as pd
from core.importer import BaseImporter
from utils.file_utils import safe_read_csv

class CoreResourceImporter(BaseImporter):
    """核心文化资源导入器"""
    
    def import_data(self):
        """导入核心文化资源数据"""
        print("正在导入核心文化资源数据...")
        
        file_path = self.get_file_path("core_cultural_resources.csv")
        df = safe_read_csv(file_path)
        
        if not self.validate_data(df, required_columns=['id', 'name', 'longitude', 'latitude']):
            print("核心文化资源数据验证失败，跳过导入")
            return 0
        
        df = df.fillna('')
        
        query = """
        UNWIND $data AS row
        CREATE (r:CoreResource {
            resource_id: row.id,
            name: row.name,
            longitude: row.longitude,
            latitude: row.latitude,
            description: row.description,
            opening_hours: row.opening_hours,
            activity_duration: row.activity_duration,
            capacity: row.capacity,
            district: row.district,
            related_resources: row.related_resources
        })
        """
        
        data = df.to_dict('records')
        self.db.execute_query(query, {"data": data})
        print(f"成功导入 {len(df)} 个核心文化资源")
        return len(df)