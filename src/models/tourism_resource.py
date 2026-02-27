"""
图谱
"""
import pandas as pd
from core.importer import BaseImporter
from utils.file_utils import safe_read_csv

class TourismResourceImporter(BaseImporter):
    """旅游资源导入器"""
    
    def import_data(self):
        """导入旅游资源数据"""
        print("正在导入旅游资源数据...")
        
        file_path = self.get_file_path("tourism_resources.csv")
        df = safe_read_csv(file_path)
        
        if not self.validate_data(df, required_columns=['id', 'name', 'longitude', 'latitude']):
            print("旅游资源数据验证失败，跳过导入")
            return 0
        
        df = df.fillna('')
        
        query = """
        UNWIND $data AS row
        CREATE (t:TourismResource {
            resource_id: row.id,
            name: row.name,
            longitude: row.longitude,
            latitude: row.latitude,
            description: row.description,
            opening_hours: row.opening_hours,
            activity_duration: row.activity_duration,
            food_category: row.food_category,
            avg_cost: row.avg_cost,
            cultural_content: row.cultural_content,
            district: row.district,
            related_resources: row.related_resources
        })
        """
        
        data = df.to_dict('records')
        self.db.execute_query(query, {"data": data})
        print(f"成功导入 {len(df)} 个旅游资源")
        return len(df)