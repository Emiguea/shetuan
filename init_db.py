from app import create_app, db
from app.models import User, Club, Membership

app = create_app('development')

with app.app_context():
    print('正在初始化数据库...')
    db.drop_all()
    db.create_all()
    
    print('创建测试用户...')
    user1 = User(
        username='admin',
        email='admin@example.com',
        real_name='管理员',
        student_id='20240001',
        phone='13800138000'
    )
    user1.set_password('admin123')
    
    user2 = User(
        username='testuser',
        email='test@example.com',
        real_name='测试用户',
        student_id='20240002',
        phone='13800138001'
    )
    user2.set_password('test123')
    
    db.session.add_all([user1, user2])
    db.session.flush()
    
    print('创建测试社团...')
    club1 = Club(
        name='计算机协会',
        description='计算机协会致力于推广计算机技术，组织各类技术分享、编程竞赛等活动。',
        category='学术科技',
        president_id=user1.id
    )
    
    club2 = Club(
        name='舞蹈协会',
        description='舞蹈协会是热爱舞蹈的同学们的聚集地，我们定期开展各类舞蹈培训和表演活动。',
        category='文艺体育',
        president_id=user2.id
    )
    
    db.session.add_all([club1, club2])
    db.session.flush()
    
    print('创建成员关系...')
    membership1 = Membership(
        user_id=user1.id,
        club_id=club1.id,
        role='president',
        status='approved',
        approved_by=user1.id
    )
    
    membership2 = Membership(
        user_id=user2.id,
        club_id=club2.id,
        role='president',
        status='approved',
        approved_by=user2.id
    )
    
    db.session.add_all([membership1, membership2])
    db.session.commit()
    
    print('')
    print('=' * 50)
    print('系统初始化完成！')
    print('=' * 50)
    print('')
    print('测试账号：')
    print('  管理员：admin / admin123')
    print('  测试用户：testuser / test123')
    print('')
    print('请运行以下命令启动服务器：')
    print('  python run.py')
    print('')
    print('访问地址：http://localhost:5000')
    print('')
