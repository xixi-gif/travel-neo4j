"""
图谱
"""
import pandas as pd
from core.importer import BaseImporter
from utils.file_utils import safe_read_csv

class StudyRelationImporter(BaseImporter):
    """研学关系导入器"""
    
    def __init__(self, db_connection):
        super().__init__(db_connection)
        # 定义节点类型映射
        self.node_type_mapping = {
            'study_cities': 'StudyCity',
            'core_cultural_resources': 'CoreResource',
            'intangible_cultural_resources': 'IntangibleResource',
            'tourism_resources': 'TourismResource',
            'study_activities': 'StudyActivity',
            'study_themes': 'StudyTheme',
            'target_groups': 'TargetGroup'
        }
        
        # 定义关系类型映射
        self.relation_mapping = {
            '所属': '所属',
            '包含活动': '包含活动',
            '适配主题': '适配主题',
            '适合人群': '适合人群',
            '邻近': '邻近',
            '关联主题': '关联主题',
            '关联': '关联'
        }
    
    def import_data(self):
        """导入关系数据"""
        print("正在导入关系数据...")
        
        file_path = self.get_file_path("relationships.csv")
        df = safe_read_csv(file_path)
        
        if not self.validate_data(df, required_columns=['source_type', 'source_id', 'target_type', 'target_id', 'relationship_type']):
            print("关系数据验证失败，跳过导入")
            return 0
        
        df = df.fillna('')
        
        success_count = 0
        error_count = 0
        
        for index, row in df.iterrows():
            try:
                if self._create_relationship(row):
                    success_count += 1
                else:
                    error_count += 1
            except Exception as e:
                print(f"第{index+1}行关系导入失败: {dict(row)}")
                print(f"错误详情: {e}")
                error_count += 1
        
        print(f"关系导入完成: 成功 {success_count} 条, 失败 {error_count} 条")
        return success_count
    
    def _create_relationship(self, row):
        """创建单个关系"""
        source_type = self.node_type_mapping.get(row['source_type'], row['source_type'])
        target_type = self.node_type_mapping.get(row['target_type'], row['target_type'])
        relation_type = self.relation_mapping.get(row['relationship_type'], row['relationship_type'])
        
        source_id_prop = self._get_id_property(source_type)
        target_id_prop = self._get_id_property(target_type)
        
        query = f"""
        MATCH (a:{source_type} {{{source_id_prop}: $source_id}})
        MATCH (b:{target_type} {{{target_id_prop}: $target_id}})
        MERGE (a)-[r:`{relation_type}` {{description: $description}}]->(b)
        RETURN a, b
        """
        
        try:
            result = self.db.execute_query(query, {
                "source_id": row['source_id'],
                "target_id": row['target_id'],
                "description": row.get('description', '')
            })
            return bool(result)
        except Exception as e:
            print(f"关系创建失败: {source_type}:{row['source_id']} -> {target_type}:{row['target_id']} ({relation_type})")
            print(f"错误: {e}")
            return False
    
    def _get_id_property(self, node_type):
        """根据节点类型获取ID属性名"""
        if node_type == 'StudyCity':
            return 'city_id'
        elif node_type == 'StudyActivity':
            return 'activity_id'
        elif node_type == 'StudyTheme':
            return 'theme_id'
        elif node_type == 'TargetGroup':
            return 'group_id'
        else:
            return 'resource_id'