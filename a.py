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
# 3. Streamlit UI 処理
# ==========================================
st.set_page_config(
    page_title="仮メールアドレス生成", layout="centered"
)

# モダン・シックなCSS装飾
st.markdown(
    """
    <style>
    /* 全体背景とフォント */
    .stApp {
        background-color: #f8f9fa;
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    }
    /* メインタイトル */
    h1 {
        color: #1a1a1a !important;
        font-weight: 700;
        letter-spacing: -0.5px;
        text-align: center;
        margin-bottom: 5px;
    }
    /* サブテキスト */
    .stCaption {
        text-align: center;
        color: #6c757d !important;
        margin-bottom: 25px;
    }
    /* ボタンデザイン */
    .stButton>button {
        background-color: #0f172a !important;
        color: #ffffff !important;
        border-radius: 8px !important;
        border: none !important;
        font-weight: 600 !important;
        padding: 10px 20px !important;
        transition: all 0.2s ease;
    }
    .stButton>button:hover {
        background-color: #334155 !important;
        box-shadow: 0 4px 12px rgba(0,0,0,0.1);
    }
    /* 選択ボックス等の調整 */
    .stSelectbox label {
        font-weight: 600;
        color: #334155;
    }
    </style>
""",
    unsafe_allow_html=True,
)

# タイトル表示
st.title("仮メールアドレス生成")
st.caption("一時的に利用可能なメールアドレスを即時に発行します")

# 状態保持
if "client" not in st.session_state:
    st.session_state.client = None
if "email" not in st.session_state:
    st.session_state.email = ""

# サービス選択
service_choice = st.selectbox(
    "サーバーの選択",
    ["Mail.tm (推奨・高速)", "Guerrilla Mail"],
)

st.write("")

if st.button("アドレスを発行する", use_container_width=True):
    if "Mail.tm" in service_choice:
        st.session_state.client = MailTm()
    else:
        st.session_state.client = GuerrillaMail()

    st.session_state.email = st.session_state.client.create_email()

# アドレス発行後の表示
if st.session_state.email:
    st.markdown(
        f"""
        <div style="background-color: #ffffff; padding: 20px; border-radius: 10px; border: 1px solid #e2e8f0; text-align: center; margin-top: 20px; box-shadow: 0 2px 4px rgba(0,0,0,0.02);">
            <div style="font-size: 12px; color: #64748b; font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px;">Issued Email Address</div>
            <div style="font-size: 22px; font-weight: 700; color: #0f172a; margin-top: 5px; font-family: monospace;">{st.session_state.email}</div>
        </div>
    """,
        unsafe_allow_html=True,
    )

    st.write("")

    col1, col2 = st.columns([3, 1])
    with col2:
        if st.button("更新"):
            st.rerun()

    st.subheader("受信トレイ")
    client = st.session_state.client
    messages = client.get_messages()

    if not messages:
        st.info("新しいメッセージはありません。")
    else:
        for msg in messages:
            if isinstance(client, GuerrillaMail):
                sender = msg.get("mail_from", "不明")
                subject = msg.get("mail_subject", "（件名なし）")
                body = msg.get("mail_excerpt", "")
            else:
                detail = client.get_message_detail(msg["id"])
                if detail:
                    sender = detail.get("from", {}).get("address", "不明")
                    subject = detail.get("subject", "（件名なし）")
                    body = detail.get("text") or detail.get("intro") or ""
                else:
                    continue

            with st.expander(f"{subject} — {sender}"):
                st.text_area(
                    "本文",
                    value=body,
                    height=150,
                    key=f"msg_{msg.get('id', random.randint(0, 10000))}",
                )
