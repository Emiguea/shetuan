import os
from app import create_app, db
from app.models import User, Club, Membership, Announcement, Recruitment, Event, EventRegistration, Expense, Budget

app = create_app(os.getenv('FLASK_CONFIG') or 'default')

@app.shell_context_processor
def make_shell_context():
    return {
        'db': db,
        'User': User,
        'Club': Club,
        'Membership': Membership,
        'Announcement': Announcement,
        'Recruitment': Recruitment,
        'Event': Event,
        'EventRegistration': EventRegistration,
        'Expense': Expense,
        'Budget': Budget
    }

@app.cli.command()
def init_db():
    db.drop_all()
    db.create_all()
    print('数据库初始化完成！')

@app.cli.command()
def test_data():
    db.drop_all()
    db.create_all()
    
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
    db.session.flush()
    
    announcement1 = Announcement(
        title='关于举办2024年编程竞赛的通知',
        content='为提高同学们的编程能力，协会将于本月底举办年度编程竞赛。比赛分为算法组和开发组，欢迎各位同学积极报名参加。报名截止日期：本月20日。',
        club_id=club1.id,
        author_id=user1.id,
        is_pinned=True
    )
    
    announcement2 = Announcement(
        title='技术分享会：Python数据分析入门',
        content='本周六下午2点，我们将在教学楼A301举办Python数据分析入门分享会，欢迎对数据分析感兴趣的同学参加。',
        club_id=club1.id,
        author_id=user1.id
    )
    
    db.session.add_all([announcement1, announcement2])
    
    recruitment1 = Recruitment(
        title='计算机协会2024春季招新',
        description='计算机协会是学校最大的技术类社团之一，我们拥有专业的导师团队和丰富的活动资源。',
        requirements='1. 对计算机技术有浓厚兴趣；2. 有一定的编程基础优先；3. 能够积极参加社团活动。',
        positions='技术部、宣传部、活动部、外联部',
        club_id=club1.id,
        author_id=user1.id
    )
    
    db.session.add(recruitment1)
    
    event1 = Event(
        title='Python编程入门培训',
        description='面向零基础同学的Python入门培训课程，从环境搭建到第一个程序，带你入门Python世界。',
        location='教学楼A201',
        club_id=club1.id,
        organizer_id=user1.id,
        max_participants=50
    )
    
    db.session.add(event1)
    
    expense1 = Expense(
        club_id=club1.id,
        type='income',
        amount=5000.00,
        description='2024年度社团会费',
        category='会费',
        recorded_by=user1.id
    )
    
    expense2 = Expense(
        club_id=club1.id,
        type='expense',
        amount=1200.00,
        description='宣传材料印刷费用',
        category='宣传费用',
        recorded_by=user1.id
    )
    
    expense3 = Expense(
        club_id=club1.id,
        type='expense',
        amount=800.00,
        description='活动奖品采购',
        category='物资采购',
        recorded_by=user1.id
    )
    
    db.session.add_all([expense1, expense2, expense3])
    
    db.session.commit()
    
    print('测试数据已创建！')
    print('')
    print('测试账号：')
    print('管理员：admin / admin123')
    print('测试用户：testuser / test123')
    print('')

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
