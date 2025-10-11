from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
import hashlib
import os
from datetime import datetime, timedelta
import jwt

# 初始化Flask应用
app = Flask(__name__)
CORS(app)  # 解决跨域问题

# 配置
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev_secret_key')  # 生产环境应更换为环境变量
app.config['TOKEN_EXPIRATION'] = 24 * 60 * 60  # 令牌有效期24小时
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:12345654321@127.0.0.1:3306/mydb'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False  # 禁用修改跟踪

# 初始化数据库
db = SQLAlchemy(app)

# 用户模型
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime)

    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'last_login': self.last_login.isoformat() if self.last_login else None
        }

# 创建数据库表
with app.app_context():
    db.create_all()

# 辅助函数：哈希密码
def hash_password(password):
    return hashlib.sha256(password.encode('utf-8')).hexdigest()

# 辅助函数：生成JWT令牌
def generate_token(user_id):
    expiration = datetime.utcnow() + timedelta(seconds=app.config['TOKEN_EXPIRATION'])
    payload = {
        'user_id': user_id,
        'exp': expiration
    }
    token = jwt.encode(payload, app.config['SECRET_KEY'], algorithm='HS256')
    return token

# 辅助函数：验证JWT令牌
def verify_token(token):
    try:
        payload = jwt.decode(token, app.config['SECRET_KEY'], algorithms=['HS256'])
        return payload['user_id']
    except jwt.ExpiredSignatureError:
        return None  # 令牌过期
    except jwt.InvalidTokenError:
        return None  # 无效令牌

# 注册接口
@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json()
    
    # 验证请求数据
    required_fields = ['username', 'email', 'password', 'confirmPassword']
    for field in required_fields:
        if field not in data:
            return jsonify({'success': False, 'message': f'缺少必要字段: {field}'}), 400
    
    # 验证密码一致性
    if data['password'] != data['confirmPassword']:
        return jsonify({'success': False, 'message': '两次输入的密码不一致'}), 400
    
    # 验证密码强度
    if len(data['password']) < 6:
        return jsonify({'success': False, 'message': '密码长度至少为6位'}), 400
    
    try:
        # 检查用户名是否已存在
        if User.query.filter_by(username=data['username']).first():
            return jsonify({'success': False, 'message': '用户名已存在'}), 400
        
        # 检查邮箱是否已存在
        if User.query.filter_by(email=data['email']).first():
            return jsonify({'success': False, 'message': '邮箱已被注册'}), 400
        
        # 创建新用户
        password_hash = hash_password(data['password'])
        new_user = User(
            username=data['username'],
            email=data['email'],
            password_hash=password_hash
        )
        
        db.session.add(new_user)
        db.session.commit()
        
        # 生成令牌
        token = generate_token(new_user.id)
        
        return jsonify({
            'success': True,
            'message': '注册成功',
            'token': token,
            'user': new_user.to_dict()
        }), 201
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'注册失败: {str(e)}'}), 500

# 登录接口
@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    
    # 验证请求数据
    if not data or 'username' not in data or 'password' not in data:
        return jsonify({'success': False, 'message': '缺少用户名或密码'}), 400
    
    try:
        # 查询用户（支持用户名或邮箱登录）
        user = User.query.filter(
            (User.username == data['username']) | (User.email == data['username'])
        ).first()
        
        # 验证用户和密码
        if not user or hash_password(data['password']) != user.password_hash:
            return jsonify({'success': False, 'message': '用户名或密码错误'}), 401
        
        # 更新最后登录时间
        user.last_login = datetime.utcnow()
        db.session.commit()
        
        # 生成令牌
        token = generate_token(user.id)
        
        return jsonify({
            'success': True,
            'message': '登录成功',
            'token': token,
            'user': user.to_dict()
        }), 200
    
    except Exception as e:
        return jsonify({'success': False, 'message': f'登录失败: {str(e)}'}), 500

# 获取当前用户信息接口
@app.route('/api/user', methods=['GET'])
def get_current_user():
    token = request.headers.get('Authorization', '').replace('Bearer ', '')
    
    if not token:
        return jsonify({'success': False, 'message': '未提供令牌'}), 401
    
    user_id = verify_token(token)
    if not user_id:
        return jsonify({'success': False, 'message': '令牌无效或已过期'}), 401
    
    try:
        user = User.query.get(user_id)
        
        if not user:
            return jsonify({'success': False, 'message': '用户不存在'}), 404
        
        return jsonify({
            'success': True,
            'user': user.to_dict()
        }), 200
    
    except Exception as e:
        return jsonify({'success': False, 'message': f'获取用户信息失败: {str(e)}'}), 500

# 登出接口
@app.route('/api/logout', methods=['POST'])
def logout():
    # 在无状态JWT认证中，服务器不需要存储令牌状态
    # 登出操作主要在客户端完成（删除本地令牌）
    return jsonify({'success': True, 'message': '已登出'}), 200

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
    
