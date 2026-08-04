import json
import random
import string
import time
import urllib.request
import streamlit as st


# ==========================================
# 1. Guerrilla Mail クラス
# ==========================================
class GuerrillaMail:

    def __init__(self):
        self.session_cookie = None
        self.email = ""

    def create_email(self):
        url = "https://www.guerrillamail.com/ajax.php?f=get_email_address"
        req = urllib.request.Request(
            url, headers={"User-Agent": "Mozilla/5.0"}
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode())
                self.email = data.get("email_addr", "")
                self.session_cookie = resp.headers.get("Set-Cookie")
                return self.email
        except Exception:
            return "エラー: アドレス取得失敗"

    def get_messages(self):
        url = "https://www.guerrillamail.com/ajax.php?f=check_email&seq=0"
        req = urllib.request.Request(
            url, headers={"User-Agent": "Mozilla/5.0"}
        )
        if self.session_cookie:
            req.add_header("Cookie", self.session_cookie)
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode())
                return data.get("list", [])
        except Exception:
            return []


# ==========================================
# 2. Mail.tm クラス
# ==========================================
class MailTm:

    def __init__(self):
        self.base_url = "https://api.mail.tm"
        self.email = ""
        self.token = ""

    def create_email(self):
        try:
            req = urllib.request.Request(
                f"{self.base_url}/domains",
                headers={"User-Agent": "Mozilla/5.0"},
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                domains = json.loads(resp.read().decode())["hydra:member"]
                domain = domains[0]["domain"]

            username = "".join(
                random.choice(string.ascii_lowercase + string.digits)
                for _ in range(10)
            )
            self.email = f"{username}@{domain}"
            password = "Password123!"

            payload = json.dumps(
                {"address": self.email, "password": password}
            ).encode("utf-8")
            req_acc = urllib.request.Request(
                f"{self.base_url}/accounts",
                data=payload,
                headers={
                    "Content-Type": "application/json",
                    "User-Agent": "Mozilla/5.0",
                },
            )
            with urllib.request.urlopen(req_acc, timeout=10):
                pass

            payload_token = json.dumps(
                {"address": self.email, "password": password}
            ).encode("utf-8")
            req_tok = urllib.request.Request(
                f"{self.base_url}/token",
                data=payload_token,
                headers={
                    "Content-Type": "application/json",
                    "User-Agent": "Mozilla/5.0",
                },
            )
            with urllib.request.urlopen(req_tok, timeout=10) as resp:
                self.token = json.loads(resp.read().decode())["token"]

            return self.email
        except Exception as e:
            return f"エラー: Mail.tm 作成失敗 ({e})"

    def get_messages(self):
        if not self.token:
            return []
        req = urllib.request.Request(
            f"{self.base_url}/messages",
            headers={
                "Authorization": f"Bearer {self.token}",
                "User-Agent": "Mozilla/5.0",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                return json.loads(resp.read().decode())["hydra:member"]
        except Exception:
            return []

    def get_message_detail(self, msg_id):
        req = urllib.request.Request(
            f"{self.base_url}/messages/{msg_id}",
            headers={
                "Authorization": f"Bearer {self.token}",
                "User-Agent": "Mozilla/5.0",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                return json.loads(resp.read().decode())
        except Exception:
            return None


# ==========================================
# 3. Streamlit UI 処理（ダークモード＆参考画像UI）
# ==========================================
st.set_page_config(page_title="安全・一時代替メール", layout="centered")

# ダークモードとカスタムUI用CSS
st.markdown(
    """
    <style>
    /* 全体背景（ダーク） */
    .stApp {
        background-color: #0d1117;
        color: #e6edf3;
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    }
    /* タイトルとサブテキストの中央揃え */
    .main-title {
        font-size: 32px;
        font-weight: 800;
        text-align: center;
        color: #ffffff;
        margin-bottom: 8px;
    }
    .sub-text {
        text-align: center;
        color: #8b949e;
        font-size: 14px;
        line-height: 1.6;
        margin-bottom: 25px;
    }
    /* アドレス表示ボックス */
    .address-display {
        background-color: #161b22;
        border: 1px solid #30363d;
        border-radius: 8px;
        padding: 10px 16px;
        font-family: monospace;
        font-size: 16px;
        color: #58a6ff;
        text-align: center;
        width: 100%;
    }
    /* ボタンデザイン */
    .stButton>button {
        background-color: #21262d !important;
        color: #c9d1d9 !important;
        border: 1px solid #30363d !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
        transition: all 0.2s ease;
    }
    .stButton>button:hover {
        background-color: #30363d !important;
        color: #ffffff !important;
        border-color: #8b949e !important;
    }
    /* 受信箱枠カード */
    .inbox-card {
        background-color: #161b22;
        border: 1px solid #30363d;
        border-radius: 12px;
        padding: 20px;
        margin-top: 20px;
    }
    </style>
""",
    unsafe_allow_html=True,
)

# 状態管理
if "client" not in st.session_state:
    st.session_state.client = MailTm()
if "email" not in st.session_state:
    st.session_state.email = st.session_state.client.create_email()

# --- タイトル部 ---
st.markdown(
    '<div class="main-title">安全・匿名の一時メールアドレス</div>',
    unsafe_allow_html=True,
)
st.markdown(
    """
    <div class="sub-text">
        その場で使える一時メールを生成。登録不要、プライバシー保護、テスト用途などに最適です。<br>
        スパムやボットから本来の受信箱を保護します。
    </div>
""",
    unsafe_allow_html=True,
)

# --- アドレス操作エリア ---
col_addr, col_change = st.columns([3, 1])

with col_addr:
    st.markdown(
        f'<div class="address-display">{st.session_state.email}</div>',
        unsafe_allow_html=True,
    )

with col_change:
    if st.button("アドレスを変更", use_container_width=True):
        st.session_state.client = MailTm()
        st.session_state.email = st.session_state.client.create_email()
        st.rerun()

st.write("")

# --- 受信箱エリア ---
client = st.session_state.client
messages = client.get_messages()

col_inbox_title, col_status = st.columns([2, 1])
with col_inbox_title:
    st.markdown("### 受信箱")
with col_status:
    st.write(f"✉️ **{len(messages)}** emails")

# アドレスコピー用のテキスト入力（タップでコピー用）
st.text_input(
    "アドレスをコピー",
    value=st.session_state.email,
    label_visibility="collapsed",
    key="copy_field",
)

st.write("")

# メール一覧
if not messages:
    st.markdown(
        """
        <div style="text-align: center; padding: 40px; color: #8b949e;">
            <div>🔄 新着メールを待っています...</div>
        </div>
    """,
        unsafe_allow_html=True,
    )
    col1, col2, col3 = st.columns([1, 1, 1])
    with col2:
        if st.button("更新", use_container_width=True):
            st.rerun()
else:
    for msg in messages:
        if isinstance(client, GuerrillaMail):
            sender = msg.get("mail_from", "不明")
            subject = msg.get("mail_subject", "（件名なし）")
            body = msg.get("mail_excerpt", "")
            msg_id = msg.get("mail_id")
        else:
            detail = client.get_message_detail(msg["id"])
            if detail:
                sender = detail.get("from", {}).get("address", "不明")
                subject = detail.get("subject", "（件名なし）")
                body = detail.get("text") or detail.get("intro") or ""
                msg_id = msg["id"]
            else:
                continue

        with st.expander(f"{subject} — {sender}"):
            st.caption(f"送信者: {sender}")
            st.text_area(
                "本文", value=body, height=180, key=f"msg_{msg_id}"
            )

    col1, col2, col3 = st.columns([1, 1, 1])
    with col2:
        if st.button("更新", use_container_width=True):
            st.rerun()
