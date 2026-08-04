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
st.set_page_config(page_title="仮メール DashBoard", layout="wide")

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
if "history" not in st.session_state:
    # {email: client_object} の形式で過去のアドレスを記憶
    st.session_state.history = {}

# ------------------------------------------
# サイドバー処理（アドレス発行・検索・履歴管理）
# ------------------------------------------
with st.sidebar:
    st.title("コントロール")

    service_choice = st.selectbox(
        "サーバーを選択", ["Mail.tm (推奨・高速)", "Guerrilla Mail"]
    )

    if st.button("新しい仮アドレスを発行", use_container_width=True):
        if "Mail.tm" in service_choice:
            new_client = MailTm()
        else:
            new_client = GuerrillaMail()

        new_email = new_client.create_email()

        if "エラー" not in new_email:
            st.session_state.client = new_client
            st.session_state.email = new_email
            # 履歴に追加
            st.session_state.history[new_email] = new_client
        st.rerun()

    st.divider()

    # --- 発行済みアドレスの検索・履歴管理 ---
    st.subheader("アドレス履歴・検索")

    if not st.session_state.history:
        st.caption("発行されたアドレスの履歴はまだありません")
    else:
        search_addr = st.text_input(
            "アドレス検索",
            placeholder="メールアドレスを入力...",
            label_visibility="collapsed",
        )

        # 検索キーワードでフィルター
        history_list = list(st.session_state.history.keys())
        if search_addr:
            history_list = [
                addr
                for addr in history_list
                if search_addr.lower() in addr.lower()
            ]

        if not history_list:
            st.caption("一致するアドレスが見つかりません")
        else:
            selected_email = st.selectbox(
                "表示するアドレスを選択",
                options=history_list,
                index=(
                    history_list.index(st.session_state.email)
                    if st.session_state.email in history_list
                    else 0
                ),
            )

            # 選択されたアドレスに切り替え
            if selected_email != st.session_state.email:
                st.session_state.email = selected_email
                st.session_state.client = st.session_state.history[
                    selected_email
                ]
                st.rerun()

    st.divider()

    # 自動更新機能
    auto_refresh = st.checkbox("自動更新を有効化")
    refresh_interval = st.selectbox(
        "更新間隔",
        [10, 30, 60],
        format_func=lambda x: f"{x}秒ごと",
        disabled=not auto_refresh,
    )


# ------------------------------------------
# メインエリア処理
# ------------------------------------------
st.title("仮メールアドレス")

if not st.session_state.email:
    st.info(
        "左側のサイドバーから「新しい仮アドレスを発行」をクリックしてください。"
    )
else:
    col_addr, col_copy = st.columns([3, 1])

    with col_addr:
        st.markdown(
            f"""
            <div style="background-color: #ffffff; padding: 15px 20px; border-radius: 8px; border: 1px solid #e2e8f0;">
                <div style="font-size: 11px; color: #64748b; font-weight: 600; text-transform: uppercase;">選択中のメールアドレス</div>
                <div style="font-size: 20px; font-weight: 700; color: #0f172a; margin-top: 2px; font-family: monospace;">{st.session_state.email}</div>
            </div>
        """,
            unsafe_allow_html=True,
        )

    with col_copy:
        st.text_input(
            "コピー用", value=st.session_state.email, key="copy_box"
        )

    st.write("")

    # メッセージの取得 ＆ メール本文内の検索
    client = st.session_state.client
    raw_messages = client.get_messages()

    col_title, col_search = st.columns([2, 2])
    with col_title:
        st.subheader(f"受信トレイ ({len(raw_messages)}件)")
    with col_search:
        search_msg = st.text_input(
            "メール内容の検索",
            placeholder="件名や送信者で検索...",
            label_visibility="collapsed",
        )

    filtered_messages = []
    if raw_messages:
        for msg in raw_messages:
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

            if search_msg:
                q = search_msg.lower()
                if (
                    q not in sender.lower()
                    and q not in subject.lower()
                    and q not in body.lower()
                ):
                    continue

            filtered_messages.append(
                {
                    "id": msg_id,
                    "sender": sender,
                    "subject": subject,
                    "body": body,
                }
            )

    if not filtered_messages:
        if search_msg:
            st.warning("検索条件に一致するメールは見つかりませんでした。")
        else:
            st.info("まだメールは届いていません。")
    else:
        for item in filtered_messages:
            with st.expander(f"{item['subject']} — {item['sender']}"):
                st.caption(f"送信者: {item['sender']}")
                st.text_area(
                    "本文",
                    value=item["body"],
                    height=200,
                    key=f"msg_{item['id']}",
                )

    if auto_refresh:
        time.sleep(refresh_interval)
        st.rerun()
