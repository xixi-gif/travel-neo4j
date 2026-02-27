import pandas as pd
import csv
from pathlib import Path

def safe_read_csv(file_path, encodings=('utf-8', 'gbk', 'latin1')):
    """安全读取CSV文件"""
    file_path = Path(file_path)
    if not file_path.exists():
        print(f"✗ 文件不存在: {file_path}")
        return None
    
    for encoding in encodings:
        try:
            df = pd.read_csv(file_path, encoding=encoding, quoting=csv.QUOTE_MINIMAL, on_bad_lines='skip')
            print(f"✓ 成功读取 {file_path.name} ({encoding}编码): {len(df)} 行")
            return df
        except UnicodeDecodeError:
            continue
        except Exception as e:
            print(f"✗ 读取 {file_path.name} 失败: {e}")
            return None
    
    print(f"✗ 无法读取文件: {file_path.name}，尝试了所有编码")
    return None