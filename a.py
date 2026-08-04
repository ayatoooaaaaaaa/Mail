import json
import random
import string
import time
import urllib.request
import streamlit as st  # ← これを追加して上部に移動しました！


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
    page_title="ぽっとめーる 💌", page_icon="💌", layout="centered"
)

# 🌸 カスタムCSSでデザインをかわいく調整
st.markdown(
    """
    <style>
    /* 全体のフォントや背景の雰囲気を調整 */
    .stApp {
        background-color: #fdfbf7;
    }
    /* メインタイトルの装飾 */
    h1 {
        color: #ff6b81 !important;
        font-family: 'Helvetica Neue', sans-serif;
        text-align: center;
    }
    /* ボタンをピンク＆丸みのあるかわいらしいデザインに */
    .stButton>button {
        background-color: #ff85a2 !important;
        color: white !important;
        border-radius: 20px !important;
        border: none !important;
        font-weight: bold !important;
        box-shadow: 0px 4px 10px rgba(255, 133, 162, 0.3);
        transition: all 0.3s ease;
    }
    .stButton>button:hover {
        background-color: #ff6b81 !important;
        transform: translateY(-2px);
    }
    /* 成功メッセージ枠（発行されたアドレス部分） */
    .stAlert {
        border-radius: 15px !important;
        background-color: #ffeef2 !important;
        color: #d63031 !important;
        border: 1px solid #ffccd5 !important;
    }
    </style>
""",
    unsafe_allow_html=True,
)

# タイトル表示
st.title("💌 ぽっとめーる 🌸")
st.caption("✨ すぐに使える、かんたん使い捨てメールサービス ✨")

# 状態保持
if "client" not in st.session_state:
    st.session_state.client = None
if "email" not in st.session_state:
    st.session_state.email = ""

# サービス選択
service_choice = st.selectbox(
    "🎀 どちらのメールを使いますか？",
    ["Mail.tm (おすすめ・爆速⚡)", "Guerrilla Mail (ゲリラメール)"],
)

st.write("")  # ちょっと間隔をあける

if st.button("✨ 新しいアドレスを発行する ✨", use_container_width=True):
    if "Mail.tm" in service_choice:
        st.session_state.client = MailTm()
    else:
        st.session_state.client = GuerrillaMail()

    st.session_state.email = st.session_state.client.create_email()

# アドレス発行後の表示
if st.session_state.email:
    st.markdown(
        f"""
        <div style="background-color: #fff0f5; padding: 15px; border-radius: 12px; border: 2px dashed #ffb6c1; text-align: center; margin-top: 15px;">
            <span style="font-size: 14px; color: #888;">あなたのメールアドレス</span><br>
            <span style="font-size: 20px; font-weight: bold; color: #ff4757;">{st.session_state.email}</span>
        </div>
    """,
        unsafe_allow_html=True,
    )

    st.write("")

    col1, col2 = st.columns([3, 1])
    with col2:
        if st.button("🔄 最新にする"):
            st.rerun()

    st.subheader("📥 受信ばこ")
    client = st.session_state.client
    messages = client.get_messages()

    if not messages:
        st.info("まだメールは届いていません💭 届くまで待ってみてね！")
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

            with st.expander(f"✉️ {subject} （差出人: {sender}）"):
                st.text_area(
                    "本文",
                    value=body,
                    height=150,
                    key=f"msg_{msg.get('id', random.randint(0, 10000))}",
                )
