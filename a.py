import json
import random
import select
import string
import sys
import time
import urllib.error
import urllib.parse
import urllib.request


# ==========================================
# 1. Guerrilla Mail クラス
# ==========================================
class GuerrillaMail:

    def __init__(self):
        self.base_url = "https://10minutemail.net/address.api.php"  # 互換API
        self.session_cookie = None
        self.email = ""

    def create_email(self):
        """アドレスを取得"""
        url = "https://www.guerrillamail.com/ajax.php?f=get_email_address"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode())
                self.email = data.get("email_addr", "")
                # クッキー（セッションID）を保持
                self.session_cookie = resp.headers.get("Set-Cookie")
                return self.email
        except Exception:
            return "エラー: アドレス取得失敗"

    def get_messages(self):
        """メール一覧を取得"""
        url = "https://www.guerrillamail.com/ajax.php?f=check_email&seq=0"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        if self.session_cookie:
            req.add_header("Cookie", self.session_cookie)

        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode())
                return data.get("list", [])
        except Exception:
            return []

    def print_message(self, msg):
        """表示処理"""
        print("\n📩 【Guerrilla Mail で新着メールを受信！】")
        print(f"送信者: {msg.get('mail_from', '不明')}")
        print(f"件名  : {msg.get('mail_subject', '（件名なし）')}")
        print("-" * 40)
        print("本文:")
        print((msg.get("mail_excerpt") or "").strip())
        print("-" * 40)


# ==========================================
# 2. Mail.tm クラス
# ==========================================
class MailTm:

    def __init__(self):
        self.base_url = "https://api.mail.tm"
        self.email = ""
        self.token = ""

    def create_email(self):
        """アカウント作成 ＆ トークン取得"""
        try:
            # ドメイン取得
            req = urllib.request.Request(
                f"{self.base_url}/domains", headers={"User-Agent": "Mozilla/5.0"}
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                domains = json.loads(resp.read().decode())["hydra:member"]
                domain = domains[0]["domain"]

            # アカウント作成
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
            with urllib.request.urlopen(req_acc, timeout=10) as resp:
                pass

            # ログイン（トークン取得）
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
        """メッセージ一覧を取得"""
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

    def print_message(self, msg):
        """詳細を取得して表示"""
        msg_id = msg["id"]
        req = urllib.request.Request(
            f"{self.base_url}/messages/{msg_id}",
            headers={
                "Authorization": f"Bearer {self.token}",
                "User-Agent": "Mozilla/5.0",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                detail = json.loads(resp.read().decode())
                print("\n📩 【Mail.tm で新着メールを受信！】")
                print(f"送信者: {detail.get('from', {}).get('address', '不明')}")
                print(f"件名  : {detail.get('subject', '（件名なし）')}")
                print("-" * 40)
                print("本文:")
                body = detail.get("text") or detail.get("intro") or ""
                print(body.strip())
                print("-" * 40)
        except Exception:
            pass


# ==========================================
# メイン処理
# ==========================================
if __name__ == "__main__":
    print("使用する使い捨てメールサービスを選んでください:")
    print("  [1] Guerrilla Mail (ゲリラメール)")
    print("  [2] Mail.tm (おすすめ・爆速/高確率で到達)")
    choice = input("選択 (1 または 2 を入力してEnter): ").strip()

    if choice == "1":
        client = GuerrillaMail()
        service_name = "Guerrilla Mail"
    else:
        client = MailTm()
        service_name = "Mail.tm"

    print("\nアドレスを発行中...")
    email = client.create_email()

    print("========================================")
    print(f" [{service_name}] メールアドレス:")
    print(f" {email}")
    print("========================================")
    print("【操作方法】")
    print(" ・[Enter] : 今すぐ手動更新")
    print(" ・'q' + [Enter] : 終了")
    print(" ・(放置していても5秒ごとに自動更新されます)\n")

    seen_ids = set()

    try:
        while True:
            # チェック処理
            messages = client.get_messages()
            for msg in messages:
                msg_id = msg.get("mail_id") or msg.get("id")
                if msg_id not in seen_ids:
                    seen_ids.add(msg_id)
                    client.print_message(msg)

            print(
                "\r🔄 待機中... ([Enter]で手動更新, 'q'で終了): ",
                end="",
                flush=True,
            )

            # キー入力待機
            user_input = None
            if sys.platform == "win32":
                import msvcrt

                start_time = time.time()
                input_chars = []
                while time.time() - start_time < 5:
                    if msvcrt.kbhit():
                        char = msvcrt.getch().decode("utf-8", errors="ignore")
                        if char in ("\r", "\n"):
                            user_input = "".join(input_chars).strip().lower()
                            print()
                            break
                        else:
                            input_chars.append(char)
                            print(char, end="", flush=True)
                    time.sleep(0.1)
            else:
                rlist, _, _ = select.select([sys.stdin], [], [], 5)
                if rlist:
                    user_input = sys.stdin.readline().strip().lower()

            if user_input is not None:
                if user_input == "q":
                    print("\n終了します。")
                    break
                else:
                    print("\n⚡ 手動更新中...")

    except KeyboardInterrupt:
        print("\n受信監視を終了しました。")