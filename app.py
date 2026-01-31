from flask import Flask, render_template, request, jsonify, session, redirect, url_for
import database as db
from datetime import datetime
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import ldap_simulator  # LDAP認証シミュレーター

app = Flask(__name__)
app.secret_key = 'voiceloop-secret-key-2025-change-this-in-production'

# ===== メール設定 =====
SMTP_SERVER = 'your-smtp-server.company.com'
SMTP_PORT = 587
SMTP_USER = 'voiceloop@company.com'
SMTP_PASSWORD = 'your-password'
ADMIN_EMAIL = 'admin@company.com'

@app.route('/')
def index():
    return render_template('index.html')

# ===== 使い方ガイド =====

@app.route('/guide')
def guide():
    """使い方ガイド画面"""
    return render_template('guide.html')

# ===== お問い合わせ =====

@app.route('/contact')
def contact():
    """お問い合わせ画面"""
    return render_template('contact.html')

@app.route('/contact/send', methods=['POST'])
def contact_send():
    """お問い合わせメール送信"""
    data = request.get_json()
    
    # ログイン中の場合は、名前とメールアドレスを自動取得
    if 'user_id' in session:
        user = db.get_user_by_id(session['user_id'])
        name = user.get('full_name', '') if user else ''
        email = user.get('email', '') if user else ''
    else:
        name = data.get('name', '').strip()
        email = data.get('email', '').strip()
    
    subject = data.get('subject', '').strip()
    category = data.get('category', '').strip()
    message = data.get('message', '').strip()
    
    # バリデーション（ログイン時はname/emailチェック不要）
    if not all([subject, category, message]):
        return jsonify({'success': False, 'message': 'すべての項目を入力してください'}), 400
    
    # メール本文を作成
    email_body = f"""
【VoiceLoop お問い合わせ】

■ お名前
{name}

■ メールアドレス
{email}

■ 件名
{subject}

■ お問い合わせ種別
{category}

■ お問い合わせ内容
{message}

---
このメールはVoiceLoopのお問い合わせフォームから自動送信されました。
送信日時: {datetime.now().strftime('%Y年%m月%d日 %H:%M:%S')}
"""
    
    try:
        # 開発中はメール送信をスキップしてログのみ出力
        print(f'=== お問い合わせメール ===')
        print(email_body)
        print('=' * 50)
        
        # 本番環境では以下のコメントを外してメール送信
        # msg = MIMEMultipart()
        # msg['From'] = SMTP_USER
        # msg['To'] = ADMIN_EMAIL
        # msg['Subject'] = f'[VoiceLoop] {category}: {subject}'
        # msg['Reply-To'] = email
        # msg.attach(MIMEText(email_body, 'plain', 'utf-8'))
        # with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
        #     server.starttls()
        #     if SMTP_PASSWORD:
        #         server.login(SMTP_USER, SMTP_PASSWORD)
        #     server.send_message(msg)
        
        return jsonify({
            'success': True,
            'message': 'お問い合わせを送信しました'
        })
        
    except Exception as e:
        print(f'メール送信エラー: {str(e)}')
        return jsonify({
            'success': False,
            'message': 'メール送信に失敗しました。'
        }), 500

# ===== つぶやき =====

@app.route('/tweet')
def tweet():
    """つぶやき一覧・投稿画面"""
    tweets = db.get_all_tweets()
    user_likes = {}
    if 'user_id' in session:
        for t in tweets:
            user_likes[t['id']] = db.check_user_liked(t['id'], session['user_id'])
    return render_template('tweet.html', tweets=tweets, user_likes=user_likes)

@app.route('/tweet/post', methods=['POST'])
def tweet_post():
    """つぶやきを投稿"""
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'ログインが必要です'}), 401
    
    data = request.get_json()
    category = data.get('category', '').strip()
    content = data.get('content', '').strip()
    
    if not category or not content:
        return jsonify({'success': False, 'message': 'カテゴリーと内容を入力してください'}), 400
    
    if len(content) > 500:
        return jsonify({'success': False, 'message': 'つぶやきは500文字以内で入力してください'}), 400
    
    tweet_id = db.create_tweet(session['user_id'], category, content)
    
    return jsonify({
        'success': True,
        'message': 'つぶやきを投稿しました',
        'tweet_id': tweet_id
    })

@app.route('/tweet/like', methods=['POST'])
def tweet_like():
    """いいねをトグル"""
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'ログインが必要です'}), 401
    
    data = request.get_json()
    tweet_id = data.get('tweet_id')
    
    if not tweet_id:
        return jsonify({'success': False, 'message': '不正なリクエストです'}), 400
    
    result = db.toggle_like(tweet_id, session['user_id'])
    
    return jsonify({
        'success': True,
        'liked': result['liked'],
        'action': result['action']
    })

@app.route('/tweet/<int:tweet_id>/comments', methods=['GET'])
def get_comments(tweet_id):
    """つぶやきのコメント一覧を取得"""
    comments = db.get_tweet_comments(tweet_id)
    return jsonify({
        'success': True,
        'comments': comments
    })

@app.route('/tweet/comment', methods=['POST'])
def post_comment():
    """コメントを投稿"""
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'ログインが必要です'}), 401
    
    data = request.get_json()
    tweet_id = data.get('tweet_id')
    content = data.get('content', '').strip()
    
    if not tweet_id or not content:
        return jsonify({'success': False, 'message': 'コメント内容を入力してください'}), 400
    
    if len(content) > 300:
        return jsonify({'success': False, 'message': 'コメントは300文字以内で入力してください'}), 400
    
    comment_id = db.create_comment(tweet_id, session['user_id'], content)
    user = db.get_user_by_id(session['user_id'])
    
    return jsonify({
        'success': True,
        'message': 'コメントを投稿しました',
        'comment': {
            'id': comment_id,
            'tweet_id': tweet_id,
            'nickname': user['nickname'],
            'icon': user['icon'],
            'content': content,
            'created_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
    })

# ===== アンケート =====

@app.route('/survey')
def survey():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    current_survey = db.get_current_survey()
    if not current_survey:
        return render_template('survey.html', error='今月のアンケートがまだ作成されていません')
    
    has_responded = db.has_user_responded(current_survey['id'], session['user_id'])
    
    return render_template('survey.html', 
                         survey=current_survey, 
                         has_responded=has_responded)

@app.route('/survey/submit', methods=['POST'])
def survey_submit():
    """アンケート回答を送信"""
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'ログインが必要です'}), 401
    
    data = request.get_json()
    survey_id = data.get('survey_id')
    answers = data.get('answers')
    comments = data.get('comments', '').strip()
    
    if not survey_id or not answers:
        return jsonify({'success': False, 'message': 'すべての質問に回答してください'}), 400
    
    success = db.save_survey_response(survey_id, session['user_id'], answers, comments)
    
    if success:
        return jsonify({'success': True, 'message': '回答を送信しました'})
    else:
        return jsonify({'success': False, 'message': '既に回答済みです'}), 400

@app.route('/dashboard')
def dashboard():
    """アンケート結果表示画面（つぶやき集計も追加）"""
    all_surveys = db.get_all_surveys()
    current_date = datetime.now()
    year = request.args.get('year', current_date.year, type=int)
    month = request.args.get('month', current_date.month, type=int)
    
    survey = db.get_survey_by_year_month(year, month)
    
    # つぶやきの集計データを取得（同じ年月）
    tweet_stats = db.get_tweet_statistics(year, month)
    
    if not survey:
        return render_template('dashboard.html',
                             surveys=all_surveys,
                             selected_year=year,
                             selected_month=month,
                             survey=None,
                             stats=None,
                             tweet_stats=tweet_stats)
    
    stats = db.get_survey_detailed_statistics(survey['id'])
    
    return render_template('dashboard.html',
                         surveys=all_surveys,
                         selected_year=year,
                         selected_month=month,
                         survey=survey,
                         stats=stats,
                         tweet_stats=tweet_stats)

# ===== 認証（LDAP対応） =====

@app.route('/login', methods=['GET'])
def login():
    if 'user_id' in session:
        return redirect(url_for('index'))
    return render_template('login.html')

@app.route('/login', methods=['POST'])
def login_post():
    """ログイン処理（LDAP認証シミュレート）"""
    data = request.get_json()
    unified_user_id = data.get('userId', '').strip()
    password = data.get('password', '')
    
    if not unified_user_id or not password:
        return jsonify({'success': False, 'message': '統一IDとパスワードを入力してください'}), 400
    
    # LDAP認証をシミュレート
    ldap_user = ldap_simulator.authenticate(unified_user_id, password)
    
    if not ldap_user:
        return jsonify({'success': False, 'message': '認証に失敗しました。IDまたはパスワードが正しくありません。'}), 401
    
    # データベースに登録済みかチェック
    user = db.get_user_by_id(unified_user_id)
    
    if user:
        # 登録済みユーザー → ログイン成功
        session['user_id'] = unified_user_id
        session['nickname'] = user['nickname']
        session['icon'] = user['icon']
        session['full_name'] = user.get('full_name', '')
        session['email'] = user.get('email', '')
        
        return jsonify({
            'success': True,
            'registered': True,
            'user': {
                'userId': user['unified_user_id'],
                'nickname': user['nickname'],
                'icon': user['icon']
            }
        })
    else:
        # 未登録ユーザー → LDAP情報をセッションに保存して登録画面へ
        session['temp_user_id'] = unified_user_id
        session['temp_full_name'] = ldap_user['full_name']
        session['temp_department'] = ldap_user['department']
        session['temp_email'] = ldap_user['email']
        
        return jsonify({
            'success': True,
            'registered': False,
            'userId': unified_user_id,
            'fullName': ldap_user['full_name'],
            'department': ldap_user['department']
        })

@app.route('/register', methods=['GET'])
def register():
    if 'temp_user_id' not in session:
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/register', methods=['POST'])
def register_post():
    """ユーザー登録処理（LDAP情報を含む）"""
    data = request.get_json()
    nickname = data.get('nickname', '').strip()
    icon = data.get('icon', '').strip()
    
    unified_user_id = session.get('temp_user_id')
    full_name = session.get('temp_full_name')
    department = session.get('temp_department')
    email = session.get('temp_email')
    
    if not unified_user_id:
        return jsonify({'success': False, 'message': 'セッションが無効です'}), 400
    
    if not nickname or not icon:
        return jsonify({'success': False, 'message': 'ニックネームとアイコンを選択してください'}), 400
    
    if len(nickname) > 20:
        return jsonify({'success': False, 'message': 'ニックネームは20文字以内で入力してください'}), 400
    
    # LDAP情報を含めてユーザー登録
    success = db.create_user(unified_user_id, nickname, icon, full_name, department, email)
    
    if success:
        session['user_id'] = unified_user_id
        session['nickname'] = nickname
        session['icon'] = icon
        session['full_name'] = full_name
        session['email'] = email
        
        # 一時的な情報を削除
        session.pop('temp_user_id', None)
        session.pop('temp_full_name', None)
        session.pop('temp_department', None)
        session.pop('temp_email', None)
        
        return jsonify({
            'success': True,
            'message': '登録が完了しました',
            'user': {
                'userId': unified_user_id,
                'nickname': nickname,
                'icon': icon
            }
        })
    else:
        return jsonify({'success': False, 'message': '登録に失敗しました'}), 500

@app.route('/logout')
def logout():
    """ログアウト処理"""
    session.clear()
    return redirect(url_for('index'))

@app.route('/api/current-user')
def current_user():
    """現在ログイン中のユーザー情報を取得（お問い合わせフォーム用）"""
    if 'user_id' in session:
        user = db.get_user_by_id(session['user_id'])
        print(f"DEBUG: user_id = {session['user_id']}")
        print(f"DEBUG: user = {user}")
        return jsonify({
            'loggedIn': True,
            'user': {
                'userId': session['user_id'],
                'nickname': session['nickname'],
                'icon': session['icon'],
                'fullName': user.get('full_name', '') if user else '',
                'email': user.get('email', '') if user else ''
            }
        })
    else:
        return jsonify({'loggedIn': False})

# ===== 管理者用アンケート管理 =====

@app.route('/admin/survey')
def admin_survey():
    """管理者用アンケート管理画面"""
    surveys = db.get_all_surveys()
    current_date = datetime.now()
    return render_template('admin_survey.html', 
                         surveys=surveys,
                         current_year=current_date.year,
                         current_month=current_date.month)

@app.route('/admin/survey/create', methods=['POST'])
def admin_survey_create():
    """アンケート作成・更新"""
    data = request.get_json()
    year = data.get('year')
    month = data.get('month')
    questions = data.get('questions')
    
    if not all([year, month, questions]):
        return jsonify({'success': False, 'message': 'すべての項目を入力してください'}), 400
    
    if not isinstance(questions, list) or len(questions) == 0:
        return jsonify({'success': False, 'message': '質問が不正です'}), 400
    
    survey_id = db.create_survey(year, month, questions)
    
    return jsonify({
        'success': True,
        'message': f'{year}年{month}月のアンケートを作成しました',
        'survey_id': survey_id
    })

@app.route('/admin/survey/<int:survey_id>', methods=['GET'])
def admin_survey_get(survey_id):
    """アンケート情報を取得(編集用)"""
    survey = db.get_survey_by_id(survey_id)
    if survey:
        return jsonify({
            'success': True,
            'survey': {
                'id': survey['id'],
                'year': survey['year'],
                'month': survey['month'],
                'questions': survey['questions']
            }
        })
    else:
        return jsonify({'success': False, 'message': 'アンケートが見つかりません'}), 404

if __name__ == '__main__':
    app.run(debug=True)
