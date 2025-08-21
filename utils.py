import csv
from typing import List, Dict


def format_size(size_bytes: int) -> str:
    """格式化文件大小显示"""
    if size_bytes == 0:
        return "0 B"
    
    # 处理负数情况
    if size_bytes < 0:
        return "0 B"
    
    size_names = ["B", "KB", "MB", "GB", "TB", "PB"]
    i = 0
    size = abs(size_bytes)
    while size >= 1024 and i < len(size_names) - 1:
        size /= 1024.0
        i += 1
    
    return f"{size:.2f} {size_names[i]}"


def save_to_csv(files: List[Dict], filename: str):
    """保存文件列表到CSV"""
    with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(['排名', '文件大小(字节)', '文件大小(格式化)', '文件路径'])
        
        for i, file_info in enumerate(files, 1):
            writer.writerow([
                i,
                file_info['size'],
                format_size(file_info['size']),
                file_info['path']
            ])


def save_dirs_to_csv(dirs: List[Dict], filename: str):
    """保存目录列表到CSV"""
    with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(['排名', '目录大小(字节)', '目录大小(格式化)', '目录路径'])
        
        for i, dir_info in enumerate(dirs, 1):
            writer.writerow([
                i,
                dir_info['size'],
                format_size(dir_info['size']),
                dir_info['path']
            ])