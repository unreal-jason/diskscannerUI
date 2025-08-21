import os
import time
from pathlib import Path
from PyQt6.QtCore import QThread, pyqtSignal
import threading


class ScannerThread(QThread):
    progress_updated = pyqtSignal(int, int, float)  # files_count, total_size, speed
    current_file_updated = pyqtSignal(str)  # current_file_path
    scan_finished = pyqtSignal(list, list)  # files, dirs
    
    def __init__(self, root_path):
        super().__init__()
        self.root_path = root_path
        self._stop_flag = threading.Event()
        self.files = []
        self.dirs = {}
        
    def stop(self):
        self._stop_flag.set()
        
    def run(self):
        try:
            self.scan_directory(self.root_path)
            
            # 排序文件
            self.files.sort(key=lambda x: x['size'], reverse=True)
            
            # 排序目录
            dir_list = []
            for path, size in self.dirs.items():
                dir_list.append({'path': path, 'size': size})
            dir_list.sort(key=lambda x: x['size'], reverse=True)
            
            self.scan_finished.emit(self.files, dir_list)
            
        except Exception as e:
            print(f"扫描错误: {e}")
            self.scan_finished.emit([], [])
    
    def scan_directory(self, root_path):
        files_count = 0
        total_size = 0
        last_update_time = time.time()
        last_count = 0
        
        for root, dirs, files in os.walk(root_path):
            if self._stop_flag.is_set():
                break
                
            current_dir_size = 0
            
            for file in files:
                if self._stop_flag.is_set():
                    break
                    
                file_path = os.path.join(root, file)
                self.current_file_updated.emit(file_path)
                try:
                    file_size = os.path.getsize(file_path)
                    self.files.append({
                        'path': file_path,
                        'size': file_size
                    })
                    
                    files_count += 1
                    total_size += file_size
                    current_dir_size += file_size
                    
                    # 更新进度（每0.5秒更新一次）
                    current_time = time.time()
                    if current_time - last_update_time >= 0.5:
                        elapsed = current_time - last_update_time
                        speed = (files_count - last_count) / elapsed if elapsed > 0 else 0
                        self.progress_updated.emit(files_count, total_size, speed)
                        last_update_time = current_time
                        last_count = files_count
                        
                except (OSError, IOError):
                    # 跳过无法访问的文件
                    continue
            
            # 记录目录大小
            self.dirs[root] = current_dir_size
            
        # 发送最终更新
        self.progress_updated.emit(files_count, total_size, 0)