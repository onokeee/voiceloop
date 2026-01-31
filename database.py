import sqlite3
from contextlib import contextmanager
from datetime import datetime
import json

DB_PATH = 'voiceloop.db'

@contextmanager
def get_db_connection():
    """データベース接続のコンテキストマネージャ"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # 辞書形式でアクセス可能に
    try:
        yield conn
    finally:
        conn.close()

# ===== ユーザー関連 =====

def get_user_by_id(unified_user_id):
    """統一ユーザーIDでユーザー情報を取得"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            'SELECT unified_user_id, nickname, icon, full_name, department, email, created_at FROM users WHERE unified_user_id = ?',
            (unified_user_id,)
        )
        row = cursor.fetchone()
        if row:
            return dict(row)
        return None

def create_user(unified_user_id, nickname, icon, full_name=None, department=None, email=None):
    """新規ユーザーを登録（LDAP情報含む）"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute(
                'INSERT INTO users (unified_user_id, nickname, icon, full_name, department, email) VALUES (?, ?, ?, ?, ?, ?)',
                (unified_user_id, nickname, icon, full_name, department, email)
            )
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            # 既に登録済みの場合
            return False

def update_user(unified_user_id, nickname=None, icon=None):
    """ユーザー情報を更新"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        if nickname and icon:
            cursor.execute(
                'UPDATE users SET nickname = ?, icon = ?, updated_at = CURRENT_TIMESTAMP WHERE unified_user_id = ?',
                (nickname, icon, unified_user_id)
            )
        elif nickname:
            cursor.execute(
                'UPDATE users SET nickname = ?, updated_at = CURRENT_TIMESTAMP WHERE unified_user_id = ?',
                (nickname, unified_user_id)
            )
        elif icon:
            cursor.execute(
                'UPDATE users SET icon = ?, updated_at = CURRENT_TIMESTAMP WHERE unified_user_id = ?',
                (icon, unified_user_id)
            )
        
        conn.commit()
        return cursor.rowcount > 0

def user_exists(unified_user_id):
    """ユーザーが登録済みかチェック"""
    return get_user_by_id(unified_user_id) is not None

def get_all_users():
    """全ユーザーを取得"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT unified_user_id, nickname, icon, full_name, department, email, created_at FROM users ORDER BY created_at DESC')
        rows = cursor.fetchall()
        return [dict(row) for row in rows]

# ===== アンケート関連 =====

def get_current_survey():
    """今月のアンケートを取得"""
    current_date = datetime.now()
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            'SELECT * FROM surveys WHERE year = ? AND month = ? AND is_active = 1',
            (current_date.year, current_date.month)
        )
        row = cursor.fetchone()
        if row:
            survey = dict(row)
            survey['questions'] = json.loads(survey['questions_json'])
            return survey
        return None

def get_survey_by_id(survey_id):
    """IDでアンケートを取得"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM surveys WHERE id = ?', (survey_id,))
        row = cursor.fetchone()
        if row:
            survey = dict(row)
            survey['questions'] = json.loads(survey['questions_json'])
            return survey
        return None

def get_survey_by_year_month(year, month):
    """年月でアンケートを取得"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM surveys WHERE year = ? AND month = ?', (year, month))
        row = cursor.fetchone()
        if row:
            survey = dict(row)
            survey['questions'] = json.loads(survey['questions_json'])
            return survey
        return None

def get_all_surveys():
    """全アンケートを取得"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM surveys ORDER BY year DESC, month DESC')
        rows = cursor.fetchall()
        surveys = []
        for row in rows:
            survey = dict(row)
            survey['questions'] = json.loads(survey['questions_json'])
            surveys.append(survey)
        return surveys

def create_survey(year, month, questions):
    """新規アンケートを作成
    
    Args:
        year: 年
        month: 月
        questions: 質問リスト [{"question": "...", "options": ["...", ...]}, ...]
    """
    with get_db_connection() as conn:
        cursor = conn.cursor()
        questions_json = json.dumps(questions, ensure_ascii=False)
        try:
            cursor.execute(
                'INSERT INTO surveys (year, month, questions_json, is_active) VALUES (?, ?, ?, 1)',
                (year, month, questions_json)
            )
            conn.commit()
            return cursor.lastrowid
        except sqlite3.IntegrityError:
            # 既に存在する場合は更新
            cursor.execute(
                'UPDATE surveys SET questions_json = ?, updated_at = CURRENT_TIMESTAMP WHERE year = ? AND month = ?',
                (questions_json, year, month)
            )
            conn.commit()
            return None

def update_survey(survey_id, questions):
    """アンケートを更新"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        questions_json = json.dumps(questions, ensure_ascii=False)
        cursor.execute(
            'UPDATE surveys SET questions_json = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?',
            (questions_json, survey_id)
        )
        conn.commit()
        return cursor.rowcount > 0

def has_user_responded(survey_id, unified_user_id):
    """ユーザーが既に回答済みかチェック"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            'SELECT id FROM survey_responses WHERE survey_id = ? AND unified_user_id = ?',
            (survey_id, unified_user_id)
        )
        return cursor.fetchone() is not None

def save_survey_response(survey_id, unified_user_id, answers, comments):
    """アンケート回答を保存
    
    Args:
        survey_id: アンケートID
        unified_user_id: ユーザーID
        answers: 回答リスト [1, 2, 3, ...] (1-5の数値)
        comments: コメント
    """
    with get_db_connection() as conn:
        cursor = conn.cursor()
        answers_json = json.dumps(answers)
        try:
            cursor.execute(
                'INSERT INTO survey_responses (survey_id, unified_user_id, answers_json, comments) VALUES (?, ?, ?, ?)',
                (survey_id, unified_user_id, answers_json, comments)
            )
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            # 既に回答済みの場合
            return False

def get_survey_responses(survey_id):
    """アンケートの全回答を取得"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            'SELECT * FROM survey_responses WHERE survey_id = ?',
            (survey_id,)
        )
        rows = cursor.fetchall()
        responses = []
        for row in rows:
            response = dict(row)
            response['answers'] = json.loads(response['answers_json'])
            responses.append(response)
        return responses

def get_survey_statistics(survey_id):
    """アンケートの統計を取得"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        # 回答数
        cursor.execute('SELECT COUNT(*) FROM survey_responses WHERE survey_id = ?', (survey_id,))
        total_responses = cursor.fetchone()[0]
        
        # 各質問の平均を計算
        cursor.execute('SELECT answers_json FROM survey_responses WHERE survey_id = ?', (survey_id,))
        rows = cursor.fetchall()
        
        if not rows:
            return {
                'total_responses': 0,
                'averages': []
            }
        
        # 質問数を取得
        first_answers = json.loads(rows[0][0])
        num_questions = len(first_answers)
        
        # 各質問の平均を計算
        averages = []
        for i in range(num_questions):
            total = 0
            count = 0
            for row in rows:
                answers = json.loads(row[0])
                if i < len(answers):
                    total += answers[i]
                    count += 1
            avg = round(total / count, 1) if count > 0 else 0
            averages.append(avg)
        
        return {
            'total_responses': total_responses,
            'averages': averages
        }

def get_survey_detailed_statistics(survey_id):
    """アンケートの詳細統計を取得"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        # 回答数
        cursor.execute('SELECT COUNT(*) FROM survey_responses WHERE survey_id = ?', (survey_id,))
        total_responses = cursor.fetchone()[0]
        
        # 全回答を取得
        cursor.execute('SELECT answers_json, comments FROM survey_responses WHERE survey_id = ?', (survey_id,))
        rows = cursor.fetchall()
        
        if not rows:
            return {
                'total_responses': 0,
                'question_stats': [],
                'comments': []
            }
        
        # 質問数を取得
        first_answers = json.loads(rows[0][0])
        num_questions = len(first_answers)
        
        # 各質問の統計を計算
        question_stats = []
        for i in range(num_questions):
            # 各選択肢の回答数をカウント
            option_counts = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}
            total = 0
            count = 0
            
            for row in rows:
                answers = json.loads(row[0])
                if i < len(answers):
                    answer_value = answers[i]
                    option_counts[answer_value] = option_counts.get(answer_value, 0) + 1
                    total += answer_value
                    count += 1
            
            avg = round(total / count, 2) if count > 0 else 0
            
            # パーセンテージを計算
            percentages = {}
            for option, option_count in option_counts.items():
                percentages[option] = round((option_count / count * 100), 1) if count > 0 else 0
            
            question_stats.append({
                'average': avg,
                'option_counts': option_counts,
                'percentages': percentages,
                'total_answers': count
            })
        
        # コメントを取得（空でないもののみ）
        comments = []
        for row in rows:
            if row[1] and row[1].strip():
                comments.append(row[1])
        
        return {
            'total_responses': total_responses,
            'question_stats': question_stats,
            'comments': comments
        }

# ===== つぶやき関連 =====

def get_all_tweets():
    """全つぶやきを取得（いいね数とコメント数付き、新しい順）"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT t.id, t.unified_user_id, u.nickname, u.icon, 
                   t.category, t.content, t.created_at,
                   (SELECT COUNT(*) FROM tweet_likes WHERE tweet_id = t.id) as like_count,
                   (SELECT COUNT(*) FROM tweet_comments WHERE tweet_id = t.id) as comment_count
            FROM tweets t
            JOIN users u ON t.unified_user_id = u.unified_user_id
            ORDER BY t.created_at DESC
        ''')
        rows = cursor.fetchall()
        return [dict(row) for row in rows]

def create_tweet(unified_user_id, category, content):
    """つぶやきを投稿"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            'INSERT INTO tweets (unified_user_id, category, content) VALUES (?, ?, ?)',
            (unified_user_id, category, content)
        )
        conn.commit()
        return cursor.lastrowid

def toggle_like(tweet_id, unified_user_id):
    """いいねをトグル（既にいいね済みなら削除、未いいねなら追加）"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        # 既にいいね済みかチェック
        cursor.execute(
            'SELECT id FROM tweet_likes WHERE tweet_id = ? AND unified_user_id = ?',
            (tweet_id, unified_user_id)
        )
        existing = cursor.fetchone()
        
        if existing:
            # いいね削除
            cursor.execute(
                'DELETE FROM tweet_likes WHERE tweet_id = ? AND unified_user_id = ?',
                (tweet_id, unified_user_id)
            )
            conn.commit()
            return {'liked': False, 'action': 'removed'}
        else:
            # いいね追加
            cursor.execute(
                'INSERT INTO tweet_likes (tweet_id, unified_user_id) VALUES (?, ?)',
                (tweet_id, unified_user_id)
            )
            conn.commit()
            return {'liked': True, 'action': 'added'}

def check_user_liked(tweet_id, unified_user_id):
    """ユーザーが特定のつぶやきにいいね済みかチェック"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            'SELECT id FROM tweet_likes WHERE tweet_id = ? AND unified_user_id = ?',
            (tweet_id, unified_user_id)
        )
        return cursor.fetchone() is not None

# ===== コメント関連 =====

def get_tweet_comments(tweet_id):
    """特定のつぶやきのコメントを取得"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute('''
            SELECT c.id, c.tweet_id, c.unified_user_id, u.nickname, u.icon,
                   c.content, c.created_at
            FROM tweet_comments c
            JOIN users u ON c.unified_user_id = u.unified_user_id
            WHERE c.tweet_id = ?
            ORDER BY c.created_at ASC
        ''', (tweet_id,))
        rows = cursor.fetchall()
        return [dict(row) for row in rows]

def create_comment(tweet_id, unified_user_id, content):
    """コメントを投稿"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            'INSERT INTO tweet_comments (tweet_id, unified_user_id, content) VALUES (?, ?, ?)',
            (tweet_id, unified_user_id, content)
        )
        conn.commit()
        return cursor.lastrowid

def get_comment_count(tweet_id):
    """つぶやきのコメント数を取得"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            'SELECT COUNT(*) FROM tweet_comments WHERE tweet_id = ?',
            (tweet_id,)
        )
        return cursor.fetchone()[0]

# ===== つぶやき集計関連 =====

def get_tweet_statistics(year=None, month=None):
    """つぶやきの集計統計を取得
    
    Args:
        year: 年（指定しない場合は全期間）
        month: 月（指定しない場合は全期間）
    """
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        # 期間フィルタの条件を構築
        date_filter = ""
        params = []
        if year and month:
            date_filter = "WHERE strftime('%Y', created_at) = ? AND strftime('%m', created_at) = ?"
            params = [str(year), f"{month:02d}"]
        
        # 総つぶやき数
        cursor.execute(f'SELECT COUNT(*) FROM tweets {date_filter}', params)
        total_tweets = cursor.fetchone()[0]
        
        # カテゴリ別つぶやき数
        cursor.execute(f'''
            SELECT category, COUNT(*) as count
            FROM tweets
            {date_filter}
            GROUP BY category
            ORDER BY count DESC
        ''', params)
        category_stats = [dict(row) for row in cursor.fetchall()]
        
        # 総いいね数
        if year and month:
            cursor.execute('''
                SELECT COUNT(*) FROM tweet_likes tl
                JOIN tweets t ON tl.tweet_id = t.id
                WHERE strftime('%Y', t.created_at) = ? AND strftime('%m', t.created_at) = ?
            ''', params)
        else:
            cursor.execute('SELECT COUNT(*) FROM tweet_likes')
        total_likes = cursor.fetchone()[0]
        
        # 総コメント数
        if year and month:
            cursor.execute('''
                SELECT COUNT(*) FROM tweet_comments tc
                JOIN tweets t ON tc.tweet_id = t.id
                WHERE strftime('%Y', t.created_at) = ? AND strftime('%m', t.created_at) = ?
            ''', params)
        else:
            cursor.execute('SELECT COUNT(*) FROM tweet_comments')
        total_comments = cursor.fetchone()[0]
        
        # 月別つぶやき数（年指定がある場合はその年の月別、なければ全期間の月別）
        if year:
            cursor.execute('''
                SELECT strftime('%m', created_at) as month, COUNT(*) as count
                FROM tweets
                WHERE strftime('%Y', created_at) = ?
                GROUP BY month
                ORDER BY month
            ''', [str(year)])
        else:
            cursor.execute('''
                SELECT strftime('%Y-%m', created_at) as month, COUNT(*) as count
                FROM tweets
                GROUP BY month
                ORDER BY month DESC
                LIMIT 12
            ''')
        monthly_stats = [dict(row) for row in cursor.fetchall()]
        
        return {
            'total_tweets': total_tweets,
            'total_likes': total_likes,
            'total_comments': total_comments,
            'category_stats': category_stats,
            'monthly_stats': monthly_stats
        }
