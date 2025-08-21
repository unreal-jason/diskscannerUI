import sys
import os
import shutil
from PyQt6.QtWidgets import (QApplication, QMainWindow, QVBoxLayout, QHBoxLayout, 
                             QWidget, QPushButton, QLineEdit, QProgressBar, 
                             QLabel, QFileDialog, QMessageBox, QTableWidget, 
                             QTableWidgetItem, QTabWidget, QHeaderView)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt6.QtGui import QFont, QIcon
from scanner_thread import ScannerThread
from utils import format_size


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("磁盘扫描器")
        self.setGeometry(100, 100, 1200, 800)
        
        self.init_ui()
        self.scanner_thread = None
        
    def init_ui(self):
        # 创建中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 主布局
        main_layout = QVBoxLayout(central_widget)
        
        # 路径选择区域
        path_layout = QHBoxLayout()
        
        self.path_label = QLabel("扫描路径:")
        self.path_input = QLineEdit()
        self.path_input.setPlaceholderText("请选择要扫描的目录...")
        
        self.browse_button = QPushButton("浏览...")
        self.browse_button.clicked.connect(self.browse_directory)
        
        path_layout.addWidget(self.path_label)
        path_layout.addWidget(self.path_input)
        path_layout.addWidget(self.browse_button)
        
        # 扫描控制区域
        control_layout = QHBoxLayout()
        
        self.scan_button = QPushButton("开始扫描")
        self.scan_button.clicked.connect(self.start_scan)
        
        self.stop_button = QPushButton("停止扫描")
        self.stop_button.clicked.connect(self.stop_scan)
        self.stop_button.setEnabled(False)
        
        self.export_button = QPushButton("导出CSV")
        self.export_button.clicked.connect(self.export_csv)
        self.export_button.setEnabled(False)
        
        control_layout.addWidget(self.scan_button)
        control_layout.addWidget(self.stop_button)
        control_layout.addWidget(self.export_button)
        control_layout.addStretch()
        
        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        
        # 状态标签
        self.status_label = QLabel("就绪")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        # 当前扫描文件标签
        self.current_file_label = QLabel("当前扫描文件: 无")
        self.current_file_label.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.current_file_label.setWordWrap(True)
        
        # 创建标签页
        self.tab_widget = QTabWidget()
        
        # 文件结果标签页
        self.files_tab = QWidget()
        self.init_files_tab()
        
        # 目录结果标签页
        self.dirs_tab = QWidget()
        self.init_dirs_tab()
        
        self.tab_widget.addTab(self.files_tab, "文件")
        self.tab_widget.addTab(self.dirs_tab, "目录")
        
        # 添加到主布局
        main_layout.addLayout(path_layout)
        main_layout.addLayout(control_layout)
        main_layout.addWidget(self.progress_bar)
        main_layout.addWidget(self.status_label)
        main_layout.addWidget(self.current_file_label)
        main_layout.addWidget(self.tab_widget)
        
    def init_files_tab(self):
        layout = QVBoxLayout(self.files_tab)
        
        # 文件表格
        self.files_table = QTableWidget()
        self.files_table.setColumnCount(4)
        self.files_table.setHorizontalHeaderLabels(["排名", "文件大小", "文件路径", "操作"])
        
        # 精确设置列宽比例
        self.files_table.setColumnWidth(0, 40)   # 排名列更窄
        self.files_table.setColumnWidth(1, 100)  # 文件大小列
        self.files_table.setColumnWidth(3, 65)   # 操作列固定宽度（图标按钮）
        self.files_table.horizontalHeader().setStretchLastSection(False)
        self.files_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)  # 路径列自动拉伸
        
        layout.addWidget(self.files_table)
        
    def init_dirs_tab(self):
        layout = QVBoxLayout(self.dirs_tab)
        
        # 目录表格
        self.dirs_table = QTableWidget()
        self.dirs_table.setColumnCount(4)
        self.dirs_table.setHorizontalHeaderLabels(["排名", "目录大小", "目录路径", "操作"])
        
        # 精确设置列宽比例
        self.dirs_table.setColumnWidth(0, 40)   # 排名列更窄
        self.dirs_table.setColumnWidth(1, 100)  # 目录大小列
        self.dirs_table.setColumnWidth(3, 65)   # 操作列固定宽度（图标按钮）
        self.dirs_table.horizontalHeader().setStretchLastSection(False)
        self.dirs_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)  # 路径列自动拉伸
        
        layout.addWidget(self.dirs_table)
        
    def browse_directory(self):
        directory = QFileDialog.getExistingDirectory(self, "选择扫描目录")
        if directory:
            self.path_input.setText(directory)
            
    def start_scan(self):
        path = self.path_input.text().strip()
        if not path:
            QMessageBox.warning(self, "警告", "请先选择扫描路径！")
            return
            
        if not os.path.exists(path):
            QMessageBox.warning(self, "警告", "路径不存在！")
            return
            
        # 重置界面
        self.files_table.setRowCount(0)
        self.dirs_table.setRowCount(0)
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)  # 不确定进度
        self.scan_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        self.export_button.setEnabled(False)
        self.status_label.setText("正在扫描...")
        
        # 启动扫描线程
        self.scanner_thread = ScannerThread(path)
        self.scanner_thread.progress_updated.connect(self.update_progress)
        self.scanner_thread.current_file_updated.connect(self.update_current_file)
        self.scanner_thread.scan_finished.connect(self.scan_complete)
        self.scanner_thread.start()
        
    def stop_scan(self):
        if self.scanner_thread and self.scanner_thread.isRunning():
            self.scanner_thread.stop()
            self.scanner_thread.quit()
            self.scanner_thread.wait()
            
    def update_progress(self, files_count, total_size, speed):
        self.status_label.setText(
            f"已扫描: {files_count} 个文件, 总大小: {format_size(total_size)}, 速度: {speed:.0f} 文件/秒"
        )
        
    def update_current_file(self, file_path):
        """更新当前扫描文件显示"""
        # 显示文件名的最后部分以避免路径过长
        file_name = os.path.basename(file_path)
        self.current_file_label.setText(f"当前扫描文件: {file_name}")
        # 设置工具提示显示完整路径
        self.current_file_label.setToolTip(file_path)
        
    def scan_complete(self, files, dirs):
        self.progress_bar.setVisible(False)
        self.scan_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.export_button.setEnabled(True)
        self.status_label.setText(f"扫描完成！共发现 {len(files)} 个文件")
        self.current_file_label.setText("当前扫描文件: 扫描完成")
        
        # 保存结果用于导出
        self.current_files = files
        self.current_dirs = dirs
        
        # 显示结果
        self.display_files(files)
        self.display_dirs(dirs)
        
    def display_files(self, files):
        self.files_table.setRowCount(min(len(files), 100))  # 最多显示100个
        
        for i, file_info in enumerate(files[:100]):
            self.files_table.setItem(i, 0, QTableWidgetItem(str(i + 1)))
            self.files_table.setItem(i, 1, QTableWidgetItem(format_size(file_info['size'])))
            self.files_table.setItem(i, 2, QTableWidgetItem(file_info['path']))
            
            # 添加删除图标按钮（居中布局）
            container_widget = QWidget()
            layout = QHBoxLayout(container_widget)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
            
            delete_button = QPushButton()
            delete_button.setIcon(self.style().standardIcon(self.style().StandardPixmap.SP_TrashIcon))
            delete_button.setFixedSize(30, 30)
            delete_button.setToolTip("删除文件")
            delete_button.clicked.connect(lambda checked, row=i: self.delete_file_row(row))
            
            layout.addWidget(delete_button)
            self.files_table.setCellWidget(i, 3, container_widget)
        
    def display_dirs(self, dirs):
        self.dirs_table.setRowCount(min(len(dirs), 100))  # 最多显示100个
        
        for i, dir_info in enumerate(dirs[:100]):
            self.dirs_table.setItem(i, 0, QTableWidgetItem(str(i + 1)))
            self.dirs_table.setItem(i, 1, QTableWidgetItem(format_size(dir_info['size'])))
            self.dirs_table.setItem(i, 2, QTableWidgetItem(dir_info['path']))
            
            # 添加删除图标按钮（居中布局）
            container_widget = QWidget()
            layout = QHBoxLayout(container_widget)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
            
            delete_button = QPushButton()
            delete_button.setIcon(self.style().standardIcon(self.style().StandardPixmap.SP_TrashIcon))
            delete_button.setFixedSize(30, 30)
            delete_button.setToolTip("删除目录")
            delete_button.clicked.connect(lambda checked, row=i: self.delete_dir_row(row))
            
            layout.addWidget(delete_button)
            self.dirs_table.setCellWidget(i, 3, container_widget)
        
    def delete_file_row(self, row):
        """删除文件行"""
        if row < 0 or row >= self.files_table.rowCount():
            return
            
        file_path = self.files_table.item(row, 2).text()
        reply = QMessageBox.question(
            self, '确认删除', 
            f'确定要删除文件：\n{file_path}\n\n此操作不可恢复！',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            try:
                os.remove(file_path)
                self.files_table.removeRow(row)
                QMessageBox.information(self, "成功", "文件已删除！")
            except Exception as e:
                QMessageBox.warning(self, "错误", f"删除失败: {str(e)}")
    
    def delete_dir_row(self, row):
        """删除目录行"""
        if row < 0 or row >= self.dirs_table.rowCount():
            return
            
        dir_path = self.dirs_table.item(row, 2).text()
        reply = QMessageBox.question(
            self, '确认删除', 
            f'确定要删除目录：\n{dir_path}\n\n此操作将删除目录及其所有内容，不可恢复！',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            try:
                import shutil
                shutil.rmtree(dir_path)
                self.dirs_table.removeRow(row)
                QMessageBox.information(self, "成功", "目录已删除！")
            except Exception as e:
                QMessageBox.warning(self, "错误", f"删除失败: {str(e)}")

    def export_csv(self):
        if not hasattr(self, 'current_files') or not hasattr(self, 'current_dirs'):
            return
            
        file_path, _ = QFileDialog.getSaveFileName(
            self, "保存CSV文件", "", "CSV文件 (*.csv)"
        )
        
        if file_path:
            try:
                from utils import save_to_csv, save_dirs_to_csv
                save_to_csv(self.current_files, file_path)
                save_dirs_to_csv(self.current_dirs, file_path.replace('.csv', '_dirs.csv'))
                QMessageBox.information(self, "成功", "CSV文件已导出！")
            except Exception as e:
                QMessageBox.warning(self, "错误", f"导出失败: {str(e)}")
                
    def closeEvent(self, event):
        if self.scanner_thread and self.scanner_thread.isRunning():
            self.scanner_thread.stop()
            self.scanner_thread.quit()
            self.scanner_thread.wait()
        event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())