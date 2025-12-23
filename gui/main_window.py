import sys
import yaml
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QFileDialog, QMessageBox, QPushButton, QLabel, QTextEdit, QVBoxLayout, QHBoxLayout, QWidget, QProgressBar, QTableWidget, QTableWidgetItem, QComboBox, QTabWidget, QDialog, QRadioButton, QButtonGroup, QGroupBox
)
from PyQt5.QtGui import QDoubleValidator
from PyQt5.QtCore import QThread, pyqtSignal, QTimer, Qt
from service.duplicate_checker import DuplicateChecker
from service.excel_handler import ExcelHandler
from service.quality_checker import QualityChecker
from service.consistency_checker import ConsistencyChecker
from models.embedding_base import get_embedding_model
from models.model_manager import ModelManager
import pandas as pd
import os
import socket
import uuid
import shutil
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding
import base64
from PyQt5.QtGui import QClipboard
from service.config_manager import ConfigManager
from service.utils import TextUtils, logger, ErrorHandler

LICENSE_PATH = "license.yaml"
PUBLIC_KEY_PATH = "public_key.pem"  # 请将公钥文件放在根目录

# 初始化配置管理器
config_manager = ConfigManager()
data_columns = config_manager.get_data_columns()

# 从配置中获取Excel列名常量
EXCEL_COLUMNS = data_columns['all']

def get_device_info():
    device_name = socket.gethostname()
    mac = ':'.join(['{:02x}'.format((uuid.getnode() >> ele) & 0xff) for ele in range(40, -1, -8)])
    return device_name, mac

def verify_license(license_path, public_key_path, device_name, mac):
    if not os.path.exists(license_path) or not os.path.exists(public_key_path):
        return False, "未找到license或公钥文件"
    with open(license_path, "r", encoding="utf-8") as f:
        lic = yaml.safe_load(f)
    data = f"{lic['device_name']}|{lic['expire']}|{lic['mac']}"
    signature = base64.b64decode(lic['signature'])
    with open(public_key_path, "rb") as f:
        public_key = serialization.load_pem_public_key(f.read())
    try:
        public_key.verify(
            signature,
            data.encode(),
            padding.PKCS1v15(),
            hashes.SHA256()
        )
        if lic['device_name'] != device_name:
            return False, "设备名称不匹配"
        if lic['mac'] != mac:
            return False, "MAC地址不匹配"
        # 可加有效期校验
        return True, lic
    except Exception as e:
        return False, f"license校验失败: {e}"

class ModelDownloadThread(QThread):
    progress = pyqtSignal(str)
    progress_percent = pyqtSignal(int)
    finished = pyqtSignal(bool, str)

    def __init__(self, model_path, model_type):
        super().__init__()
        self.model_path = model_path
        self.model_type = model_type

    def run(self):
        try:
            def progress_callback(message):
                self.progress.emit(message)
                # 根据消息内容设置进度百分比
                if "初始化" in message:
                    self.progress_percent.emit(10)
                elif "下载模型文件" in message:
                    self.progress_percent.emit(30)
                elif "加载模型" in message:
                    self.progress_percent.emit(80)
                elif "下载完成" in message:
                    self.progress_percent.emit(100)
            
            ModelManager.download_model(self.model_path, self.model_type, progress_callback)
            self.finished.emit(True, "模型下载完成")
        except Exception as e:
            self.finished.emit(False, f"模型下载失败: {str(e)}")

class ModelCheckThread(QThread):
    progress = pyqtSignal(str)
    finished = pyqtSignal(dict)

    def __init__(self):
        super().__init__()

    def run(self):
        try:
            self.progress.emit("正在检查模型配置...")
            # 使用ConfigManager获取配置
            config = config_manager.config
            
            model_type = config.get("model_type", "BAAI/bge-large-zh-v1.5")
            model_path = config.get("model_path", "BAAI/bge-large-zh-v1.5")
            mode = config.get("mode", "local")
            
            status_info = {
                "model_type": model_type,
                "model_path": model_path,
                "mode": mode,
                "is_downloaded": False,
                "error": None
            }
            
            if mode == "local":
                self.progress.emit("正在检查本地模型...")
                try:
                    status_info["is_downloaded"] = ModelManager.check_model_exists(model_path, model_type)
                    if status_info["is_downloaded"]:
                        self.progress.emit("模型已下载")
                    else:
                        self.progress.emit("模型未下载")
                except Exception as e:
                    status_info["error"] = str(e)
                    self.progress.emit(f"检查失败: {str(e)}")
            else:
                self.progress.emit("API模式，跳过本地检查")
            
            self.finished.emit(status_info)
        except Exception as e:
            self.progress.emit(f"配置读取失败: {str(e)}")
            self.finished.emit({"error": str(e)})

class DuplicateCheckThread(QThread):
    finished = pyqtSignal(object, str)  # 结果和状态信息
    progress = pyqtSignal(int, str)     # 进度百分比, 文本

    def __init__(self, data):
        super().__init__()
        self.data = data

    def run(self):
        try:
            # 检查必要的列是否存在
            required_columns = data_columns['required']
            
            missing_columns = [col for col in required_columns if col not in self.data.columns]
            if missing_columns:
                self.finished.emit(None, f"数据格式错误：缺少必要列：{', '.join(missing_columns)}")
                return
            
            # 加载模型，添加异常处理
            try:
                model = get_embedding_model()
            except Exception as e:
                self.finished.emit(None, f"加载语义模型失败: {str(e)}")
                return
            # 预估检测时间（分组优化版）
            df = []
            for idx, row in self.data.iterrows():
                for col_opinion, col_officer in data_columns['officer_columns_map'].items():
                    try:
                        if pd.notna(row[col_opinion]):
                            officer_role = col_officer.replace("面试官", "角色")
                            # 安全访问列，防止KeyError
                            file_number = row.get("应聘档案编号", "未知编号")
                            candidate_name = row.get("候选人姓名", "未知姓名")
                            dept = row.get("招聘部门", "未知部门")
                            officer_name = row.get(col_officer, "未知面试官") if pd.notna(row.get(col_officer)) else "未知面试官"
                            
                            df.append({
                                "应聘档案编号": file_number,
                                "候选人姓名": candidate_name,
                                "招聘部门": dept,
                                "面试官姓名": officer_name,
                                "面试官角色": officer_role,
                                "面试意见": row[col_opinion]
                            })
                    except Exception as e:
                        # 处理单个记录的错误，继续处理其他记录
                        continue
            
            if not df:
                self.finished.emit({"self_copy": None, "other_copy": None}, "没有找到有效的面试意见数据")
                return
            
            df = pd.DataFrame(df)
            
            # 1. 同一面试官，不同候选人
            total_self = 0
            try:
                grouped_by_officer = df.groupby("面试官姓名")
                for officer, group in grouped_by_officer:
                    m = len(group)
                    if m > 1:
                        total_self += m * (m - 1) // 2
            except Exception:
                pass
                
            # 2. 同一候选人，不同面试官
            total_other = 0
            try:
                grouped_by_candidate = df.groupby("候选人姓名")
                for candidate, group in grouped_by_candidate:
                    n = len(group)
                    if n > 1:
                        total_other += n * (n - 1) // 2
            except Exception:
                pass
                
            total = total_self + total_other if (total_self + total_other) > 0 else 1
            self.progress.emit(0, f"查重进度：0/{total}")
            
            # 调用DuplicateChecker进行查重
            results = DuplicateChecker.check_duplicates(self.data, model, progress_callback=self.update_progress)
            self.finished.emit(results, "查重完成")
        except Exception as e:
            self.finished.emit(None, f"查重失败: {str(e)}")

    def update_progress(self, current, total):
        percent = int(current / total * 100)
        self.progress.emit(percent, f"查重进度：{current}/{total}")

class QualityCheckThread(QThread):
    progress = pyqtSignal(int, str)     # 进度百分比, 文本
    finished = pyqtSignal(object, str)  # 结果和状态信息
    
    def __init__(self, data, position_type, use_semantic, custom_keywords_path=None):
        super().__init__()
        self.data = data
        self.position_type = position_type
        self.use_semantic = use_semantic
        self.custom_keywords_path = custom_keywords_path

    def run(self):
        try:
            # 检查必要的列是否存在（只检查两轮专业面试）
            required_columns = [
                "应聘档案编号",
                "候选人姓名",
                "招聘部门",
                "专业面试1-综合评价意见",
                "专业面试2-综合评价意见"
            ]
            
            missing_columns = [col for col in required_columns if col not in self.data.columns]
            if missing_columns:
                self.finished.emit(None, f"数据格式错误：缺少必要列：{', '.join(missing_columns)}")
                return
            
            # 检查是否有专业面试意见数据
            has_opinion_data = False
            for col in data_columns['professional_opinion_columns']:
                if not self.data[col].isna().all():
                    has_opinion_data = True
                    break
            
            if not has_opinion_data:
                self.finished.emit(None, "没有找到有效的面试意见数据进行质量检核")
                return
            
            # 初始化模型（如果需要）
            model = None
            if self.use_semantic:
                try:
                    model = get_embedding_model()
                except Exception as e:
                    self.finished.emit(None, f"加载语义模型失败: {str(e)}")
                    return
            
            # 创建QualityChecker实例并执行质量检核
            checker = QualityChecker(custom_keywords_path=self.custom_keywords_path)
            
            # 合并两个专业面试意见列的检查结果
            all_results = []
            interview_columns = data_columns['professional_opinion_columns']
            
            # 为每个面试意见列批量处理
            for col in interview_columns:
                # 筛选出有该面试意见的记录
                non_na_data = self.data.dropna(subset=[col])
                if not non_na_data.empty:
                    # 批量处理该列的所有记录
                    result = checker.check_quality(
                        non_na_data,
                        opinion_column=col,
                        position_type=self.position_type,
                        use_semantic=self.use_semantic
                    )
                    
                    # 提取检核结果
                    for idx, row in result.iterrows():
                        all_results.append({
                            '应聘档案编号': row['应聘档案编号'],
                            '候选人姓名': row['候选人姓名'],
                            '招聘部门': row['招聘部门'],
                            '面试类型': col,
                            '面试意见': row[col],
                            '质量检核结果': row['质量检核结果'],
                            '评价': row['评价'],
                            '关键词匹配': row['关键词匹配'],
                            '强相关关键词匹配': row['强相关关键词匹配']
                        })
            
            # 将所有结果转换为DataFrame
            results = pd.DataFrame(all_results)
            self.finished.emit(results, "质量检核完成")
        except Exception as e:
            self.finished.emit(None, f"质量检核失败: {str(e)}")

class ConsistencyCheckThread(QThread):
    progress = pyqtSignal(int, str)     # 进度百分比, 文本
    finished = pyqtSignal(object, str)  # 结果和状态信息
    
    def __init__(self, data):
        super().__init__()
        self.data = data

    def run(self):
        try:
            # 检查必要的列是否存在
            required_columns = [
                "应聘档案编号",
                "候选人姓名",
                "招聘部门",
                "专业面试1-综合评价意见",
                "专业面试1-综合评价结论",
                "专业面试2-综合评价意见",
                "专业面试2-综合评价结论",
                "业务主管面试-综合评价意见",
                "业务主管面试-综合评价结论"
            ]
            
            missing_columns = [col for col in required_columns if col not in self.data.columns]
            if missing_columns:
                self.finished.emit(None, f"数据格式错误：缺少必要列：{', '.join(missing_columns)}")
                return
            
            # 创建ConsistencyChecker实例并执行一致性检查
            checker = ConsistencyChecker()
            
            # 执行一致性检查
            result = checker.run_check(self.data)
            
            if result['success']:
                self.finished.emit(result['result_df'], "一致性检查完成")
            else:
                self.finished.emit(None, f"一致性检查失败: {result.get('error', '未知错误')}")
        except Exception as e:
            self.finished.emit(None, f"一致性检查失败: {str(e)}")

class LicenseInfoDialog(QDialog):
    def __init__(self, info_text, parent=None):
        super().__init__(parent)
        self.setWindowTitle("首次使用需授权")
        layout = QVBoxLayout(self)
        label = QLabel("未检测到有效license，请联系作者韩观振 h00445028，获取授权。\n\n请复制下方信息发送给作者：")
        layout.addWidget(label)
        self.text_edit = QTextEdit()
        self.text_edit.setReadOnly(True)
        self.text_edit.setText(info_text)
        layout.addWidget(self.text_edit)
        btn_layout = QHBoxLayout()
        copy_btn = QPushButton("一键复制")
        copy_btn.clicked.connect(self.copy_text)
        btn_layout.addWidget(copy_btn)
        ok_btn = QPushButton("确定")
        ok_btn.clicked.connect(self.accept)
        btn_layout.addWidget(ok_btn)
        layout.addLayout(btn_layout)

    def copy_text(self):
        clipboard = QApplication.clipboard()
        clipboard.setText(self.text_edit.toPlainText())

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("2012实验室面试意见查重工具")
        # 设置窗口为屏幕分辨率的80%宽、50%高
        screen = QApplication.primaryScreen().geometry()
        width = int(screen.width() * 0.8)
        height = int(screen.height() * 0.5)
        self.setGeometry(
            (screen.width() - width) // 2,
            (screen.height() - height) // 2,
            width,
            height
        )
        self.data = None
        self.results = None
        self.download_thread = None
        self.check_thread = None
        self.duplicate_thread = None
        self.license_info = None
        self.init_ui()
        self.check_license_and_prompt()
        QTimer.singleShot(100, self.delayed_model_check)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("2012实验室面试意见处理工具")
        # 设置窗口为屏幕分辨率的80%宽、50%高
        screen = QApplication.primaryScreen().geometry()
        width = int(screen.width() * 0.8)
        height = int(screen.height() * 0.5)
        self.setGeometry(
            (screen.width() - width) // 2,
            (screen.height() - height) // 2,
            width,
            height
        )
        self.data = None
        self.results = None
        self.quality_results = None
        self.consistency_results = None
        self.download_thread = None
        self.check_thread = None
        self.duplicate_thread = None
        self.quality_thread = None
        self.license_info = None
        # 初始化质量检核相关变量
        self.position_type = "AI"  # 默认AI岗位
        self.use_semantic = True   # 默认使用语义相似度检核
        self.custom_keywords_path = None
        self.init_ui()
        self.check_license_and_prompt()
        QTimer.singleShot(100, self.delayed_model_check)

    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)

        # 授权信息与导入按钮区域
        license_layout = QHBoxLayout()
        self.license_info_label = QLabel("授权状态：未激活")
        license_layout.addWidget(self.license_info_label)
        self.import_license_btn = QPushButton("导入license")
        self.import_license_btn.clicked.connect(self.import_license)
        license_layout.addWidget(self.import_license_btn)
        license_layout.addStretch()
        layout.addLayout(license_layout)

        # 模型状态区域
        model_group = QWidget()
        model_layout = QVBoxLayout(model_group)
        
        # 模型信息显示
        self.model_info_label = QLabel("模型信息: 正在检查...")
        model_layout.addWidget(self.model_info_label)
        
        # 模型状态显示
        self.model_status_label = QLabel("模型状态: 检查中...")
        model_layout.addWidget(self.model_status_label)
        
        # 下载按钮
        self.download_btn = QPushButton("下载部署模型")
        self.download_btn.clicked.connect(self.download_model)
        self.download_btn.setEnabled(False)
        model_layout.addWidget(self.download_btn)
        
        # 下载进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setRange(0, 100)
        model_layout.addWidget(self.progress_bar)
        
        layout.addWidget(model_group)

        # 操作按钮区域
        button_layout = QHBoxLayout()
        
        self.import_btn = QPushButton("导入Excel")
        self.import_btn.clicked.connect(self.import_excel)
        button_layout.addWidget(self.import_btn)
        
        layout.addLayout(button_layout)

        # 状态显示
        self.status_label = QLabel("")
        layout.addWidget(self.status_label)

        # 添加选项卡
        self.tab_widget = QTabWidget()
        
        # 查重选项卡
        self.duplicate_tab = QWidget()
        duplicate_layout = QVBoxLayout(self.duplicate_tab)
        
        # 查重操作按钮
        duplicate_btn_layout = QHBoxLayout()
        self.check_btn = QPushButton("查重")
        self.check_btn.clicked.connect(self.check_duplicates)
        self.check_btn.setEnabled(False)
        duplicate_btn_layout.addWidget(self.check_btn)
        
        self.export_btn = QPushButton("导出结果")
        self.export_btn.clicked.connect(self.export_results)
        self.export_btn.setEnabled(False)
        duplicate_btn_layout.addWidget(self.export_btn)
        duplicate_btn_layout.addStretch()
        duplicate_layout.addLayout(duplicate_btn_layout)
        
        # 查重结果类型选择
        self.result_type_combo = QComboBox()
        self.result_type_combo.addItems(["面试官拷贝自己对不同应聘人的意见", "面试官拷贝其他面试官意见"])
        self.result_type_combo.currentIndexChanged.connect(self.on_result_type_changed)
        self.result_type_combo.setVisible(False)
        duplicate_layout.addWidget(self.result_type_combo)
        
        # 查重结果显示
        self.duplicate_table = QTableWidget()
        self.duplicate_table.setEditTriggers(QTableWidget.NoEditTriggers)
        duplicate_layout.addWidget(self.duplicate_table)
        
        # 质量检核选项卡
        self.quality_tab = QWidget()
        self.setup_quality_tab()
        
        # 一致性检查选项卡
        self.consistency_tab = QWidget()
        self.setup_consistency_tab()
        
        # 添加选项卡到选项卡控件
        self.tab_widget.addTab(self.duplicate_tab, "面试意见查重")
        self.tab_widget.addTab(self.quality_tab, "面试意见质量检核")
        self.tab_widget.addTab(self.consistency_tab, "面试意见一致性检查")
        
        layout.addWidget(self.tab_widget)

        # 添加关于按钮
        about_btn = QPushButton("关于")
        about_btn.clicked.connect(self.show_about)
        layout.addWidget(about_btn)

    def delayed_model_check(self):
        """延迟检查模型状态，避免界面还没显示就开始检查"""
        self.download_btn.setEnabled(False)  # 检查期间禁用下载按钮，防止误操作
        self.check_thread = ModelCheckThread()
        self.check_thread.progress.connect(self.update_check_progress)
        self.check_thread.finished.connect(self.on_model_check_finished)
        self.check_thread.start()

    def update_check_progress(self, message):
        """更新检查进度"""
        self.model_status_label.setText(f"模型状态: {message}")


        

    
    def on_model_check_finished(self, status_info):
        """模型检查完成回调"""
        if "error" in status_info and status_info["error"]:
            self.model_info_label.setText("模型信息: 配置读取失败")
            self.model_status_label.setText(f"模型状态: 错误 - {status_info['error']}")
            self.download_btn.setEnabled(False)
            self.check_btn.setEnabled(False)
            return
        
        model_type = status_info["model_type"]
        mode = status_info["mode"]
        is_downloaded = status_info["is_downloaded"]
        
        self.model_info_label.setText(f"模型信息: {model_type} ({mode}模式)")
        
        if mode == "local":
            if is_downloaded:
                self.model_status_label.setText("模型状态: 已下载部署")
                self.download_btn.setEnabled(False)
                self.check_btn.setEnabled(True)
            else:
                self.model_status_label.setText("模型状态: 未下载，请先下载部署")
                self.download_btn.setEnabled(True)
                self.check_btn.setEnabled(False)
        else:
            self.model_status_label.setText("模型状态: API模式")
            self.download_btn.setEnabled(False)
            self.check_btn.setEnabled(True)

    def download_model(self):
        """下载模型"""
        try:
            with open("config.yaml", "r", encoding="utf-8") as f:
                config = yaml.safe_load(f)
            
            model_path = config.get("model_path", "BAAI/bge-large-zh-v1.5")
            model_type = config.get("model_type", "BAAI/bge-large-zh-v1.5")
            
            self.download_btn.setEnabled(False)
            self.progress_bar.setVisible(True)
            self.progress_bar.setValue(0)
            self.model_status_label.setText("模型状态: 正在下载...")
            
            self.download_thread = ModelDownloadThread(model_path, model_type)
            self.download_thread.progress.connect(self.update_download_progress)
            self.download_thread.progress_percent.connect(self.update_download_percent)
            self.download_thread.finished.connect(self.on_download_finished)
            self.download_thread.start()
            
        except Exception as e:
            QMessageBox.warning(self, "错误", f"启动下载失败: {str(e)}")
            self.download_btn.setEnabled(True)
            self.progress_bar.setVisible(False)
            self.model_status_label.setText("模型状态: 下载启动失败")

    def update_download_progress(self, message):
        """更新下载进度文本"""
        self.status_label.setText(message)
        self.model_status_label.setText(f"模型状态: {message}")

    def update_download_percent(self, percent):
        """更新下载进度百分比"""
        self.progress_bar.setValue(percent)

    def on_download_finished(self, success, message):
        """下载完成回调"""
        self.progress_bar.setVisible(False)
        self.download_btn.setEnabled(False)
        
        if success:
            QMessageBox.information(self, "成功", message)
            self.model_status_label.setText("模型状态: 已下载部署")
            self.delayed_model_check()  # 重新检查模型状态
        else:
            QMessageBox.warning(self, "失败", message)
            self.download_btn.setEnabled(True)
            self.model_status_label.setText(f"模型状态: 下载失败: {message}")

    def setup_quality_tab(self):
        """设置质量检核选项卡"""
        layout = QVBoxLayout(self.quality_tab)
        
        # 质量检核设置区域
        settings_layout = QVBoxLayout()
        
        # 岗位类型选择 - 使用QButtonGroup确保互斥
        position_layout = QHBoxLayout()
        position_label = QLabel("岗位类型：")
        position_layout.addWidget(position_label)
        
        # 创建岗位类型按钮组
        self.position_group = QButtonGroup(self)
        self.position_ai_radio = QRadioButton("AI岗位")
        self.position_ai_radio.setChecked(True)
        self.position_group.addButton(self.position_ai_radio)
        self.position_group.setId(self.position_ai_radio, 1)
        
        self.position_other_radio = QRadioButton("其他岗位")
        self.position_group.addButton(self.position_other_radio)
        self.position_group.setId(self.position_other_radio, 2)
        
        # 连接信号
        self.position_ai_radio.toggled.connect(lambda checked: checked and self.on_position_type_changed("AI"))
        self.position_other_radio.toggled.connect(lambda checked: checked and self.on_position_type_changed("Other"))
        
        position_layout.addWidget(self.position_ai_radio)
        position_layout.addWidget(self.position_other_radio)
        position_layout.addStretch()
        settings_layout.addLayout(position_layout)
        
        # 语义相似度设置 - 使用QButtonGroup确保互斥
        semantic_layout = QHBoxLayout()
        
        # 创建语义检核按钮组
        self.semantic_group = QButtonGroup(self)
        self.semantic_checkbox = QRadioButton("使用语义相似度检核")
        self.semantic_checkbox.setChecked(True)
        self.semantic_group.addButton(self.semantic_checkbox)
        self.semantic_group.setId(self.semantic_checkbox, 1)
        
        self.keyword_only_checkbox = QRadioButton("仅使用关键词匹配")
        self.semantic_group.addButton(self.keyword_only_checkbox)
        self.semantic_group.setId(self.keyword_only_checkbox, 2)
        
        # 连接信号 - 只在选中时触发
        self.semantic_checkbox.toggled.connect(self.on_use_semantic_changed)
        self.keyword_only_checkbox.toggled.connect(self.on_use_semantic_changed)
        
        semantic_layout.addWidget(self.semantic_checkbox)
        semantic_layout.addWidget(self.keyword_only_checkbox)
        semantic_layout.addStretch()
        settings_layout.addLayout(semantic_layout)
        
        # 关键词库管理区域
        keywords_group = QGroupBox("关键词库管理")
        keywords_group_layout = QVBoxLayout()
        
        # 关键词库操作按钮
        keywords_btn_layout = QHBoxLayout()
        self.load_default_keywords_btn = QPushButton("查看默认关键词库")
        self.load_default_keywords_btn.clicked.connect(self.load_default_keywords_for_quality)
        keywords_btn_layout.addWidget(self.load_default_keywords_btn)
        
        self.edit_keywords_btn = QPushButton("编辑关键词库")
        self.edit_keywords_btn.clicked.connect(self.edit_keywords_for_quality)
        keywords_btn_layout.addWidget(self.edit_keywords_btn)
        
        keywords_btn_layout.addStretch()
        keywords_group_layout.addLayout(keywords_btn_layout)
        
        # 关键词库状态标签
        self.keywords_status_label = QLabel("使用默认关键词库")
        keywords_group_layout.addWidget(self.keywords_status_label)
        
        keywords_group.setLayout(keywords_group_layout)
        settings_layout.addWidget(keywords_group)
        
        settings_widget = QWidget()
        settings_widget.setLayout(settings_layout)
        layout.addWidget(settings_widget)
        
        # 操作按钮
        btn_layout = QHBoxLayout()
        self.quality_check_btn = QPushButton("开始检核")
        self.quality_check_btn.clicked.connect(self.check_quality)
        self.quality_check_btn.setEnabled(False)
        btn_layout.addWidget(self.quality_check_btn)
        
        self.quality_export_btn = QPushButton("导出结果")
        self.quality_export_btn.clicked.connect(self.export_quality_results)
        self.quality_export_btn.setEnabled(False)
        btn_layout.addWidget(self.quality_export_btn)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)
        
        # 关键词库编辑对话框（隐藏）
        self.keywords_edit_dialog = QDialog(self)
        self.keywords_edit_dialog.setWindowTitle("关键词库编辑")
        self.keywords_edit_dialog.resize(800, 600)
        dialog_layout = QVBoxLayout(self.keywords_edit_dialog)
        
        # 关键词库文本编辑区域
        self.keywords_text_edit = QTextEdit()
        self.keywords_text_edit.setLineWrapMode(QTextEdit.NoWrap)
        dialog_layout.addWidget(self.keywords_text_edit)
        
        # 对话框按钮
        dialog_btn_layout = QHBoxLayout()
        dialog_btn_layout.addStretch()
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.keywords_edit_dialog.reject)
        dialog_btn_layout.addWidget(cancel_btn)
        
        save_btn = QPushButton("保存")
        save_btn.clicked.connect(self.save_keywords_from_dialog)
        dialog_btn_layout.addWidget(save_btn)
        dialog_layout.addLayout(dialog_btn_layout)
        
        # 质量检核结果显示
        self.quality_table = QTableWidget()
        self.quality_table.setEditTriggers(QTableWidget.NoEditTriggers)
        layout.addWidget(self.quality_table)
    
    def setup_consistency_tab(self):
        """设置一致性检查选项卡"""
        layout = QVBoxLayout(self.consistency_tab)
        
        # 设置区域
        settings_layout = QVBoxLayout()
        
        # 关键词库管理区域
        keywords_group = QGroupBox("负向关键词库管理")
        keywords_group_layout = QVBoxLayout()
        
        # 关键词库操作按钮
        keywords_btn_layout = QHBoxLayout()
        self.load_consistency_keywords_btn = QPushButton("查看默认关键词库")
        self.load_consistency_keywords_btn.clicked.connect(self.load_default_keywords_for_consistency)
        keywords_btn_layout.addWidget(self.load_consistency_keywords_btn)
        
        self.edit_consistency_keywords_btn = QPushButton("编辑关键词库")
        self.edit_consistency_keywords_btn.clicked.connect(self.edit_keywords_for_consistency)
        keywords_btn_layout.addWidget(self.edit_consistency_keywords_btn)
        
        keywords_btn_layout.addStretch()
        keywords_group_layout.addLayout(keywords_btn_layout)
        
        # 关键词库状态标签
        self.consistency_keywords_status_label = QLabel("使用默认关键词库")
        keywords_group_layout.addWidget(self.consistency_keywords_status_label)
        
        keywords_group.setLayout(keywords_group_layout)
        settings_layout.addWidget(keywords_group)
        
        settings_widget = QWidget()
        settings_widget.setLayout(settings_layout)
        layout.addWidget(settings_widget)
        
        # 操作按钮
        btn_layout = QHBoxLayout()
        self.consistency_check_btn = QPushButton("开始检查")
        self.consistency_check_btn.clicked.connect(self.check_consistency)
        self.consistency_check_btn.setEnabled(False)
        btn_layout.addWidget(self.consistency_check_btn)
        
        self.consistency_export_btn = QPushButton("导出结果")
        self.consistency_export_btn.clicked.connect(self.export_consistency_results)
        self.consistency_export_btn.setEnabled(False)
        btn_layout.addWidget(self.consistency_export_btn)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)
        
        # 一致性检查结果显示
        self.consistency_table = QTableWidget()
        self.consistency_table.setEditTriggers(QTableWidget.NoEditTriggers)
        layout.addWidget(self.consistency_table)
    
    def import_excel(self):
        file, _ = QFileDialog.getOpenFileName(self, "选择Excel文件", "", "Excel Files (*.xlsx *.xls)")
        if file:
            self.data = ExcelHandler.read(file)
            self.status_label.setText(f"已导入: {file}")
            
            # 重置查重结果
            self.results = None
            self.duplicate_table.clear()
            self.duplicate_table.setRowCount(0)
            self.duplicate_table.setColumnCount(0)
            self.result_type_combo.setVisible(False)
            self.show_table(self.duplicate_table, self.data)
            
            # 重置质量检核结果
            self.quality_results = None
            self.quality_table.clear()
            self.quality_table.setRowCount(0)
            self.quality_table.setColumnCount(0)
            
            # 重置一致性检查结果
            self.consistency_results = None
            self.consistency_table.clear()
            self.consistency_table.setRowCount(0)
            self.consistency_table.setColumnCount(0)
            
            # 启用按钮
            self.check_btn.setEnabled(True)
            self.quality_check_btn.setEnabled(True)
            self.consistency_check_btn.setEnabled(True)
            self.export_btn.setEnabled(False)
            self.quality_export_btn.setEnabled(False)
            self.consistency_export_btn.setEnabled(False)

    def check_duplicates(self):
        if self.data is None:
            QMessageBox.warning(self, "提示", "请先导入Excel文件！")
            return
        
        # 检查必要的列是否存在
        required_columns = data_columns['required']
        
        missing_columns = [col for col in required_columns if col not in self.data.columns]
        if missing_columns:
            QMessageBox.warning(self, "错误", 
                               f"导入的Excel缺少必要列：{', '.join(missing_columns)}\n\n" +
                               f"正确模板列名：{', '.join(required_columns)}")
            return
        
        # 再次检查模型状态
        try:
            with open("config.yaml", "r", encoding="utf-8") as f:
                config = yaml.safe_load(f)
            if config.get("mode", "local") == "local":
                model_path = config.get("model_path", "BAAI/bge-large-zh-v1.5")
                model_type = config.get("model_type", "BAAI/bge-large-zh-v1.5")
                if not ModelManager.check_model_exists(model_path, model_type):
                    QMessageBox.warning(self, "提示", "模型未下载，请先下载部署模型！")
                    return
        except Exception as e:
            QMessageBox.warning(self, "错误", f"检查模型状态失败: {str(e)}")
            return
        
        # 预估检测时间（分组优化版）
        df = []
        for idx, row in self.data.iterrows():
            for col_opinion, col_officer in [
                ("专业面试1-综合评价意见", "专业面试1-面试官"),
                ("专业面试2-综合评价意见", "专业面试2-面试官"),
                ("业务主管面试-综合评价意见", "业务主管面试-面试官")
            ]:
                try:
                    if pd.notna(row[col_opinion]):
                        officer_role = col_officer.replace("面试官", "角色")
                        # 安全访问列，防止KeyError
                        file_number = row.get("应聘档案编号", "未知编号")
                        candidate_name = row.get("候选人姓名", "未知姓名")
                        dept = row.get("招聘部门", "未知部门")
                        officer_name = row.get(col_officer, "未知面试官") if pd.notna(row.get(col_officer)) else "未知面试官"
                        
                        df.append({
                            "应聘档案编号": file_number,
                            "候选人姓名": candidate_name,
                            "招聘部门": dept,
                            "面试官姓名": officer_name,
                            "面试官角色": officer_role,
                            "面试意见": row[col_opinion]
                        })
                except Exception as e:
                    # 处理单个记录的错误，继续处理其他记录
                    continue
        
        if not df:
            QMessageBox.warning(self, "提示", "没有找到有效的面试意见数据！")
            return
        
        df = pd.DataFrame(df)
        
        try:
            # 1. 同一面试官，不同候选人
            total_self = 0
            grouped_by_officer = df.groupby("面试官姓名")
            for officer, group in grouped_by_officer:
                m = len(group)
                if m > 1:
                    total_self += m * (m - 1) // 2
            # 2. 同一候选人，不同面试官
            total_other = 0
            grouped_by_candidate = df.groupby("候选人姓名")
            for candidate, group in grouped_by_candidate:
                n = len(group)
                if n > 1:
                    total_other += n * (n - 1) // 2
            total = total_self + total_other if (total_self + total_other) > 0 else 1
            est_time = int(total / 200) + 1  # 假设每秒可处理200对
        except Exception as e:
            QMessageBox.warning(self, "错误", f"计算检测时间失败: {str(e)}")
            return
        
        self.status_label.setText(f"正在查重，请稍候...（预计{est_time}~{est_time+2}秒）")
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        QApplication.processEvents()
        
        self.duplicate_thread = DuplicateCheckThread(self.data)
        self.duplicate_thread.progress.connect(self.update_duplicate_progress)
        self.duplicate_thread.finished.connect(self.on_duplicate_check_finished)
        self.duplicate_thread.start()

    def update_duplicate_progress(self, percent, text):
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(percent)
        self.status_label.setText(text)
    
    def update_quality_progress(self, percent, text):
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(percent)
        self.status_label.setText(text)

    def on_duplicate_check_finished(self, results, message):
        if results is not None:
            self.results = results
            # 只保留相似度≥95% 或 完全相同片段占比≥50%的结果
            def filter_df(df):
                if df is None or df.empty:
                    return df
                def parse_percent(val):
                    try:
                        return int(str(val).replace('%',''))
                    except:
                        return 0
                mask = (df["相似度"].apply(parse_percent) >= 95) | (df["完全相同片段占比"].apply(parse_percent) >= 50)
                return df[mask].reset_index(drop=True)
            filtered_self = filter_df(results["self_copy"])
            filtered_other = filter_df(results["other_copy"])
            has_self = not filtered_self.empty
            has_other = not filtered_other.empty
            if has_self and has_other:
                self.result_type_combo.setVisible(True)
                self.result_type_combo.setCurrentIndex(0)
                self.show_table(self.duplicate_table, filtered_self)
                self.status_label.setText(f"面试官拷贝自己对不同应聘人的意见，共{len(filtered_self)}组。可切换查看另一类结果。")
            elif has_self:
                self.result_type_combo.setVisible(False)
                self.show_table(self.duplicate_table, filtered_self)
                self.status_label.setText(f"面试官拷贝自己对不同应聘人的意见，共{len(filtered_self)}组")
            elif has_other:
                self.result_type_combo.setVisible(True)
                self.result_type_combo.setCurrentIndex(1)
                self.on_result_type_changed(1)
                self.result_type_combo.setVisible(False)
                self.show_table(self.duplicate_table, filtered_other)
                self.status_label.setText(f"面试官拷贝其他面试官意见，共{len(filtered_other)}组")
            else:
                self.result_type_combo.setVisible(False)
                self.status_label.setText("未发现高相似度意见")
                self.duplicate_table.clear()
                self.duplicate_table.setRowCount(0)
                self.duplicate_table.setColumnCount(0)
            self.export_btn.setEnabled(True)
        else:
            QMessageBox.warning(self, "查重失败", message)
            self.status_label.setText("查重失败")

    def on_result_type_changed(self, idx):
        if self.results is None:
            return
        if idx == 0:
            self.show_table(self.duplicate_table, self.results["self_copy"])
            self.status_label.setText(f"面试官拷贝自己对不同应聘人的意见，共{len(self.results['self_copy'])}组。可切换查看另一类结果。")
        else:
            self.show_table(self.duplicate_table, self.results["other_copy"])
            self.status_label.setText(f"面试官拷贝其他面试官意见，共{len(self.results['other_copy'])}组。可切换查看另一类结果。")
    
    def check_quality(self):
        """开始质量检核"""
        if self.data is None:
            QMessageBox.warning(self, "提示", "请先导入Excel文件！")
            return
        
        # 再次检查模型状态（如果使用语义相似度）
        if self.use_semantic:
            try:
                with open("config.yaml", "r", encoding="utf-8") as f:
                    config = yaml.safe_load(f)
                if config.get("mode", "local") == "local":
                    model_path = config.get("model_path", "BAAI/bge-large-zh-v1.5")
                    model_type = config.get("model_type", "BAAI/bge-large-zh-v1.5")
                    if not ModelManager.check_model_exists(model_path, model_type):
                        QMessageBox.warning(self, "提示", "模型未下载，请先下载部署模型！")
                        return
            except Exception as e:
                QMessageBox.warning(self, "错误", f"检查模型状态失败: {str(e)}")
                return
        
        self.status_label.setText("正在进行质量检核...")
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        QApplication.processEvents()
        
        # 启动质量检核线程（使用默认关键词库）
        self.quality_thread = QualityCheckThread(
            self.data,
            self.position_type,
            self.use_semantic,
            None  # 不使用自定义关键词库，始终使用默认关键词库
        )
        self.quality_thread.progress.connect(self.update_quality_progress)
        self.quality_thread.finished.connect(self.on_quality_check_finished)
        self.quality_thread.start()
    
    def update_quality_progress(self, percent, text):
        """更新质量检核进度"""
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(percent)
        self.status_label.setText(text)
    
    def on_quality_check_finished(self, results, message):
        """质量检核完成回调"""
        if results is not None:
            self.quality_results = results
            self.show_quality_table(results)
            self.status_label.setText(f"质量检核完成，共检测{len(results)}条面试意见")
            self.quality_export_btn.setEnabled(True)
        else:
            QMessageBox.warning(self, "检核失败", message)
            self.status_label.setText("质量检核失败")
        self.progress_bar.setVisible(False)
    
    def check_consistency(self):
        """开始一致性检查"""
        if self.data is None:
            QMessageBox.warning(self, "提示", "请先导入Excel文件！")
            return
        
        self.status_label.setText("正在进行一致性检查...")
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        QApplication.processEvents()
        
        # 启动一致性检查线程
        self.consistency_thread = ConsistencyCheckThread(self.data)
        self.consistency_thread.progress.connect(self.update_consistency_progress)
        self.consistency_thread.finished.connect(self.on_consistency_check_finished)
        self.consistency_thread.start()
    
    def update_consistency_progress(self, percent, text):
        """更新一致性检查进度"""
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(percent)
        self.status_label.setText(text)
    
    def on_consistency_check_finished(self, results, message):
        """一致性检查完成回调"""
        if results is not None:
            self.consistency_results = results
            self.show_consistency_table(results)
            self.status_label.setText(f"一致性检查完成，共检测{len(results)}条面试记录")
            self.consistency_export_btn.setEnabled(True)
        else:
            QMessageBox.warning(self, "检查失败", message)
            self.status_label.setText("一致性检查失败")
        self.progress_bar.setVisible(False)
    
    def show_quality_table(self, df):
        """显示质量检核结果表格"""
        if df is None or df.empty:
            self.quality_table.clear()
            self.quality_table.setRowCount(0)
            self.quality_table.setColumnCount(0)
            return
        
        self.quality_table.clear()
        self.quality_table.setRowCount(len(df))
        self.quality_table.setColumnCount(len(df.columns))
        self.quality_table.setHorizontalHeaderLabels([str(col) for col in df.columns])
        
        for i, (_, row) in enumerate(df.iterrows()):
            for j, col_name in enumerate(df.columns):
                value = row[col_name]
                
                # 为"质量检核结果"列设置颜色
                if col_name == "质量检核结果":
                    item = QTableWidgetItem(str(value))
                    item.setTextAlignment(Qt.AlignHCenter | Qt.AlignVCenter)
                    if str(value) == "不合格":
                        item.setBackground(Qt.red)
                        item.setForeground(Qt.white)
                    else:
                        item.setBackground(Qt.green)
                        item.setForeground(Qt.white)
                    self.quality_table.setItem(i, j, item)
                elif col_name in ["面试意见", "专业面试1-综合评价意见", "专业面试2-综合评价意见", "业务主管面试-综合评价意见"]:
                    # 获取负向关键词
                    negative_keywords = ""
                    if "负向关键词" in df.columns:
                        negative_keywords = row["负向关键词"]
                    
                    # 使用QLabel和RichText来显示带有标红的面试意见
                    label = QLabel()
                    label.setTextFormat(Qt.RichText)
                    label.setAlignment(Qt.AlignLeft | Qt.AlignTop)
                    label.setWordWrap(True)
                    # 标红负向关键词
                    highlighted_text = TextUtils.highlight_negative_keywords(str(value), str(negative_keywords))
                    label.setText(highlighted_text)
                    self.quality_table.setCellWidget(i, j, label)
                else:
                    item = QTableWidgetItem(str(value))
                    # 为长文本列设置不同的对齐方式和自动换行
                    if col_name in ["评价", "关键词匹配", "强相关关键词匹配"]:
                        item.setTextAlignment(Qt.AlignLeft | Qt.AlignTop)
                        item.setFlags(item.flags() | Qt.ItemIsEditable)
                    else:
                        item.setTextAlignment(Qt.AlignHCenter | Qt.AlignVCenter)
                    self.quality_table.setItem(i, j, item)
        
        self.quality_table.resizeColumnsToContents()
        self.quality_table.resizeRowsToContents()
        self.quality_table.horizontalHeader().setStretchLastSection(True)
        self.quality_table.horizontalHeader().setDefaultAlignment(Qt.AlignHCenter | Qt.AlignVCenter)
    
    def show_consistency_table(self, df):
        """显示一致性检查结果表格"""
        if df is None or df.empty:
            self.consistency_table.clear()
            self.consistency_table.setRowCount(0)
            self.consistency_table.setColumnCount(0)
            return
        
        self.consistency_table.clear()
        
        self.consistency_table.setRowCount(len(df))
        self.consistency_table.setColumnCount(len(df.columns))
        self.consistency_table.setHorizontalHeaderLabels([str(col) for col in df.columns])
        
        for i, (_, row) in enumerate(df.iterrows()):
            for j, col_name in enumerate(df.columns):
                value = row[col_name]
                
                # 为一致性检查结果列设置颜色
                if col_name in ["面试1一致性检查结果", "面试2一致性检查结果", "面试3一致性检查结果"]:
                    item = QTableWidgetItem(str(value))
                    item.setTextAlignment(Qt.AlignHCenter | Qt.AlignVCenter)
                    if str(value) == "不合格":
                        item.setBackground(Qt.red)
                        item.setForeground(Qt.white)
                    else:
                        item.setBackground(Qt.green)
                        item.setForeground(Qt.white)
                    self.consistency_table.setItem(i, j, item)
                elif "面试意见" in col_name or "综合评价意见" in col_name:
                    # 查找对应的负向关键词列
                    negative_keyword_col = None
                    for col in df.columns:
                        if col.endswith("-负向关键词") and (col.split("-")[0] in col_name):
                            negative_keyword_col = col
                            break
                    
                    # 获取负向关键词
                    negative_keywords = ""
                    if negative_keyword_col:
                        negative_keywords = row[negative_keyword_col]
                    
                    # 使用QLabel和RichText来显示带有标红的面试意见
                    label = QLabel()
                    label.setTextFormat(Qt.RichText)
                    label.setAlignment(Qt.AlignLeft | Qt.AlignTop)
                    label.setWordWrap(True)
                    # 标红负向关键词
                    highlighted_text = TextUtils.highlight_negative_keywords(str(value), str(negative_keywords))
                    label.setText(highlighted_text)
                    self.consistency_table.setCellWidget(i, j, label)
                else:
                    item = QTableWidgetItem(str(value))
                    # 为长文本列设置不同的对齐方式和自动换行
                    if col_name in ["评价"]:
                        item.setTextAlignment(Qt.AlignLeft | Qt.AlignTop)
                    else:
                        item.setTextAlignment(Qt.AlignHCenter | Qt.AlignVCenter)
                    self.consistency_table.setItem(i, j, item)
        
        self.consistency_table.resizeColumnsToContents()
        self.consistency_table.resizeRowsToContents()
        self.consistency_table.horizontalHeader().setStretchLastSection(True)
        self.consistency_table.horizontalHeader().setDefaultAlignment(Qt.AlignHCenter | Qt.AlignVCenter)
    
    def load_default_keywords_for_quality(self):
        """加载并查看默认关键词库"""
        try:
            # 加载默认关键词库
            keywords_path = QualityChecker.DEFAULT_KEYWORDS_PATH
            if not os.path.exists(keywords_path):
                QMessageBox.warning(self, "警告", f"默认关键词库文件不存在: {keywords_path}")
                return
            
            with open(keywords_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 显示在编辑对话框中（只读模式）
            self.keywords_text_edit.setPlainText(content)
            self.keywords_text_edit.setReadOnly(True)
            self.keywords_edit_dialog.setWindowTitle("查看默认关键词库（只读）")
            
            # 显示对话框
            self.keywords_edit_dialog.exec_()
            
        except Exception as e:
            QMessageBox.warning(self, "错误", f"加载关键词库失败: {str(e)}")
    
    def load_default_keywords_for_consistency(self):
        """加载并查看一致性检查的默认关键词库"""
        try:
            # 加载默认关键词库
            keywords_path = "config/ai_neg_keywords.yaml"
            if not os.path.exists(keywords_path):
                QMessageBox.warning(self, "警告", f"默认关键词库文件不存在: {keywords_path}")
                return
            
            with open(keywords_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 显示在编辑对话框中（只读模式）
            self.keywords_text_edit.setPlainText(content)
            self.keywords_text_edit.setReadOnly(True)
            self.keywords_edit_dialog.setWindowTitle("查看默认负向关键词库（只读）")
            
            # 显示对话框
            self.keywords_edit_dialog.exec_()
            
        except Exception as e:
            QMessageBox.warning(self, "错误", f"加载关键词库失败: {str(e)}")
    
    def edit_keywords_for_consistency(self):
        """编辑一致性检查的关键词库，包括负向关键词、否定词和正向词"""
        try:
            # 加载当前关键词配置
            keywords_path = "config/ai_neg_keywords.yaml"
            checker = ConsistencyChecker()
            
            # 获取当前配置
            negative_keywords = checker.get_negative_keywords()
            negation_words = checker.get_negation_words()
            positive_follow_words = checker.get_positive_follow_words()
            
            # 创建新的编辑对话框
            edit_dialog = QDialog(self)
            edit_dialog.setWindowTitle("编辑一致性检查关键词库")
            edit_dialog.resize(900, 700)
            
            layout = QVBoxLayout(edit_dialog)
            
            # 创建分类选项卡
            keyword_tabs = QTabWidget()
            
            # 1. 负向关键词标签页
            negative_tab = QWidget()
            negative_layout = QVBoxLayout(negative_tab)
            
            negative_label = QLabel("负向关键词：检测面试意见中的负向评价")
            negative_label.setStyleSheet("font-size: 10pt; font-weight: bold;")
            negative_layout.addWidget(negative_label)
            
            negative_text = QTextEdit()
            negative_text.setPlainText('\n'.join(negative_keywords))
            negative_text.setPlaceholderText("每行一个关键词")
            negative_text.setLineWrapMode(QTextEdit.NoWrap)
            negative_layout.addWidget(negative_text)
            
            keyword_tabs.addTab(negative_tab, "负向关键词")
            
            # 2. 否定词标签页
            negation_tab = QWidget()
            negation_layout = QVBoxLayout(negation_tab)
            
            negation_label = QLabel("否定词：用于修正误判，如'不缺乏'、'没有不足'等")
            negation_label.setStyleSheet("font-size: 10pt; font-weight: bold;")
            negation_layout.addWidget(negation_label)
            
            negation_text = QTextEdit()
            negation_text.setPlainText('\n'.join(negation_words))
            negation_text.setPlaceholderText("每行一个否定词")
            negation_text.setLineWrapMode(QTextEdit.NoWrap)
            negation_layout.addWidget(negation_text)
            
            keyword_tabs.addTab(negation_tab, "否定词")
            
            # 3. 正向词后缀标签页
            positive_tab = QWidget()
            positive_layout = QVBoxLayout(positive_tab)
            
            positive_label = QLabel("正向词后缀：用于修正误判，如'经验不足但表现优秀'等")
            positive_label.setStyleSheet("font-size: 10pt; font-weight: bold;")
            positive_layout.addWidget(positive_label)
            
            positive_text = QTextEdit()
            positive_text.setPlainText('\n'.join(positive_follow_words))
            positive_text.setPlaceholderText("每行一个正向词")
            positive_text.setLineWrapMode(QTextEdit.NoWrap)
            positive_layout.addWidget(positive_text)
            
            keyword_tabs.addTab(positive_tab, "正向词后缀")
            
            layout.addWidget(keyword_tabs)
            
            # 按钮区域
            button_layout = QHBoxLayout()
            
            preview_btn = QPushButton("预览YAML")
            
            def preview_yaml():
                """预览生成的YAML内容"""
                # 构建关键词配置
                config = {
                    'negative_keywords': [k.strip() for k in negative_text.toPlainText().split('\n') if k.strip()],
                    'negation_words': [k.strip() for k in negation_text.toPlainText().split('\n') if k.strip()],
                    'positive_follow_words': [k.strip() for k in positive_text.toPlainText().split('\n') if k.strip()]
                }
                
                # 生成YAML字符串
                yaml_content = yaml.dump(config, allow_unicode=True, default_flow_style=False, sort_keys=False)
                
                # 显示预览对话框
                preview_dialog = QDialog(edit_dialog)
                preview_dialog.setWindowTitle("YAML预览")
                preview_dialog.resize(800, 600)
                
                preview_layout = QVBoxLayout(preview_dialog)
                
                text_edit = QTextEdit()
                text_edit.setPlainText(yaml_content)
                text_edit.setReadOnly(True)
                text_edit.setLineWrapMode(QTextEdit.NoWrap)
                
                preview_layout.addWidget(text_edit)
                
                # 关闭按钮
                close_layout = QHBoxLayout()
                close_layout.addStretch()
                close_btn = QPushButton("关闭")
                close_btn.clicked.connect(preview_dialog.accept)
                close_layout.addWidget(close_btn)
                preview_layout.addLayout(close_layout)
                
                preview_dialog.exec_()
            
            preview_btn.clicked.connect(preview_yaml)
            button_layout.addWidget(preview_btn)
            
            button_layout.addStretch()
            
            cancel_btn = QPushButton("取消")
            cancel_btn.clicked.connect(edit_dialog.reject)
            button_layout.addWidget(cancel_btn)
            
            save_btn = QPushButton("保存")
            save_btn.setDefault(True)
            button_layout.addWidget(save_btn)
            
            layout.addLayout(button_layout)
            
            # 保存逻辑
            def save_keywords():
                """保存编辑后的关键词"""
                # 提取关键词
                new_negative_keywords = [k.strip() for k in negative_text.toPlainText().split('\n') if k.strip()]
                new_negation_words = [k.strip() for k in negation_text.toPlainText().split('\n') if k.strip()]
                new_positive_follow_words = [k.strip() for k in positive_text.toPlainText().split('\n') if k.strip()]
                
                # 保存配置
                checker.save_negative_keywords(new_negative_keywords)
                checker.save_negation_words(new_negation_words)
                checker.save_positive_follow_words(new_positive_follow_words)
                
                self.consistency_keywords_status_label.setText("使用自定义关键词库")
                QMessageBox.information(self, "成功", "关键词库已保存")
                edit_dialog.accept()
            
            save_btn.clicked.connect(save_keywords)
            
            # 显示对话框
            edit_dialog.exec_()
            
        except Exception as e:
            QMessageBox.warning(self, "错误", f"编辑关键词库失败: {str(e)}")
    
    def edit_keywords_for_quality(self):
        """编辑关键词库"""
        try:
            # 加载默认关键词库
            keywords_path = QualityChecker.DEFAULT_KEYWORDS_PATH
            
            # 创建新的编辑对话框
            self.keywords_edit_dialog = QDialog(self)
            self.keywords_edit_dialog.setWindowTitle("编辑关键词库")
            self.keywords_edit_dialog.resize(900, 700)
            
            layout = QVBoxLayout(self.keywords_edit_dialog)
            
            # 添加标题和说明
            title_label = QLabel("关键词库编辑")
            title_label.setStyleSheet("font-size: 14pt; font-weight: bold;")
            layout.addWidget(title_label)
            
            description_label = QLabel("编辑以下关键词列表，每行一个关键词。YAML格式将自动生成。")
            description_label.setWordWrap(True)
            layout.addWidget(description_label)
            
            if not os.path.exists(keywords_path):
                # 如果文件不存在，创建默认结构
                default_content = "# AI岗位面试意见质量检核关键词库\ngeneral:\n  - 项目经验\n  - 技术能力\n  - 沟通表达\n  - 学习能力\n  - 团队合作\nAI:\n  - 机器学习\n  - 深度学习\n  - 模型训练\n  - 特征工程\n  - 算法优化\nOther:\n  - 专业知识\n  - 工作经验\n  - 职业素养\n  - 问题解决\n  - 创新能力"
                with open(keywords_path, 'w', encoding='utf-8') as f:
                    f.write(default_content)
                keywords_data = yaml.safe_load(default_content)
            else:
                with open(keywords_path, 'r', encoding='utf-8') as f:
                    keywords_data = yaml.safe_load(f)
            
            # 保存原始数据结构用于后续更新
            self.original_keywords_data = keywords_data
            
            # 创建分类选项卡
            category_tabs = QTabWidget()
            
            # 为每个分类创建一个选项卡
            self.keyword_edit_areas = {}
            
            # 主分类
            for main_category, subcategories in keywords_data.items():
                main_widget = QWidget()
                main_layout = QVBoxLayout(main_widget)
                
                # 检查subcategories是否为字典类型
                if isinstance(subcategories, dict):
                    # 为每个子分类创建编辑区域
                    for subcategory, keywords in subcategories.items():
                        # 子分类标题
                        subcat_label = QLabel(f"{subcategory}")
                        subcat_label.setStyleSheet("font-size: 10pt; font-weight: bold;")
                        main_layout.addWidget(subcat_label)
                        
                        # 创建关键词编辑区域
                        edit_text = QTextEdit()
                        edit_text.setPlaceholderText(f"在此输入{subcategory}的关键词，每行一个")
                        edit_text.setLineWrapMode(QTextEdit.NoWrap)
                        
                        # 填充现有关键词
                        if keywords:
                            edit_text.setPlainText('\n'.join(keywords))
                        
                        # 存储编辑区域的引用
                        self.keyword_edit_areas[(main_category, subcategory)] = edit_text
                        
                        main_layout.addWidget(edit_text)
                else:
                    # 如果是直接的关键词列表
                    edit_text = QTextEdit()
                    edit_text.setPlaceholderText(f"在此输入{main_category}的关键词，每行一个")
                    edit_text.setLineWrapMode(QTextEdit.NoWrap)
                    
                    if subcategories:
                        edit_text.setPlainText('\n'.join(subcategories))
                    
                    self.keyword_edit_areas[(main_category, "")] = edit_text
                    main_layout.addWidget(edit_text)
                
                main_layout.addStretch()
                category_tabs.addTab(main_widget, main_category)
            
            layout.addWidget(category_tabs)
            
            # 按钮区域
            button_layout = QHBoxLayout()
            
            preview_btn = QPushButton("预览YAML")
            preview_btn.clicked.connect(self.preview_keywords_yaml)
            button_layout.addWidget(preview_btn)
            
            button_layout.addStretch()
            
            cancel_btn = QPushButton("取消")
            cancel_btn.clicked.connect(self.keywords_edit_dialog.reject)
            button_layout.addWidget(cancel_btn)
            
            save_btn = QPushButton("保存")
            save_btn.setDefault(True)
            save_btn.clicked.connect(self.save_keywords_from_dialog)
            button_layout.addWidget(save_btn)
            
            layout.addLayout(button_layout)
            
            # 显示对话框
            self.keywords_edit_dialog.exec_()
            
        except Exception as e:
            QMessageBox.warning(self, "错误", f"加载关键词库失败: {str(e)}")
    
    def preview_keywords_yaml(self):
        """预览生成的YAML内容"""
        try:
            # 构建关键词数据结构
            keywords_data = self.original_keywords_data.copy()
            
            for (main_category, subcategory), edit_text in self.keyword_edit_areas.items():
                # 获取编辑的关键词
                keywords = edit_text.toPlainText().strip().split('\n')
                # 过滤空行
                keywords = [k.strip() for k in keywords if k.strip()]
                
                # 更新数据结构
                if subcategory:
                    # 如果有子分类
                    keywords_data[main_category][subcategory] = keywords
                else:
                    # 如果是直接的关键词列表
                    keywords_data[main_category] = keywords
            
            # 生成YAML字符串
            yaml_content = yaml.dump(keywords_data, allow_unicode=True, default_flow_style=False, sort_keys=False)
            
            # 显示预览对话框
            preview_dialog = QDialog(self.keywords_edit_dialog)
            preview_dialog.setWindowTitle("YAML预览")
            preview_dialog.resize(800, 600)
            
            layout = QVBoxLayout(preview_dialog)
            
            text_edit = QTextEdit()
            text_edit.setPlainText(yaml_content)
            text_edit.setReadOnly(True)
            text_edit.setLineWrapMode(QTextEdit.NoWrap)
            
            # 设置等宽字体
            font = QFont("Consolas", 10)
            text_edit.setFont(font)
            
            layout.addWidget(text_edit)
            
            # 关闭按钮
            button_layout = QHBoxLayout()
            button_layout.addStretch()
            close_btn = QPushButton("关闭")
            close_btn.clicked.connect(preview_dialog.accept)
            button_layout.addWidget(close_btn)
            layout.addLayout(button_layout)
            
            preview_dialog.exec_()
        except Exception as e:
            QMessageBox.warning(self.keywords_edit_dialog, "预览失败", f"生成YAML预览时出错: {str(e)}")
    
    def save_keywords_from_dialog(self):
        """从对话框保存关键词库"""
        try:
            # 构建关键词数据结构
            keywords_data = self.original_keywords_data.copy()
            
            for (main_category, subcategory), edit_text in self.keyword_edit_areas.items():
                # 获取编辑的关键词
                keywords = edit_text.toPlainText().strip().split('\n')
                # 过滤空行
                keywords = [k.strip() for k in keywords if k.strip()]
                
                # 更新数据结构
                if subcategory:
                    # 如果有子分类
                    keywords_data[main_category][subcategory] = keywords
                else:
                    # 如果是直接的关键词列表
                    keywords_data[main_category] = keywords
            
            # 生成YAML字符串
            content = yaml.dump(keywords_data, allow_unicode=True, default_flow_style=False, sort_keys=False)
            
            # 保存到文件
            keywords_path = QualityChecker.DEFAULT_KEYWORDS_PATH
            with open(keywords_path, 'w', encoding='utf-8') as f:
                f.write(content)
            
            # 更新状态
            self.keywords_status_label.setText("关键词库已更新")
            
            # 关闭对话框
            self.keywords_edit_dialog.accept()
            
            # 显示成功消息
            QMessageBox.information(self, "保存成功", f"关键词库已成功保存到: {keywords_path}")
            
        except yaml.YAMLError as e:
            QMessageBox.warning(self.keywords_edit_dialog, "YAML格式错误", f"YAML格式验证失败: {str(e)}")
        except Exception as e:
            QMessageBox.warning(self.keywords_edit_dialog, "错误", f"保存关键词库失败: {str(e)}")
    
    def on_position_type_changed(self, position_type):
        """岗位类型改变处理"""
        # 只需设置位置类型，QButtonGroup会确保互斥性
        self.position_type = position_type
    
    def on_use_semantic_changed(self):
        """是否使用语义相似度改变处理"""
        # 只需设置语义相似度标志，QButtonGroup会确保互斥性
        self.use_semantic = self.semantic_checkbox.isChecked()
    
    def export_quality_results(self):
        """导出质量检核结果"""
        if self.quality_results is None:
            QMessageBox.warning(self, "提示", "请先完成质量检核！")
            return
        
        file, _ = QFileDialog.getSaveFileName(self, "导出质量检核结果", "", "Excel Files (*.xlsx)")
        if file:
            try:
                # 使用ExcelHandler写入结果
                ExcelHandler.write_quality_results(self.quality_results, file)
                QMessageBox.information(self, "导出成功", "质量检核结果已导出！")
            except PermissionError:
                QMessageBox.warning(self, "导出失败", "导出失败：请先关闭目标Excel文件后再导出。")
            except Exception as e:
                QMessageBox.warning(self, "导出失败", f"导出失败: {str(e)}")
    
    def export_consistency_results(self):
        """导出一致性检查结果"""
        if self.consistency_results is None:
            QMessageBox.warning(self, "提示", "请先完成一致性检查！")
            return
        
        file, _ = QFileDialog.getSaveFileName(self, "导出一致性检查结果", "", "Excel Files (*.xlsx)")
        if file:
            try:
                # 使用ExcelHandler写入结果
                ExcelHandler.write(self.consistency_results, file)
                QMessageBox.information(self, "导出成功", "一致性检查结果已导出！")
            except PermissionError:
                QMessageBox.warning(self, "导出失败", "导出失败：请先关闭目标Excel文件后再导出。")
            except Exception as e:
                QMessageBox.warning(self, "导出失败", f"导出失败: {str(e)}")

    def export_results(self):
        if self.results is None:
            QMessageBox.warning(self, "提示", "请先完成查重！")
            return
        file, _ = QFileDialog.getSaveFileName(self, "导出查重结果", "", "Excel Files (*.xlsx)")
        if file:
            try:
                ExcelHandler.write(self.results, file)
                QMessageBox.information(self, "导出成功", "查重结果已导出！")
            except PermissionError:
                QMessageBox.warning(self, "导出失败", "导出失败：请先关闭目标Excel文件后再导出。")
            except Exception as e:
                QMessageBox.warning(self, "导出失败", f"导出失败: {str(e)}")

    def show_table(self, table_widget, df):
        if df is None or df.empty:
            table_widget.clear()
            table_widget.setRowCount(0)
            table_widget.setColumnCount(0)
            return
        table_widget.clear()
        table_widget.setRowCount(0)
        table_widget.setColumnCount(0)
        table_widget.setRowCount(len(df))
        table_widget.setColumnCount(len(df.columns))
        table_widget.setHorizontalHeaderLabels([str(col) for col in df.columns])
        for i, row in enumerate(df.itertuples(index=False)):
            # 获取本行面试意见内容
            opinion1 = None
            opinion2 = None
            for idx, col in enumerate(df.columns):
                if col in ["面试意见1", "前序面试意见"]:
                    opinion1 = str(row[idx])
                if col in ["面试意见2", "后序面试意见"]:
                    opinion2 = str(row[idx])
            def find_all_common_substrings(s1, s2, min_len=2):
                commons = set()
                m, n = len(s1), len(s2)
                dp = [[0]*(n+1) for _ in range(m+1)]
                for i in range(m):
                    for j in range(n):
                        if s1[i] == s2[j]:
                            dp[i+1][j+1] = dp[i][j]+1
                            if dp[i+1][j+1] >= min_len:
                                commons.add(s1[i-dp[i+1][j+1]+1:i+1])
                commons = list(commons)
                commons.sort(key=len, reverse=True)
                filtered = []
                for c in commons:
                    if not any(c in f and c != f for f in filtered):
                        filtered.append(c)
                return filtered
            def highlight_multi(text, commons):
                if not commons:
                    return text
                commons = sorted(commons, key=len, reverse=True)
                used = set()
                for c in commons:
                    if c and c not in used:
                        text = text.replace(c, f"<span style='color:red'>{c}</span>")
                        used.add(c)
                return text
            for j, value in enumerate(row):
                col_name = df.columns[j]
                if col_name in ["面试意见1", "面试意见2", "前序面试意见", "后序面试意见"] and opinion1 and opinion2:
                    commons = find_all_common_substrings(opinion1, opinion2)
                    h1 = highlight_multi(opinion1, commons)
                    h2 = highlight_multi(opinion2, commons)
                    label = QLabel()
                    label.setTextFormat(Qt.RichText)
                    label.setAlignment(Qt.AlignHCenter | Qt.AlignVCenter)
                    label.setWordWrap(True)
                    if col_name in ["面试意见1", "前序面试意见"]:
                        label.setText(h1)
                    else:
                        label.setText(h2)
                    table_widget.setCellWidget(i, j, label)
                else:
                    item = QTableWidgetItem(str(value))
                    item.setTextAlignment(Qt.AlignHCenter | Qt.AlignVCenter)
                    table_widget.setItem(i, j, item)
        table_widget.resizeColumnsToContents()
        table_widget.resizeRowsToContents()
        table_widget.horizontalHeader().setStretchLastSection(True)
        table_widget.horizontalHeader().setDefaultAlignment(Qt.AlignHCenter | Qt.AlignVCenter)

    def show_about(self):
        info = (
            "<b>2012实验室面试意见处理工具</b><br>"
            "版本：1.1.0<br>"
            "作者：韩观振 h00445028<br>"
            "<br>"
            "<b>功能介绍：</b><br>"
            "1. 面试意见查重：支持批量检测面试意见中的重复、抄袭、模板化内容。<br>"
            "2. 面试意见质量检核：支持检查专业面试意见是否包含对候选人项目经验的显性评价。<br>"
            "3. 支持Excel批量导入、导出，结果可视化展示。<br>"
            "4. 支持模型自动下载和本地缓存，进度条与预计耗时提示。<br>"
            "<br>"
            "<b>Excel表头顺序要求：</b><br>"
            + "、".join(EXCEL_COLUMNS) + "<br>"
            "<br>"
            "<b>注意事项：</b><br>"
            "- 导出Excel时请确保目标文件未被打开。<br>"
            "- 模型下载需科学上网，或提前下载好模型文件。<br>"
            "- 质量检核支持自定义关键词库，格式为YAML。<br>"
            "- 如遇到问题请联系作者。"
        )
        QMessageBox.information(self, "关于", info)

    def check_license_and_prompt(self):
        device_name, mac = get_device_info()
        ok, info = verify_license(LICENSE_PATH, PUBLIC_KEY_PATH, device_name, mac)
        if ok:
            self.license_info = info
            self.license_info_label.setText(f"授权设备：{info['device_name']} | MAC：{info['mac']} | 有效期：{info['expire']}")
            self.import_license_btn.setEnabled(True)
            # 激活后恢复主功能按钮
            self.import_btn.setEnabled(True)
            self.check_btn.setEnabled(True)
            self.export_btn.setEnabled(True)
            self.quality_check_btn.setEnabled(True)
            self.quality_export_btn.setEnabled(True)
        else:
            self.license_info = None
            self.license_info_label.setText("授权状态：未激活")
            self.import_license_btn.setEnabled(True)
            # 未激活时禁用主功能按钮
            self.import_btn.setEnabled(False)
            self.check_btn.setEnabled(False)
            self.export_btn.setEnabled(False)
            self.quality_check_btn.setEnabled(False)
            self.quality_export_btn.setEnabled(False)
            # 弹窗提示并展示设备信息
            info_text = f"设备名称: {device_name}\nMAC地址: {mac}\n"
            dlg = LicenseInfoDialog(info_text, self)
            dlg.exec_()

    def import_license(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "选择license文件", "", "YAML Files (*.yaml *.yml)")
        if file_path:
            try:
                # 校验license
                device_name, mac = get_device_info()
                ok, info = verify_license(file_path, PUBLIC_KEY_PATH, device_name, mac)
                if ok:
                    shutil.copy(file_path, LICENSE_PATH)
                    self.license_info = info
                    self.license_info_label.setText(f"授权设备：{info['device_name']} | MAC：{info['mac']} | 有效期：{info['expire']}")
                    QMessageBox.information(self, "激活成功", "license导入并激活成功！")
                    # 激活后恢复主功能按钮
                    self.import_btn.setEnabled(True)
                    self.check_btn.setEnabled(True)
                    self.export_btn.setEnabled(True)
                    self.quality_check_btn.setEnabled(True)
                    self.quality_export_btn.setEnabled(True)
                else:
                    QMessageBox.critical(self, "激活失败", f"license无效：{info}")
            except Exception as e:
                QMessageBox.critical(self, "激活失败", f"导入或校验license失败：{e}")

def run_app():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())