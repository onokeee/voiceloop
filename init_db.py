import sqlite3
import os
import json
from datetime import datetime

# データベースファイルのパス
DB_PATH = 'voiceloop.db'

def init_database():
    """データベースとテーブルを初期化"""
    
    # 既存のDBファイルがあれば削除（初期化用）
    if os.path.exists(DB_PATH):
        print(f'既存のデータベース {DB_PATH} を削除します...')
        os.remove(DB_PATH)
    
    # データベース接続
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # ユーザーマスタテーブル作成（LDAP情報を含む）
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            unified_user_id TEXT PRIMARY KEY,
            nickname TEXT NOT NULL,
            icon TEXT NOT NULL,
            full_name TEXT,
            department TEXT,
            email TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    print('✓ usersテーブルを作成しました（LDAP情報対応）')
    
    # アンケートテーブル作成
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS surveys (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            year INTEGER NOT NULL,
            month INTEGER NOT NULL,
            questions_json TEXT NOT NULL,
            is_active INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(year, month)
        )
    ''')
    
    print('✓ surveysテーブルを作成しました')
    
    # アンケート回答テーブル作成
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS survey_responses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            survey_id INTEGER NOT NULL,
            unified_user_id TEXT NOT NULL,
            answers_json TEXT NOT NULL,
            comments TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (survey_id) REFERENCES surveys(id),
            FOREIGN KEY (unified_user_id) REFERENCES users(unified_user_id),
            UNIQUE(survey_id, unified_user_id)
        )
    ''')
    
    print('✓ survey_responsesテーブルを作成しました')
    
    # つぶやきテーブル作成
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS tweets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            unified_user_id TEXT NOT NULL,
            category TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (unified_user_id) REFERENCES users(unified_user_id)
        )
    ''')
    
    print('✓ tweetsテーブルを作成しました')
    
    # いいねテーブル作成
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS tweet_likes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tweet_id INTEGER NOT NULL,
            unified_user_id TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (tweet_id) REFERENCES tweets(id) ON DELETE CASCADE,
            FOREIGN KEY (unified_user_id) REFERENCES users(unified_user_id),
            UNIQUE(tweet_id, unified_user_id)
        )
    ''')
    
    print('✓ tweet_likesテーブルを作成しました')
    
    # コメントテーブル作成
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS tweet_comments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tweet_id INTEGER NOT NULL,
            unified_user_id TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (tweet_id) REFERENCES tweets(id) ON DELETE CASCADE,
            FOREIGN KEY (unified_user_id) REFERENCES users(unified_user_id)
        )
    ''')
    
    print('✓ tweet_commentsテーブルを作成しました')
    
    # テスト用ユーザーデータを挿入（LDAP情報を含む）
    test_users = [
        ('user001', 'さくら', '🌸', '山田 花子', '開発部', 'hanako.yamada@company.com'),
        ('user003', '太郎', '🐶', '田中 太郎', '営業部', 'taro.tanaka@company.com'),
    ]
    
    cursor.executemany(
        'INSERT INTO users (unified_user_id, nickname, icon, full_name, department, email) VALUES (?, ?, ?, ?, ?, ?)',
        test_users
    )
    
    print(f'✓ テストユーザー {len(test_users)}件 を登録しました')
    
    # 今月のアンケートを作成
    current_date = datetime.now()
    
    default_questions = [
        {
            "question": "職場の雰囲気について、どう感じていますか？",
            "options": ["とても悪い", "やや悪い", "普通", "やや良い", "とても良い"]
        },
        {
            "question": "チーム内のコミュニケーションは円滑ですか？",
            "options": ["とても悪い", "やや悪い", "普通", "やや良い", "とても良い"]
        },
        {
            "question": "業務の進め方に改善の余地があると感じますか？",
            "options": ["全く思わない", "あまり思わない", "どちらでもない", "やや思う", "とても思う"]
        }
    ]
    
    cursor.execute('''
        INSERT INTO surveys (year, month, questions_json, is_active)
        VALUES (?, ?, ?, 1)
    ''', (current_date.year, current_date.month, json.dumps(default_questions, ensure_ascii=False)))
    
    print(f'✓ {current_date.year}年{current_date.month}月のアンケートを作成しました')
    
    # サンプルつぶやきを挿入
    sample_tweets = [
        ('user001', '働き方', 'リモートワークの日数をもう少し増やせないでしょうか。'),
        ('user003', '環境', '会議室が不足していて、予約が取りづらいです。'),
        ('user001', '制度', '資格取得の補助制度の申請手続きが複雑です。'),
    ]
    
    cursor.executemany('INSERT INTO tweets (unified_user_id, category, content) VALUES (?, ?, ?)', sample_tweets)
    print(f'✓ サンプルつぶやき {len(sample_tweets)}件 を作成しました')
    
    # サンプルいいね
    cursor.executemany('INSERT INTO tweet_likes (tweet_id, unified_user_id) VALUES (?, ?)', 
                       [(1, 'user003'), (2, 'user001'), (3, 'user003')])
    print('✓ サンプルいいね 3件 を作成しました')
    
    conn.commit()
    conn.close()
    
    print(f'\n✓ データベース初期化完了: {DB_PATH}')
    print('\n【テストユーザー（LDAP認証想定）】')
    print('- user001 / password → 山田 花子 (開発部 / hanako.yamada@company.com)')
    print('- user003 / password → 田中 太郎 (営業部 / taro.tanaka@company.com)')
    print('\n【未登録ユーザー（LDAP認証で自動登録）】')
    print('- user002 / password → 佐藤 次郎 (人事部 / jiro.sato@company.com)')

if __name__ == '__main__':
    init_database()
