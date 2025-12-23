# License批量生成工具

## 功能简介
- 支持单个/批量生成license文件
- 支持Excel/CSV导入、手动添加、删除
- 一键批量生成，自动签名

## 使用方法
1. 将`private_key.pem`放在本目录下（由管理员生成，仅作者持有）
2. 安装依赖：
   ```
   pip install -r requirements.txt
   ```
3. 运行工具：
   ```
   python generate_license_gui.py
   ```
4. 可通过"导入Excel/CSV"批量导入设备信息，也可手动添加
5. 点击"批量生成license"，选择输出目录，所有license文件会自动生成

## 批量导入模板
Excel/CSV需包含如下三列：
- device_name
- mac
- expire

示例：
| device_name | mac              | expire      |
|-------------|------------------|-------------|
| PC-2024-01  | 00-14-22-01-23-45| 2024-12-31  |

## 注意事项
- 仅作者持有private_key.pem，切勿泄露
- 生成的license文件发给用户，用户放到查重工具根目录即可 