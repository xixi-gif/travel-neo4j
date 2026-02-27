import pandas as pd
import re

def validate_study_data(df, resource_type):
    """通用研学数据验证"""
    errors = []
    
    # 根据资源类型设置必要列
    required_columns_map = {
        'study_cities': ['id', 'name', 'longitude', 'latitude'],
        'core_cultural_resources': ['id', 'name', 'longitude', 'latitude'],
        'intangible_cultural_resources': ['id', 'name', 'longitude', 'latitude', 'category'],
        'tourism_resources': ['id', 'name', 'longitude', 'latitude'],
        'study_activities': ['id', 'name', 'suitable_duration'],
        'study_themes': ['id', 'name', 'study_goal', 'suitable_duration'],
        'target_groups': ['id', 'group_name', 'age_range'],
        'relationships': ['source_type', 'source_id', 'target_type', 'target_id', 'relationship_type']
    }
    
    required_columns = required_columns_map.get(resource_type, [])
    
    # 检查必要列
    if required_columns:
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            errors.append(f"缺少必要列: {missing_columns}")
    
    # 检查重复ID
    if 'id' in df.columns:
        duplicate_ids = df[df.duplicated('id', keep=False)]
        if not duplicate_ids.empty:
            errors.append(f"重复的ID: {duplicate_ids['id'].unique().tolist()}")
    
    # 输出错误
    if errors:
        print(f"{resource_type} 数据验证失败:")
        for error in errors:
            print(f"  ✗ {error}")
        return False
    
    print(f"✓ {resource_type} 数据验证通过")
    return True