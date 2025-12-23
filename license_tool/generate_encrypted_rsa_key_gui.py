import sys
from PyQt5.QtWidgets import QApplication, QMainWindow, QWidget, QVBoxLayout, QLabel, QLineEdit, QPushButton, QMessageBox
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization

class KeyGenWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("加密私钥生成工具")
        self.resize(400, 200)
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        self.label = QLabel("请输入用于加密私钥的密码：")
        layout.addWidget(self.label)
        self.pwd_input = QLineEdit()
        self.pwd_input.setEchoMode(QLineEdit.Password)
        layout.addWidget(self.pwd_input)
        self.pwd2_label = QLabel("请再次输入密码：")
        layout.addWidget(self.pwd2_label)
        self.pwd2_input = QLineEdit()
        self.pwd2_input.setEchoMode(QLineEdit.Password)
        layout.addWidget(self.pwd2_input)
        self.btn = QPushButton("生成加密私钥和公钥")
        self.btn.clicked.connect(self.generate_keys)
        layout.addWidget(self.btn)

    def generate_keys(self):
        pwd1 = self.pwd_input.text()
        pwd2 = self.pwd2_input.text()
        if not pwd1 or not pwd2:
            QMessageBox.warning(self, "提示", "密码不能为空！")
            return
        if pwd1 != pwd2:
            QMessageBox.warning(self, "提示", "两次输入的密码不一致！")
            return
        password = pwd1.encode()
        try:
            private_key = rsa.generate_private_key(
                public_exponent=65537,
                key_size=2048
            )
            with open("private_key.pem", "wb") as f:
                f.write(private_key.private_bytes(
                    encoding=serialization.Encoding.PEM,
                    format=serialization.PrivateFormat.PKCS8,
                    encryption_algorithm=serialization.BestAvailableEncryption(password)
                ))
            with open("public_key.pem", "wb") as f:
                f.write(private_key.public_key().public_bytes(
                    encoding=serialization.Encoding.PEM,
                    format=serialization.PublicFormat.SubjectPublicKeyInfo
                ))
            QMessageBox.information(self, "成功", "已生成加密的 private_key.pem 和 public_key.pem")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"生成失败: {e}")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = KeyGenWindow()
    win.show()
    sys.exit(app.exec_()) 