"""
图谱
"""
import pandas as pd
from core.importer import BaseImporter
from utils.file_utils import safe_read_csv

class StudyThemeImporter(BaseImporter):
    """研学主题导入器"""
    
    def import_data(self):
        """导入研学主题数据"""
        print("正在导入研学主题数据...")
        
        file_path = self.get_file_path("study_themes.csv")
        df = safe_read_csv(file_path)
        
        if not self.validate_data(df, required_columns=['id', 'name', 'study_goal', 'suitable_duration']):
            print("研学主题数据验证失败，跳过导入")
            return 0
        
        df = df.fillna('')
        
        query = """
        UNWIND $data AS row
        CREATE (th:StudyTheme {
            theme_id: row.id,
            name: row.name,
            study_goal: row.study_goal,
            suitable_duration: row.suitable_duration
        })
        """
        
        data = df.to_dict('records')
        self.db.execute_query(query, {"data": data})
        print(f"成功导入 {len(df)} 个研学主题")
        return len(df)