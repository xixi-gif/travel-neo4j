from neo4j import GraphDatabase
from config.settings import settings

class Neo4jConnection:
    def __init__(self):
        self.driver = GraphDatabase.driver(
            settings.NEO4J_URI, 
            auth=(settings.NEO4J_USERNAME, settings.NEO4J_PASSWORD)
        )
    
    def close(self):
        self.driver.close()
    
    def execute_query(self, query, parameters=None):
        with self.driver.session() as session:
            result = session.run(query, parameters)
            return list(result)
    
    def clean_database(self):
        """清空数据库"""
        print("正在清空数据库...")
        query = "MATCH (n) DETACH DELETE n"
        self.execute_query(query)
        print("数据库清空完成")
    
    def create_indexes(self):
        """创建研学知识图谱索引"""
        print("正在创建索引...")
        indexes = [
            # 研学资源节点索引
            "CREATE INDEX IF NOT EXISTS FOR (c:StudyCity) ON (c.city_id)",
            "CREATE INDEX IF NOT EXISTS FOR (r:CoreResource) ON (r.resource_id)",
            "CREATE INDEX IF NOT EXISTS FOR (i:IntangibleResource) ON (i.resource_id)",
            "CREATE INDEX IF NOT EXISTS FOR (t:TourismResource) ON (t.resource_id)",
            "CREATE INDEX IF NOT EXISTS FOR (a:StudyActivity) ON (a.activity_id)",
            "CREATE INDEX IF NOT EXISTS FOR (th:StudyTheme) ON (th.theme_id)",
            "CREATE INDEX IF NOT EXISTS FOR (g:TargetGroup) ON (g.group_id)",
            
            # 名称索引
            "CREATE INDEX IF NOT EXISTS FOR (r:CoreResource) ON (r.name)",
            "CREATE INDEX IF NOT EXISTS FOR (i:IntangibleResource) ON (i.name)",
            "CREATE INDEX IF NOT EXISTS FOR (c:StudyCity) ON (c.name)",
            "CREATE INDEX IF NOT EXISTS FOR (t:TourismResource) ON (t.name)"
        ]
        
        for index_query in indexes:
            try:
                self.execute_query(index_query)
                print(f"✓ 创建索引: {index_query.split('ON')[0].split('FOR')[-1].strip()}")
            except Exception as e:
                print(f"✗ 创建索引失败: {e}")