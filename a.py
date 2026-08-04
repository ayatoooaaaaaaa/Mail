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
# 3. Streamlit UI 処理 (サイドバー配置・絵文字なし)
# ==========================================
st.set_page_config(page_title="仮メールアドレス生成", layout="wide")

# CSSでシックな見た目に調整
st.markdown(
    """
    <style>
    .stApp {
        background-color: #f8f9fa;
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    }
    .stButton>button {
        background-color: #0f172a !important;
        color: #ffffff !important;
        border-radius: 6px !important;
        border: none !important;
        font-weight: 600 !important;
    }
    .stButton>button:hover {
        background-color: #334155 !important;
    }
    </style>
""",
    unsafe_allow_html=True,
)

# 状態保持
if "client" not in st.session_state:
    st.session_state.client = None
if "email" not in st.session_state:
    st.session_state.email = ""

# サイドバー処理
with st.sidebar:
    st.title("コントロール")
    st.caption("設定と操作")

    service_choice = st.selectbox(
        "サーバーを選択", ["Mail.tm (推奨・高速)", "Guerrilla Mail"]
    )

    if st.button("仮アドレスを発行する", use_container_width=True):
        if "Mail.tm" in service_choice:
            st.session_state.client = MailTm()
        else:
            st.session_state.client = GuerrillaMail()

        st.session_state.email = st.session_state.client.create_email()

    st.divider()

    if st.session_state.email:
        if st.button("受信トレイを更新", use_container_width=True):
            st.rerun()

# メインエリア処理
st.title("仮メールアドレス")

if not st.session_state.email:
    st.info(
        "左側のサイドバーから「仮アドレスを発行する」をクリックしてください。"
    )
else:
    # 発行されたアドレスの表示カード
    st.markdown(
        f"""
        <div style="background-color: #ffffff; padding: 20px; border-radius: 8px; border: 1px solid #e2e8f0; margin-bottom: 25px;">
            <div style="font-size: 12px; color: #64748b; font-weight: 600; text-transform: uppercase;">発行済みのメールアドレス</div>
            <div style="font-size: 22px; font-weight: 700; color: #0f172a; margin-top: 4px; font-family: monospace;">{st.session_state.email}</div>
        </div>
    """,
        unsafe_allow_html=True,
    )

    st.subheader("受信トレイ")
    client = st.session_state.client
    messages = client.get_messages()

    if not messages:
        st.write("受信したメッセージはありません。")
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
                    height=200,
                    key=f"msg_{msg.get('id', random.randint(0, 10000))}",
                )
