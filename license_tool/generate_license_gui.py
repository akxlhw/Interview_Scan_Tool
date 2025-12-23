import sys
import os
import yaml
import base64
import pandas as pd
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QTableWidget, QTableWidgetItem, QFileDialog, QMessageBox, QLabel, QLineEdit, QHeaderView, QInputDialog
)
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding

PRIVATE_KEY_PATH = "private_key.pem"

class PasswordDialog(QInputDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("输入私钥密码")
        self.setLabelText("请输入用于解锁私钥的密码：")
        self.setTextEchoMode(QLineEdit.Password)

def load_private_key_with_password(private_key_path, password):
    with open(private_key_path, "rb") as f:
        return serialization.load_pem_private_key(f.read(), password=password.encode())

def sign_license(device_name, mac, expire, private_key):
    data = f"{device_name}|{expire}|{mac}"
    signature = private_key.sign(
        data.encode(),
        padding.PKCS1v15(),
        hashes.SHA256()
    )
    return base64.b64encode(signature).decode()

def generate_license_file(device_name, mac, expire, private_key, output_dir):
    signature = sign_license(device_name, mac, expire, private_key)
    license_data = {
        "device_name": device_name,
        "mac": mac,
        "expire": expire,
        "signature": signature
    }
    filename = f"license_{device_name}.yaml"
    output_path = os.path.join(output_dir, filename)
    with open(output_path, "w", encoding="utf-8") as f:
        yaml.dump(license_data, f, allow_unicode=True)
    return output_path

class LicenseGeneratorGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("License批量生成工具（加密私钥版）")
        self.resize(800, 400)
        self.data = []
        self.private_key = None  # 缓存已解锁的私钥
        self.init_ui()

    def init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        # 操作按钮
        btn_layout = QHBoxLayout()
        import_btn = QPushButton("导入Excel/CSV")
        import_btn.clicked.connect(self.import_file)
        btn_layout.addWidget(import_btn)

        add_btn = QPushButton("手动添加")
        add_btn.clicked.connect(self.add_row)
        btn_layout.addWidget(add_btn)

        del_btn = QPushButton("删除选中")
        del_btn.clicked.connect(self.delete_selected)
        btn_layout.addWidget(del_btn)

        gen_btn = QPushButton("批量生成license")
        gen_btn.clicked.connect(self.generate_all)
        btn_layout.addWidget(gen_btn)

        btn_layout.addStretch()
        layout.addLayout(btn_layout)

        # 表格
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["设备名称", "MAC地址", "有效期"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.table)

        # 状态栏
        self.status_label = QLabel("")
        layout.addWidget(self.status_label)

    def import_file(self):
        file, _ = QFileDialog.getOpenFileName(self, "选择Excel或CSV文件", "", "Excel/CSV Files (*.xlsx *.xls *.csv)")
        if file:
            try:
                if file.endswith(".csv"):
                    df = pd.read_csv(file)
                else:
                    df = pd.read_excel(file)
                if not all(col in df.columns for col in ["device_name", "mac", "expire"]):
                    QMessageBox.warning(self, "格式错误", "文件必须包含 device_name, mac, expire 三列！")
                    return
                self.table.setRowCount(0)
                for _, row in df.iterrows():
                    self.add_row(row["device_name"], row["mac"], row["expire"])
                self.status_label.setText(f"已导入：{file}")
            except Exception as e:
                QMessageBox.critical(self, "导入失败", str(e))

    def add_row(self, device_name="", mac="", expire=""):
        row = self.table.rowCount()
        self.table.insertRow(row)
        self.table.setItem(row, 0, QTableWidgetItem(str(device_name)))
        self.table.setItem(row, 1, QTableWidgetItem(str(mac)))
        self.table.setItem(row, 2, QTableWidgetItem(str(expire)))

    def delete_selected(self):
        selected = self.table.selectionModel().selectedRows()
        for idx in sorted([s.row() for s in selected], reverse=True):
            self.table.removeRow(idx)

    def get_private_key(self):
        if self.private_key is not None:
            return self.private_key
        if not os.path.exists(PRIVATE_KEY_PATH):
            QMessageBox.critical(self, "错误", "未找到private_key.pem，请将加密私钥文件放在当前目录！")
            return None
        # 弹窗输入密码
        dlg = PasswordDialog(self)
        if dlg.exec_() == QInputDialog.Accepted:
            password = dlg.textValue()
            try:
                self.private_key = load_private_key_with_password(PRIVATE_KEY_PATH, password)
                return self.private_key
            except Exception as e:
                QMessageBox.critical(self, "解锁失败", f"私钥解锁失败：{e}")
                return None
        return None

    def generate_all(self):
        private_key = self.get_private_key()
        if private_key is None:
            return
        output_dir = QFileDialog.getExistingDirectory(self, "选择license输出目录")
        if not output_dir:
            return
        count = 0
        for row in range(self.table.rowCount()):
            device_name = self.table.item(row, 0).text().strip()
            mac = self.table.item(row, 1).text().strip()
            expire = self.table.item(row, 2).text().strip()
            if not (device_name and mac and expire):
                continue
            try:
                generate_license_file(device_name, mac, expire, private_key, output_dir)
                count += 1
            except Exception as e:
                QMessageBox.warning(self, "生成失败", f"{device_name} 生成失败: {e}")
        self.status_label.setText(f"已生成 {count} 个license文件。")
        QMessageBox.information(self, "完成", f"已生成 {count} 个license文件。")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = LicenseGeneratorGUI()
    win.show()
    sys.exit(app.exec_()) 