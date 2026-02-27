"""
图谱生成器
结合auto_relation_generator实现
"""
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from core.database import Neo4jConnection
from models.study_city import StudyCityImporter
from models.core_resource import CoreResourceImporter
from models.intangible_resource import IntangibleResourceImporter
from models.tourism_resource import TourismResourceImporter
from models.study_activity import StudyActivityImporter
from models.study_theme import StudyThemeImporter
from models.target_group import TargetGroupImporter
from models.study_relation import StudyRelationImporter
from auto_relation_generator import AutoRelationGenerator  # 新增导入

class StudyTourKGBuilder:
    def __init__(self):
        self.db = Neo4jConnection()
        self.city_importer = StudyCityImporter(self.db)
        self.core_importer = CoreResourceImporter(self.db)
        self.intangible_importer = IntangibleResourceImporter(self.db)
        self.tourism_importer = TourismResourceImporter(self.db)
        self.activity_importer = StudyActivityImporter(self.db)
        self.theme_importer = StudyThemeImporter(self.db)
        self.group_importer = TargetGroupImporter(self.db)
        self.relation_importer = StudyRelationImporter(self.db)
        self.auto_generator = AutoRelationGenerator(self.db)  # 新增
    
    def build_knowledge_graph(self, clean_first=True, auto_generate_relations=True):
        """构建研学知识图谱"""
        try:
            if clean_first:
                self.db.clean_database()
            self.db.create_indexes()
            
            print("\n" + "="*50)
            print("开始构建研学知识图谱")
            print("="*50)
            
            print("\n一：导入基础节点数据")
            print("-"*40)
            
            total_nodes = 0
            total_nodes += self.city_importer.import_data()
            total_nodes += self.core_importer.import_data()
            total_nodes += self.intangible_importer.import_data()
            total_nodes += self.tourism_importer.import_data()
            total_nodes += self.activity_importer.import_data()
            total_nodes += self.theme_importer.import_data()
            total_nodes += self.group_importer.import_data()
            
            print(f"\n✓ 节点导入完成: {total_nodes} 个节点")
            
            print("\n二：导入手动定义的关系")
            print("-"*40)
            
            relation_count = self.relation_importer.import_data()
            print(f"✓ 手动关系导入: {relation_count} 条关系")
            
            if auto_generate_relations:
                print("\n三：生成科学地理关系")
                print("-"*40)
                
                auto_relations = self.generate_scientific_relations()
                
                if auto_relations:
                    # 将科学关系导入数据库
                    auto_count = self.auto_generator.import_relations_to_neo4j(auto_relations)
                    print(f"✓ 科学关系导入: {auto_count} 条关系")
                    
                    # 保存到CSV供后续使用
                    self.save_auto_relations_to_csv(auto_relations)
            
            # 显示统计信息
            self.show_statistics()
            
            print("\n" + "="*50)
            print("研学知识图谱构建完成！")
            print("="*50)
            
        except Exception as e:
            print(f"构建研学知识图谱时发生错误: {e}")
            import traceback
            traceback.print_exc()
            raise
    
    def generate_scientific_relations(self, distance_thresholds=[1.0, 3.0, 5.0]):
        """
        生成科学地理关系
        可以生成多个距离阈值的关系
        """
        print("基于Haversine公式生成科学地理关系...")
        
        all_auto_relations = []
        
        for threshold_km in distance_thresholds:
            print(f"\n生成 {threshold_km}km 阈值的关系...")
            
            try:
                # 生成关系
                auto_relations = self.auto_generator.generate_proximity_relations(
                    max_distance_km=threshold_km
                )
                
                if auto_relations:
                    all_auto_relations.extend(auto_relations)
                    print(f"  生成 {len(auto_relations)} 条关系")
                    
                    # 分析关系质量
                    self.auto_generator.analyze_relation_quality(auto_relations)
                else:
                    print(f"  未生成关系")
                    
            except Exception as e:
                print(f"  生成失败: {e}")
        
        if all_auto_relations:
            # 去重
            unique_relations = []
            seen_pairs = set()
            
            for rel in all_auto_relations:
                pair_key = f"{rel['source_id']}_{rel['target_id']}_{rel['distance_km']}"
                if pair_key not in seen_pairs:
                    seen_pairs.add(pair_key)
                    unique_relations.append(rel)
            
            print(f"\n✓ 总共生成 {len(unique_relations)} 条唯一科学关系")
            return unique_relations
        else:
            print("⚠️ 未生成任何科学关系")
            return []
    
    def save_auto_relations_to_csv(self, auto_relations):
        """保存自动生成的关系到CSV"""
        if not auto_relations:
            return
        
        import pandas as pd
        from datetime import datetime
        
        # 转换为DataFrame格式
        df_data = []
        for rel in auto_relations:
            df_data.append({
                'source_type': rel['source_type'],
                'source_id': rel['source_id'],
                'target_type': rel['target_type'],
                'target_id': rel['target_id'],
                'relationship_type': '邻近',
                'description': f"自动生成：{rel['source_name']}与{rel['target_name']}相距{rel['distance_km']}公里"
            })
        
        df = pd.DataFrame(df_data)
        
        # 保存文件
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"auto_relations_{timestamp}.csv"
        output_path = Path("data/A001") / filename
        df.to_csv(output_path, index=False, encoding='utf-8')
        
        print(f"✓ 科学关系已保存到: {output_path}")
        
        return output_path
    
    def show_statistics(self):
        """显示知识图谱统计信息"""
        queries = {
            "研学城市": "MATCH (c:StudyCity) RETURN count(c) as count",
            "核心文化资源": "MATCH (r:CoreResource) RETURN count(r) as count",
            "非遗资源": "MATCH (i:IntangibleResource) RETURN count(i) as count",
            "旅游资源": "MATCH (t:TourismResource) RETURN count(t) as count",
            "研学活动": "MATCH (a:StudyActivity) RETURN count(a) as count",
            "研学主题": "MATCH (th:StudyTheme) RETURN count(th) as count",
            "目标人群": "MATCH (g:TargetGroup) RETURN count(g) as count",
            "总关系数": "MATCH ()-[r]->() RETURN count(r) as count",
            "邻近关系数": "MATCH ()-[r:`邻近`]->() RETURN count(r) as count",
            "自动生成关系": "MATCH ()-[r:`邻近` {auto_generated: true}]->() RETURN count(r) as count"
        }
        
        print("\n知识图谱统计信息:")
        print("-"*40)
        
        for name, query in queries.items():
            try:
                result = self.db.execute_query(query)
                count = result[0]['count'] if result else 0
                print(f"  {name}: {count}")
            except Exception as e:
                print(f"  {name}: 查询失败 - {e}")


def main():
    """主函数"""
    print("开始构建汕头侨乡研学知识图谱...")
    
    builder = StudyTourKGBuilder()
    
    # 测试连接
    print("测试 Neo4j 连接...")
    try:
        builder.db.execute_query("RETURN 1 AS test")
        print("连接成功！")
    except Exception as e:
        print(f"连接失败: {e}")
        return
    
    # 询问是否自动生成科学关系
    print("\n是否自动生成科学地理关系?")
    print("这将基于Haversine公式计算资源间距离，自动建立邻近关系")
    choice = input("自动生成科学关系? (y/n, 默认y): ").strip().lower()
    
    auto_generate = True
    if choice == 'n':
        auto_generate = False
        print("跳过科学关系生成，仅使用手动定义的关系")
    
    # 构建知识图谱
    builder.build_knowledge_graph(clean_first=True, auto_generate_relations=auto_generate)
    
    builder.db.close()
    print("\n研学知识图谱构建完成！")
    

if __name__ == "__main__":
    main()