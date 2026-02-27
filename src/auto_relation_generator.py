#!/usr/bin/env python3
"""
第二阶段
自动地理关系生成器
基于Haversine公式自动建立资源间的"邻近"关系
"""
import math
import sys
from pathlib import Path
from typing import List, Dict, Tuple, Set
import pandas as pd

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from core.database import Neo4jConnection

class AutoRelationGenerator:
    """自动地理关系生成器"""
    
    EARTH_RADIUS_KM = 6371.0
    
    def __init__(self, db_connection: Neo4jConnection):
        self.db = db_connection
    
    def haversine_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Haversine距离计算"""
        lat1_rad = math.radians(lat1)
        lon1_rad = math.radians(lon1)
        lat2_rad = math.radians(lat2)
        lon2_rad = math.radians(lon2)
        
        dlat = lat2_rad - lat1_rad
        dlon = lon2_rad - lon1_rad
        
        a = math.sin(dlat/2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon/2)**2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
        
        return self.EARTH_RADIUS_KM * c
    
    def parse_coordinates(self, coord_str: str) -> Tuple[float, float]:
        """解析坐标字符串"""
        try:
            coords = coord_str.replace(' ', '').split(',')
            lon_str = coords[0].replace('°E', '').replace('°W', '')
            lat_str = coords[1].replace('°N', '').replace('°S', '')
            
            lon = float(lon_str)
            lat = float(lat_str)
            
            if 'W' in coords[0]:
                lon = -lon
            if 'S' in coords[1]:
                lat = -lat
                
            return lon, lat
        except:
            return 0.0, 0.0
    
    def get_all_resources_with_coords(self, resource_type: str) -> List[Dict]:
        """获取指定类型的所有资源及其坐标"""
        if resource_type == "CoreResource":
            query = """
            MATCH (r:CoreResource)
            WHERE r.longitude IS NOT NULL AND r.latitude IS NOT NULL
            RETURN r.resource_id as id, r.name as name, 
                   r.longitude as lon, r.latitude as lat,
                   r.district as district
            """
        elif resource_type == "IntangibleResource":
            query = """
            MATCH (i:IntangibleResource)
            WHERE i.longitude IS NOT NULL AND i.latitude IS NOT NULL
            RETURN i.resource_id as id, i.name as name,
                   i.longitude as lon, i.latitude as lat,
                   i.district as district, i.category as category
            """
        elif resource_type == "TourismResource":
            query = """
            MATCH (t:TourismResource)
            WHERE t.longitude IS NOT NULL AND t.latitude IS NOT NULL
            RETURN t.resource_id as id, t.name as name,
                   t.longitude as lon, t.latitude as lat,
                   t.district as district, t.food_category as category
            """
        else:
            return []
        
        results = self.db.execute_query(query)
        resources = []
        
        for record in results:
            lon, lat = self.parse_coordinates(f"{record['lon']},{record['lat']}")
            if lon != 0.0 and lat != 0.0:
                resources.append({
                    'id': record['id'],
                    'name': record['name'],
                    'lon': lon,
                    'lat': lat,
                    'district': record.get('district', ''),
                    'category': record.get('category', ''),
                    'type': resource_type
                })
        
        return resources
    
    def calculate_distances_between_resources(self, resources1: List[Dict], 
                                            resources2: List[Dict],
                                            max_distance_km: float = 3.0) -> List[Dict]:
        """
        计算两组资源间的距离，返回在阈值内的关系
        
        参数:
            resources1: 第一组资源
            resources2: 第二组资源（可为同一组，计算自身）
            max_distance_km: 最大距离阈值（公里）
        
        返回:
            距离在阈值内的关系列表
        """
        relationships = []
        
        print(f"计算 {len(resources1)} × {len(resources2)} 个资源间的距离...")
        
        for i, r1 in enumerate(resources1):
            # 进度显示
            if i % 10 == 0:
                print(f"  进度: {i}/{len(resources1)}")
            
            for r2 in resources2:
                # 避免与自己比较（如果是同一组）
                if r1['id'] == r2['id']:
                    continue
                
                # 计算距离
                distance = self.haversine_distance(
                    r1['lat'], r1['lon'],
                    r2['lat'], r2['lon']
                )
                
                # 如果在阈值内，添加到关系
                if distance <= max_distance_km:
                    relationships.append({
                        'source_id': r1['id'],
                        'source_type': r1['type'].replace('Resource', '_resources'),
                        'target_id': r2['id'],
                        'target_type': r2['type'].replace('Resource', '_resources'),
                        'distance_km': round(distance, 2),
                        'source_name': r1['name'],
                        'target_name': r2['name'],
                        'same_district': r1['district'] == r2['district']
                    })
        
        return relationships
    
    def generate_proximity_relations(self, max_distance_km: float = 1.0) -> List[Dict]:
        """
        生成所有资源间的"邻近"关系
        
        参数:
            max_distance_km: 邻近关系的最大距离（公里）
                            - 1.0km: 步行可达（~15分钟）
                            - 3.0km: 短途交通（~10分钟车程）
                            - 5.0km: 同一区域
        """
        print(f"生成地理邻近关系（阈值: {max_distance_km}公里）...")
        print("="*60)
        
        # 1. 获取所有资源
        print("1. 获取资源数据...")
        core_resources = self.get_all_resources_with_coords("CoreResource")
        intangible_resources = self.get_all_resources_with_coords("IntangibleResource")
        tourism_resources = self.get_all_resources_with_coords("TourismResource")
        
        print(f"  核心文化资源: {len(core_resources)} 个")
        print(f"  非遗资源: {len(intangible_resources)} 个")
        print(f"  旅游资源: {len(tourism_resources)} 个")
        
        all_relationships = []
        
        # 2. 计算同类资源间的邻近关系
        print(f"\n2. 计算同类资源邻近关系...")
        
        # 核心文化资源之间
        if len(core_resources) > 1:
            print(f"  核心文化资源间...")
            core_to_core = self.calculate_distances_between_resources(
                core_resources, core_resources, max_distance_km
            )
            all_relationships.extend(core_to_core)
            print(f"    发现 {len(core_to_core)} 条邻近关系")
        
        # 非遗资源之间
        if len(intangible_resources) > 1:
            print(f"  非遗资源间...")
            intangible_to_intangible = self.calculate_distances_between_resources(
                intangible_resources, intangible_resources, max_distance_km
            )
            all_relationships.extend(intangible_to_intangible)
            print(f"    发现 {len(intangible_to_intangible)} 条邻近关系")
        
        # 旅游资源之间
        if len(tourism_resources) > 1:
            print(f"  旅游资源间...")
            tourism_to_tourism = self.calculate_distances_between_resources(
                tourism_resources, tourism_resources, max_distance_km
            )
            all_relationships.extend(tourism_to_tourism)
            print(f"    发现 {len(tourism_to_tourism)} 条邻近关系")
        
        # 3. 计算异类资源间的邻近关系
        print(f"\n3. 计算异类资源邻近关系...")
        
        # 核心文化 ↔ 非遗
        if core_resources and intangible_resources:
            print(f"  核心文化 ↔ 非遗...")
            core_to_intangible = self.calculate_distances_between_resources(
                core_resources, intangible_resources, max_distance_km
            )
            all_relationships.extend(core_to_intangible)
            print(f"    发现 {len(core_to_intangible)} 条邻近关系")
        
        # 核心文化 ↔ 旅游
        if core_resources and tourism_resources:
            print(f"  核心文化 ↔ 旅游...")
            core_to_tourism = self.calculate_distances_between_resources(
                core_resources, tourism_resources, max_distance_km
            )
            all_relationships.extend(core_to_tourism)
            print(f"    发现 {len(core_to_tourism)} 条邻近关系")
        
        # 非遗 ↔ 旅游
        if intangible_resources and tourism_resources:
            print(f"  非遗 ↔ 旅游...")
            intangible_to_tourism = self.calculate_distances_between_resources(
                intangible_resources, tourism_resources, max_distance_km
            )
            all_relationships.extend(intangible_to_tourism)
            print(f"    发现 {len(intangible_to_tourism)} 条邻近关系")
        
        # 4. 去重（A→B 和 B→A 只保留一条）
        print(f"\n4. 关系去重...")
        unique_relationships = []
        seen_pairs = set()
        
        for rel in all_relationships:
            pair_key = tuple(sorted([rel['source_id'], rel['target_id']]))
            if pair_key not in seen_pairs:
                seen_pairs.add(pair_key)
                unique_relationships.append(rel)
        
        print(f"  去重后: {len(unique_relationships)} 条关系")
        
        # 5. 统计信息
        print(f"\n5. 统计信息:")
        print(f"  总关系数: {len(unique_relationships)}")
        
        # 按区域统计
        same_district_count = sum(1 for r in unique_relationships if r['same_district'])
        diff_district_count = len(unique_relationships) - same_district_count
        
        print(f"  同区域关系: {same_district_count}")
        print(f"  跨区域关系: {diff_district_count}")
        
        # 按距离分布统计
        distance_distribution = {}
        for rel in unique_relationships:
            distance = rel['distance_km']
            range_key = f"{int(distance)}km"
            if range_key not in distance_distribution:
                distance_distribution[range_key] = 0
            distance_distribution[range_key] += 1
        
        print(f"  距离分布:")
        for range_key in sorted(distance_distribution.keys()):
            print(f"    {range_key}: {distance_distribution[range_key]} 条")
        
        return unique_relationships
    
    def save_relations_to_csv(self, relationships: List[Dict], filename: str = "auto_proximity_relations.csv"):
        """保存关系数据到CSV文件"""
        if not relationships:
            print("没有关系数据可保存")
            return
        
        # 转换为DataFrame
        df_data = []
        for rel in relationships:
            # 构建描述
            if rel['same_district']:
                district_info = "同区域"
            else:
                district_info = "跨区域"
            
            description = f"{rel['source_name']}与{rel['target_name']}相距{rel['distance_km']}公里（{district_info}），适合组合参观"
            
            df_data.append({
                'source_type': rel['source_type'],
                'source_id': rel['source_id'],
                'target_type': rel['target_type'],
                'target_id': rel['target_id'],
                'relationship_type': '邻近',
                'description': description
            })
        
        df = pd.DataFrame(df_data)
        
        # 保存到文件
        output_path = Path("data/A001") / filename
        df.to_csv(output_path, index=False, encoding='utf-8')
        
        print(f"\n✓ 关系数据已保存到: {output_path}")
        print(f"  共 {len(df)} 条关系")
        
        return output_path
    
    def import_relations_to_neo4j(self, relationships: List[Dict]):
        """将关系导入Neo4j数据库"""
        if not relationships:
            print("没有关系数据可导入")
            return 0
        
        print(f"\n导入关系到Neo4j数据库...")
        
        success_count = 0
        error_count = 0
        
        for i, rel in enumerate(relationships):
            try:
                # 构建查询
                source_type = rel['source_type'].replace('_resources', 'Resource')
                target_type = rel['target_type'].replace('_resources', 'Resource')
                
                query = f"""
                MATCH (a:{source_type} {{resource_id: $source_id}})
                MATCH (b:{target_type} {{resource_id: $target_id}})
                MERGE (a)-[r:`邻近` {{
                    distance_km: $distance,
                    same_district: $same_district,
                    auto_generated: true,
                    description: $description
                }}]->(b)
                RETURN a.resource_id, b.resource_id
                """
                
                result = self.db.execute_query(query, {
                    'source_id': rel['source_id'],
                    'target_id': rel['target_id'],
                    'distance': rel['distance_km'],
                    'same_district': rel['same_district'],
                    'description': f"自动生成：相距{rel['distance_km']}公里"
                })
                
                if result:
                    success_count += 1
                else:
                    error_count += 1
                
                # 进度显示
                if (i + 1) % 50 == 0:
                    print(f"  进度: {i+1}/{len(relationships)}")
                    
            except Exception as e:
                error_count += 1
                if error_count <= 5:  # 只显示前5个错误
                    print(f"  错误: {rel['source_id']}->{rel['target_id']}: {e}")
        
        print(f"\n导入完成:")
        print(f"  成功: {success_count} 条")
        print(f"  失败: {error_count} 条")
        
        return success_count
    
    def analyze_relation_quality(self, relationships: List[Dict]):
        """分析生成关系的质量"""
        if not relationships:
            return
        
        print(f"\n关系质量分析:")
        print(f"="*60)
        
        # 1. 距离分布
        distances = [r['distance_km'] for r in relationships]
        avg_distance = sum(distances) / len(distances) if distances else 0
        min_distance = min(distances) if distances else 0
        max_distance = max(distances) if distances else 0
        
        print(f"1. 距离统计:")
        print(f"   平均距离: {avg_distance:.2f} km")
        print(f"   最小距离: {min_distance:.2f} km")
        print(f"   最大距离: {max_distance:.2f} km")
        
        # 2. 区域分布
        same_district = sum(1 for r in relationships if r['same_district'])
        diff_district = len(relationships) - same_district
        
        print(f"\n2. 区域分布:")
        print(f"   同区域关系: {same_district} ({same_district/len(relationships)*100:.1f}%)")
        print(f"   跨区域关系: {diff_district} ({diff_district/len(relationships)*100:.1f}%)")
        
        # 3. 资源类型组合分布
        type_combinations = {}
        for rel in relationships:
            combo = f"{rel['source_type'].split('_')[0]}→{rel['target_type'].split('_')[0]}"
            type_combinations[combo] = type_combinations.get(combo, 0) + 1
        
        print(f"\n3. 资源类型组合:")
        for combo, count in sorted(type_combinations.items(), key=lambda x: x[1], reverse=True):
            percentage = count / len(relationships) * 100
            print(f"   {combo}: {count} 条 ({percentage:.1f}%)")
        
        # 4. 距离分段建议
        print(f"\n4. 距离分段建议:")
        distance_ranges = {
            "步行可达 (<1km)": 0,
            "短途交通 (1-3km)": 0,
            "中程交通 (3-5km)": 0,
            "远程 (>5km)": 0
        }
        
        for distance in distances:
            if distance < 1.0:
                distance_ranges["步行可达 (<1km)"] += 1
            elif distance < 3.0:
                distance_ranges["短途交通 (1-3km)"] += 1
            elif distance < 5.0:
                distance_ranges["中程交通 (3-5km)"] += 1
            else:
                distance_ranges["远程 (>5km)"] += 1
        
        for range_name, count in distance_ranges.items():
            percentage = count / len(relationships) * 100 if relationships else 0
            print(f"   {range_name}: {count} 条 ({percentage:.1f}%)")
        
        # 5. 建议
        print(f"\n5. 研学路线设计建议:")
        if avg_distance < 2.0:
            print(f"   ✓ 资源分布密集，适合设计步行研学路线")
        elif avg_distance < 5.0:
            print(f"   ✓ 资源分布适中，适合设计自行车或短途交通路线")
        else:
            print(f"   ⚠️ 资源分布较散，建议分区设计或使用交通工具")
        
        if same_district / len(relationships) > 0.7:
            print(f"   ✓ 大部分资源在同一区域，区域研学路线设计容易")
        else:
            print(f"   ⚠️ 资源跨区域较多，建议按区域分组设计")

    def get_distance_from_existing_relation(self, source_id: str, target_id: str, 
                                          source_type: str, target_type: str) -> float:
        """
        从已有邻近关系中获取距离
        返回距离值，如果没有关系则返回None
        """
        # 映射资源类型到节点标签
        type_mapping = {
            'core_resources': 'CoreResource',
            'intangible_resources': 'IntangibleResource',
            'tourism_resources': 'TourismResource'
        }
        
        source_label = type_mapping.get(source_type, source_type.replace('_resources', 'Resource'))
        target_label = type_mapping.get(target_type, target_type.replace('_resources', 'Resource'))
        
        query = """
        MATCH (a:%s {resource_id: $source_id})-[r:`邻近`]->(b:%s {resource_id: $target_id})
        RETURN r.distance_km as distance
        UNION
        MATCH (a:%s {resource_id: $source_id})<-[r:`邻近`]-(b:%s {resource_id: $target_id})
        RETURN r.distance_km as distance
        """ % (source_label, target_label, source_label, target_label)
        
        try:
            results = self.db.execute_query(query, {
                'source_id': source_id,
                'target_id': target_id
            })
            
            if results and len(results) > 0:
                return float(results[0]['distance'])
        except Exception as e:
            print(f"查询距离失败 {source_id}->{target_id}: {e}")
        
        return None
    
    def calculate_distances_from_existing_relations(self, resources1: List[Dict], 
                                                  resources2: List[Dict],
                                                  max_distance_km: float = 3.0) -> List[Dict]:
        """
        从已有邻近关系中计算距离，返回在阈值内的关系
        优化版：直接使用数据库中已计算好的距离
        """
        relationships = []
        stats = {
            'from_db': 0,
            'calculated': 0,
            'skipped': 0
        }
        
        print(f"从现有关系中获取 {len(resources1)} × {len(resources2)} 个资源间的距离...")
        
        for i, r1 in enumerate(resources1):
            # 进度显示
            if i % 10 == 0:
                print(f"  进度: {i}/{len(resources1)}")
            
            for r2 in resources2:
                # 避免与自己比较
                if r1['id'] == r2['id']:
                    continue
                
                # 1. 首先尝试从现有关系中获取距离
                distance = self.get_distance_from_existing_relation(
                    r1['id'], r2['id'], r1['type'], r2['type']
                )
                
                # 2. 如果有距离记录，直接使用
                if distance is not None:
                    stats['from_db'] += 1
                else:
                    # 3. 如果没有记录，计算新距离
                    stats['calculated'] += 1
                    distance = self.haversine_distance(
                        r1['lat'], r1['lon'],
                        r2['lat'], r2['lon']
                    )
                
                # 如果在阈值内，添加到关系
                if distance <= max_distance_km:
                    relationships.append({
                        'source_id': r1['id'],
                        'source_type': r1['type'].replace('Resource', '_resources'),
                        'target_id': r2['id'],
                        'target_type': r2['type'].replace('Resource', '_resources'),
                        'distance_km': round(distance, 2),
                        'source_name': r1['name'],
                        'target_name': r2['name'],
                        'same_district': r1['district'] == r2['district'],
                        'from_existing': distance is not None  # 标记是否来自现有关系
                    })
                else:
                    stats['skipped'] += 1
        
        print(f"  距离获取统计: {stats['from_db']}个来自数据库, {stats['calculated']}个重新计算, {stats['skipped']}个超出阈值")
        return relationships
    
    def generate_proximity_relations_optimized(self, max_distance_km: float = 1.0) -> List[Dict]:
        """
        优化版：生成所有资源间的"邻近"关系
        优先使用已有距离，避免重复计算
        """
        print(f"生成地理邻近关系（优化版，阈值: {max_distance_km}公里）...")
        print("="*60)
        
        # 1. 获取所有资源
        print("1. 获取资源数据...")
        core_resources = self.get_all_resources_with_coords("CoreResource")
        intangible_resources = self.get_all_resources_with_coords("IntangibleResource")
        tourism_resources = self.get_all_resources_with_coords("TourismResource")
        
        print(f"  核心文化资源: {len(core_resources)} 个")
        print(f"  非遗资源: {len(intangible_resources)} 个")
        print(f"  旅游资源: {len(tourism_resources)} 个")
        
        all_relationships = []
        
        # 2. 使用优化方法计算距离
        print(f"\n2. 计算资源邻近关系（优先使用已有距离）...")
        
        # 定义需要计算的关系组合
        resource_combinations = [
            ("核心文化资源", "核心文化资源", core_resources, core_resources),
            ("非遗资源", "非遗资源", intangible_resources, intangible_resources),
            ("旅游资源", "旅游资源", tourism_resources, tourism_resources),
            ("核心文化资源", "非遗资源", core_resources, intangible_resources),
            ("核心文化资源", "旅游资源", core_resources, tourism_resources),
            ("非遗资源", "旅游资源", intangible_resources, tourism_resources),
        ]
        
        for name1, name2, res1, res2 in resource_combinations:
            if res1 and res2:
                print(f"  {name1} ↔ {name2}...")
                relationships = self.calculate_distances_from_existing_relations(
                    res1, res2, max_distance_km
                )
                all_relationships.extend(relationships)
                print(f"    发现 {len(relationships)} 条邻近关系")
        
        # 3. 去重（与原有方法相同）
        print(f"\n3. 关系去重...")
        unique_relationships = []
        seen_pairs = set()
        
        for rel in all_relationships:
            pair_key = tuple(sorted([rel['source_id'], rel['target_id']]))
            if pair_key not in seen_pairs:
                seen_pairs.add(pair_key)
                unique_relationships.append(rel)
        
        print(f"  去重后: {len(unique_relationships)} 条关系")
        
        # 4. 统计现有关系使用情况
        print(f"\n4. 优化效果统计:")
        from_existing = sum(1 for r in unique_relationships if r.get('from_existing', False))
        newly_calculated = len(unique_relationships) - from_existing
        
        print(f"  使用现有关系: {from_existing} 条 ({from_existing/len(unique_relationships)*100:.1f}%)")
        print(f"  新计算关系: {newly_calculated} 条 ({newly_calculated/len(unique_relationships)*100:.1f}%)")
        
        return unique_relationships

def main():
    """主函数"""
    print("="*70)
    print("自动地理关系生成器")
    print("基于Haversine公式科学建立资源邻近关系")
    print("="*70)
    
    # 连接数据库
    try:
        db = Neo4jConnection()
        print("✓ Neo4j连接成功")
    except Exception as e:
        print(f"✗ Neo4j连接失败: {e}")
        return
    
    # 创建生成器
    generator = AutoRelationGenerator(db)
    
    # 用户选择距离阈值
    print(f"\n请选择邻近关系距离阈值:")
    print(f"  1. 步行可达 (1.0公里)")
    print(f"  2. 短途交通 (3.0公里)")
    print(f"  3. 同一区域 (5.0公里)")
    print(f"  4. 自定义距离")
    
    choice = input("\n请选择 (1-4): ").strip()
    
    if choice == '1':
        max_distance = 1.0
    elif choice == '2':
        max_distance = 3.0
    elif choice == '3':
        max_distance = 5.0
    elif choice == '4':
        try:
            max_distance = float(input("请输入距离阈值（公里）: "))
        except:
            max_distance = 3.0
            print(f"输入无效，使用默认值: {max_distance}公里")
    else:
        max_distance = 3.0
        print(f"使用默认值: {max_distance}公里")
    
    print(f"\n使用距离阈值: {max_distance}公里")
    
    # 生成关系
    relationships = generator.generate_proximity_relations(max_distance_km=max_distance)
    
    if not relationships:
        print("未生成任何关系")
        db.close()
        return
    
    # 分析关系质量
    generator.analyze_relation_quality(relationships)
    
    # 询问用户操作
    print(f"\n请选择后续操作:")
    print(f"  1. 仅保存到CSV文件")
    print(f"  2. 直接导入到Neo4j数据库")
    print(f"  3. 两者都执行")
    print(f"  4. 仅查看分析结果")
    
    action = input("\n请选择 (1-4): ").strip()
    
    if action in ['1', '3']:
        # 保存到CSV
        filename = f"auto_proximity_{max_distance}km.csv"
        csv_path = generator.save_relations_to_csv(relationships, filename)
        
        # 显示样本
        print(f"\nCSV文件前5条记录:")
        sample_df = pd.read_csv(csv_path)
        print(sample_df.head().to_string())
    
    if action in ['2', '3']:
        # 导入到Neo4j
        confirm = input(f"\n确认导入 {len(relationships)} 条关系到数据库? (y/n): ")
        if confirm.lower() == 'y':
            success_count = generator.import_relations_to_neo4j(relationships)
            
            # 验证导入效果
            if success_count > 0:
                print(f"\n验证导入效果...")
                query = """
                MATCH ()-[r:`邻近` {auto_generated: true}]->()
                RETURN count(r) as auto_relations
                """
                result = db.execute_query(query)
                if result:
                    print(f"  数据库中现有自动生成的关系: {result[0]['auto_relations']} 条")
    
    db.close()
    
    print(f"\n" + "="*70)
    print("自动关系生成完成！")
    print("="*70)

if __name__ == "__main__":
    main()