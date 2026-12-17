# TuxOS

**あなたのコンピューターに Linux を。**

TuxOS は AMD64 PC 向けに Debian Sid、Plasma 6、Wayland を組み合わせたデスクトップです。Tuxphone と同じ Tuxupdate を使います。インストールにスマートフォン、オンラインアカウント、クラウドサービスは不要です。

![ライブデスクトップ上の TuxOS インストーラー](docs/screenshots/TuxOS-20261217202918-ja.webp)

![新しい Plasma ログインマネージャー](docs/screenshots/TuxOS-20261217202918-greeter.webp)

[インストール済み Plasma デスクトップと Discover](docs/screenshots/TuxOS-20261217202918-desktop.webp) · [Tuxupdate](docs/screenshots/TuxOS-20261217202918-tuxupdate.webp) · [ビルド 27 の QEMU スクリーンショット (20261217202918)](https://github.com/LiohMoeller/TuxOS/actions/runs/50150181095)

> 開発中です。承認済みの ISO はまだありません。[テスト結果](https://github.com/LiohMoeller/TuxOS/actions) の保存期間は限られています。インストール先は QEMU の専用テストディスクに限定しています。

## インストール

基準の仮想マシンは UEFI、CPU 2 コア、メモリー 6 GiB、空のディスク 64 GiB を使用します。必要な容量はイメージによって変わります。[ビルド手順](docs/build.md) に従い、別経路で取得した証明書の指紋と照合してから、SHA256SUMS の署名と各ファイルのハッシュを確認してください。同梱のテスト証明書だけでは出所を確認できません。

仮想マシンの光学ドライブから ISO を起動します。将来承認されたハイブリッド ISO を USB メモリーに書き込む際は KDE ISO Image Writer を使い、機種名と容量を確認してください。書き込み先のデータはすべて消えます。

ライブ環境の変更は終了時に消えます。「TuxOS をインストール」を開き、言語とキーボードを選んで入力を試します。地域、時刻、空のディスクを確認してアカウントを作成します。パーティションを確認して消去を承認すると、ディスク全体が初期化されます。デュアルブートは未対応です。正常に完了したら再起動時にメディアを取り外してください。

## アプリと暗号化

Dolphin、Konsole、Kate、Discover、Sid の Firefox を含みます。Flathub は各ユーザーの初回ログイン時にローカルの情報で設定します。アプリの取得にはインターネットが必要です。`flatpak remotes --user` で確認できます。初期設定後に削除した登録は復元しません。

最初のユーザーは sudo を使えます。systemd-homed はユーザー別の LUKS2 ホームを管理します。パスワード変更には `homectl passwd` を使います。空き容量を確認後、`sudo homectl create NAME --storage=luks --fs-type=ext4` で新しいアカウントを作成できます。Plasma のユーザー管理は検証中です。画面ロック中もデータにアクセスできる場合があります。ログアウトして `homectl inspect NAME` で確認してください。復旧手段がない場合、パスワードを失うとデータを取り戻せません。暗号化したバックアップを保管してください。

## 更新と復旧

システムには Tuxupdate を使い、apt での更新は避けてください。/usr と検証用ツリーに二組の領域を用意し、署名済みカーネルがバージョンを選びます。更新後は systemd-boot の以前の項目から旧システムに戻す設計です。個人ファイルや永続設定は元に戻りません。公開配信と自動復旧は検証中です。

Intel、AMD、Mesa、自由な NVIDIA ドライバー、Wi-Fi、音声、印刷は実機検証が必要です。独自の NVIDIA モジュールは含みません。出荷時の Secure Boot 鍵はテスト証明書を信頼しません。ホーム外のデータは[セキュリティ](docs/security.md)、設計は[構成](docs/architecture.md)、毎週月曜日のビルドと試験は[開発手順](docs/build.md)を参照してください。

独自コードは [GPL-3.0-or-later](LICENSE) です。第三者のライセンスは引き続き適用されます。NASA、VibeOS、Larry Ewing による Tux の[クレジット](branding/CREDITS)をご覧ください。
