"""
LDAP認証のシミュレーター
本番環境では、実際のLDAPサーバーに接続して認証・情報取得を行う
"""

# テスト用のLDAPデータベース（本番環境ではLDAPサーバーから取得）
LDAP_USERS = {
    'user001': {
        'password': 'password',  # 本番環境ではLDAP認証
        'full_name': '山田 花子',
        'department': '開発部',
        'email': 'hanako.yamada@company.com'
    },
    'user002': {
        'password': 'password',
        'full_name': '佐藤 次郎',
        'department': '人事部',
        'email': 'jiro.sato@company.com'
    },
    'user003': {
        'password': 'password',
        'full_name': '田中 太郎',
        'department': '営業部',
        'email': 'taro.tanaka@company.com'
    },
    'user004': {
        'password': 'password',  # 本番環境ではLDAP認証
        'full_name': '山田 花子',
        'department': '開発部',
        'email': 'hanako.yamada@company.com'
    },
    'user005': {
        'password': 'password',
        'full_name': '佐藤 次郎',
        'department': '人事部',
        'email': 'jiro.sato@company.com'
    },
    'user006': {
        'password': 'password',
        'full_name': '田中 太郎',
        'department': '営業部',
        'email': 'taro.tanaka@company.com'
    }
}

def authenticate(unified_user_id, password):
    """
    LDAP認証をシミュレート
    
    Args:
        unified_user_id: 統一ユーザーID
        password: パスワード
        
    Returns:
        dict: 認証成功時はユーザー情報、失敗時はNone
        
    例：
        ldap_user = authenticate('user001', 'password')
        # 返却値：
        # {
        #     'unified_user_id': 'user001',
        #     'full_name': '山田 花子',
        #     'department': '開発部',
        #     'email': 'hanako.yamada@company.com'
        # }
    """
    user = LDAP_USERS.get(unified_user_id)
    
    if user and user['password'] == password:
        return {
            'unified_user_id': unified_user_id,
            'full_name': user['full_name'],
            'department': user['department'],
            'email': user['email']
        }
    
    return None

def get_user_info(unified_user_id):
    """
    統一ユーザーIDからLDAP情報を取得
    
    Args:
        unified_user_id: 統一ユーザーID
        
    Returns:
        dict: ユーザー情報、存在しない場合はNone
    """
    user = LDAP_USERS.get(unified_user_id)
    
    if user:
        return {
            'unified_user_id': unified_user_id,
            'full_name': user['full_name'],
            'department': user['department'],
            'email': user['email']
        }
    
    return None
