import os
import uuid
from flask_cors import CORS
from datetime import datetime
from flask import Flask, request, jsonify, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from werkzeug.utils import secure_filename

# 初始化Flask应用
app = Flask(__name__)
CORS(app)  # 解决跨域问题

# 配置
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev_secret_key')  # 生产环境应更换为环境变量
app.config['TOKEN_EXPIRATION'] = 24 * 60 * 60  # 令牌有效期24小时
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:12345654321@127.0.0.1:3306/mydb'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False  # 禁用修改跟踪

# 配置图片上传
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['ALLOWED_EXTENSIONS'] = {'png', 'jpg', 'jpeg', 'gif'}

# 确保上传目录存在
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# 初始化数据库
db = SQLAlchemy(app)


# 诗词模型
class Poem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=False)
    image_filename = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        """将对象转换为字典，用于JSON序列化"""
        return {
            'id': self.id,
            'content': self.content,
            'image_url': f'/api/images/{self.image_filename}' if self.image_filename else None,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }


# 辅助函数：检查文件扩展名是否允许
def allowed_file(filename):
    return '.' in filename and \
        filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']


# 创建数据库表
with app.app_context():
    db.create_all()


# API接口

@app.route('/api/poems', methods=['POST'])
def add_poem():
    """添加新诗词，可包含文本和图片"""
    # 获取文本内容
    content = request.form.get('content')
    if not content:
        return jsonify({'error': '诗词内容不能为空'}), 400

    # 处理图片上传
    image_filename = None
    if 'image' in request.files:
        file = request.files['image']
        if file and allowed_file(file.filename):
            # 生成唯一文件名
            filename = secure_filename(file.filename)
            unique_filename = f"{uuid.uuid4().hex}_{filename}"
            file_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
            file.save(file_path)
            image_filename = unique_filename

    # 创建新诗词记录
    new_poem = Poem(
        content=content,
        image_filename=image_filename
    )

    db.session.add(new_poem)
    db.session.commit()

    return jsonify(new_poem.to_dict()), 201


@app.route('/api/poems', methods=['GET'])
def get_all_poems():
    """获取所有诗词列表"""
    poems = Poem.query.all()
    return jsonify([poem.to_dict() for poem in poems])


@app.route('/api/poems/<int:poem_id>', methods=['GET'])
def get_poem(poem_id):
    """获取指定ID的诗词详情"""
    poem = Poem.query.get_or_404(poem_id)
    return jsonify(poem.to_dict())


@app.route('/api/poems/<int:poem_id>', methods=['PUT'])
def update_poem(poem_id):
    """更新诗词内容或图片"""
    poem = Poem.query.get_or_404(poem_id)

    # 更新文本内容（如果提供）
    new_content = request.form.get('content')
    if new_content:
        poem.content = new_content

    # 更新图片（如果提供）
    if 'image' in request.files:
        file = request.files['image']
        if file and allowed_file(file.filename):
            # 删除旧图片
            if poem.image_filename:
                old_image_path = os.path.join(app.config['UPLOAD_FOLDER'], poem.image_filename)
                if os.path.exists(old_image_path):
                    os.remove(old_image_path)

            # 保存新图片
            filename = secure_filename(file.filename)
            unique_filename = f"{uuid.uuid4().hex}_{filename}"
            file_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
            file.save(file_path)
            poem.image_filename = unique_filename

    db.session.commit()
    return jsonify(poem.to_dict())


@app.route('/api/images/<filename>', methods=['GET'])
def get_image(filename):
    """获取诗词图片"""
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)


@app.route('/api/poems/<int:poem_id>', methods=['DELETE'])
def delete_poem(poem_id):
    """删除诗词（额外提供的实用接口）"""
    poem = Poem.query.get_or_404(poem_id)

    # 删除关联图片
    if poem.image_filename:
        image_path = os.path.join(app.config['UPLOAD_FOLDER'], poem.image_filename)
        if os.path.exists(image_path):
            os.remove(image_path)

    db.session.delete(poem)
    db.session.commit()
    return jsonify({'message': '诗词已成功删除'}), 200


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5001)