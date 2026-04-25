import re
import html

def validate_username(username):
    if not username or len(username) < 2 or len(username) > 50:
        return False, '用户名长度必须在2-50个字符之间'
    if not re.match(r'^[a-zA-Z0-9_\u4e00-\u9fa5]+$', username):
        return False, '用户名只能包含字母、数字、下划线和中文'
    return True, None

def validate_email(email):
    if not email or len(email) > 120:
        return False, '邮箱地址无效'
    if not re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email):
        return False, '邮箱格式不正确'
    return True, None

def validate_real_name(real_name):
    if real_name and len(real_name) > 64:
        return False, '姓名长度不能超过64个字符'
    if real_name and re.search(r'[<>"\'&]', real_name):
        return False, '姓名包含非法字符'
    return True, None

def validate_student_id(student_id):
    if student_id and len(student_id) > 20:
        return False, '学号长度不能超过20个字符'
    if student_id and not re.match(r'^[a-zA-Z0-9]+$', student_id):
        return False, '学号只能包含字母和数字'
    return True, None

def validate_phone(phone):
    if phone and len(phone) > 20:
        return False, '电话号码长度不能超过20个字符'
    if phone and not re.match(r'^[0-9+\-\s()]+$', phone):
        return False, '电话号码格式不正确'
    return True, None

def validate_club_name(name):
    if not name or len(name) < 2 or len(name) > 128:
        return False, '社团名称长度必须在2-128个字符之间'
    if re.search(r'[<>"\'&]', name):
        return False, '社团名称包含非法字符'
    return True, None

def validate_club_category(category):
    if category and len(category) > 64:
        return False, '分类名称长度不能超过64个字符'
    if category and re.search(r'[<>"\'&]', category):
        return False, '分类名称包含非法字符'
    return True, None

def validate_club_description(description):
    if description and len(description) > 5000:
        return False, '社团简介长度不能超过5000个字符'
    if description and re.search(r'<script[^>]*>.*?</script>', description, re.IGNORECASE | re.DOTALL):
        return False, '内容包含恶意脚本'
    if description and re.search(r'javascript:', description, re.IGNORECASE):
        return False, '内容包含危险协议'
    return True, None

def validate_announcement_title(title):
    if not title or len(title) < 2 or len(title) > 256:
        return False, '公告标题长度必须在2-256个字符之间'
    if re.search(r'[<>"\'&]', title):
        return False, '公告标题包含非法字符'
    return True, None

def validate_announcement_content(content):
    if not content or len(content) < 1:
        return False, '公告内容不能为空'
    if len(content) > 10000:
        return False, '公告内容长度不能超过10000个字符'
    if re.search(r'<script[^>]*>.*?</script>', content, re.IGNORECASE | re.DOTALL):
        return False, '内容包含恶意脚本'
    if re.search(r'javascript:', content, re.IGNORECASE):
        return False, '内容包含危险协议'
    if re.search(r'on\w+=', content, re.IGNORECASE):
        return False, '内容包含危险事件处理'
    return True, None

def validate_recruitment_title(title):
    if not title or len(title) < 2 or len(title) > 256:
        return False, '招新标题长度必须在2-256个字符之间'
    if re.search(r'[<>"\'&]', title):
        return False, '招新标题包含非法字符'
    return True, None

def validate_recruitment_text(text):
    if text and len(text) > 5000:
        return False, '内容长度不能超过5000个字符'
    if text and re.search(r'<script[^>]*>.*?</script>', text, re.IGNORECASE | re.DOTALL):
        return False, '内容包含恶意脚本'
    if text and re.search(r'javascript:', text, re.IGNORECASE):
        return False, '内容包含危险协议'
    return True, None

def validate_event_title(title):
    if not title or len(title) < 2 or len(title) > 256:
        return False, '活动标题长度必须在2-256个字符之间'
    if re.search(r'[<>"\'&]', title):
        return False, '活动标题包含非法字符'
    return True, None

def validate_event_location(location):
    if location and len(location) > 256:
        return False, '活动地点长度不能超过256个字符'
    if location and re.search(r'[<>"\'&]', location):
        return False, '活动地点包含非法字符'
    return True, None

def validate_event_description(description):
    if description and len(description) > 5000:
        return False, '活动简介长度不能超过5000个字符'
    if description and re.search(r'<script[^>]*>.*?</script>', description, re.IGNORECASE | re.DOTALL):
        return False, '内容包含恶意脚本'
    if description and re.search(r'javascript:', description, re.IGNORECASE):
        return False, '内容包含危险协议'
    return True, None

def validate_event_results(results):
    if results and len(results) > 10000:
        return False, '活动成果长度不能超过10000个字符'
    if results and re.search(r'<script[^>]*>.*?</script>', results, re.IGNORECASE | re.DOTALL):
        return False, '内容包含恶意脚本'
    if results and re.search(r'javascript:', results, re.IGNORECASE):
        return False, '内容包含危险协议'
    return True, None

def validate_expense_description(description):
    if description and len(description) > 256:
        return False, '描述长度不能超过256个字符'
    if description and re.search(r'[<>"\'&]', description):
        return False, '描述包含非法字符'
    return True, None

def validate_expense_category(category):
    if category and len(category) > 64:
        return False, '分类名称长度不能超过64个字符'
    if category and re.search(r'[<>"\'&]', category):
        return False, '分类名称包含非法字符'
    return True, None

def validate_budget_title(title):
    if not title or len(title) < 2 or len(title) > 256:
        return False, '预算标题长度必须在2-256个字符之间'
    if re.search(r'[<>"\'&]', title):
        return False, '预算标题包含非法字符'
    return True, None

def validate_budget_text(text):
    if text and len(text) > 5000:
        return False, '内容长度不能超过5000个字符'
    if text and re.search(r'<script[^>]*>.*?</script>', text, re.IGNORECASE | re.DOTALL):
        return False, '内容包含恶意脚本'
    if text and re.search(r'javascript:', text, re.IGNORECASE):
        return False, '内容包含危险协议'
    return True, None

def validate_budget_comments(comments):
    if comments and len(comments) > 2000:
        return False, '审批意见长度不能超过2000个字符'
    if comments and re.search(r'<script[^>]*>.*?</script>', comments, re.IGNORECASE | re.DOTALL):
        return False, '内容包含恶意脚本'
    return True, None

def validate_amount(amount):
    try:
        amount = float(amount)
        if amount < 0 or amount > 1000000000:
            return False, '金额必须在0到1000000000之间'
        return True, None
    except (ValueError, TypeError):
        return False, '金额格式不正确'

def validate_max_participants(max_participants):
    if max_participants is None or max_participants == '':
        return True, None
    try:
        max_participants = int(max_participants)
        if max_participants < 1 or max_participants > 100000:
            return False, '参与人数必须在1到100000之间'
        return True, None
    except (ValueError, TypeError):
        return False, '参与人数格式不正确'
    return True, None

def sanitize_text(text):
    if text is None:
        return None
    text = str(text)
    text = re.sub(r'<script[^>]*>.*?</script>', '', text, flags=re.IGNORECASE | re.DOTALL)
    text = re.sub(r'javascript:', '', text, flags=re.IGNORECASE)
    text = re.sub(r'on\w+=', '', text, flags=re.IGNORECASE)
    return text
