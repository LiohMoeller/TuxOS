# TuxOS

**あなたのコンピューターに Linux を。**

[Deutsch](README.md) · [English](README.en.md) · [Français](README.fr.md) · [Italiano](README.it.md) · [Español](README.es.md) · [Nederlands](README.nl.md) · [Português](README.pt-BR.md) · [日本語](README.ja.md)

TuxOS は AMD64 の PC やノートパソコン向けのモダンな Linux OS です。Debian Sid の新しいソフトウェアと KDE Plasma 6、Wayland を組み合わせています。読み取り専用のベースシステムは dm-verity で整合性を検証します。Discover から Flatpak アプリを導入し、Tuxupdate がシステム更新を管理します。Tuxphone のデスクトップ向け姉妹プロジェクトとして技術基盤を共有します。スマートフォン、オンラインアカウント、クラウドサービスは不要です。

> **開発状況:** 技術アルファ版です。ライブ起動、インストール、再起動、ログイン、Discover、更新と以前のバージョンへの復帰は QEMU でのテストに成功しています。承認済み ISO はまだありません。インストーラーは専用のテストディスクのみを受け付けます。一般公開用更新チャンネルと実機は未検証です。業務用 PC で使用しないでください。 [テスト結果](https://github.com/LiohMoeller/TuxOS/actions/runs/49836977307) · [ソースコード](https://github.com/LiohMoeller/TuxOS)

[プロジェクトサイト](https://liohmoeller.github.io/TuxOS/ja/) · [テスト結果 / QEMU](docs/validation.md)

## QEMU の実際の画面

![旧インストーラー · ようこそ](docs/screenshots/TuxOS-20261216134600-ja.png)

*これらは以前の開発段階の画面であり、新しいインストーラーではありません。*

[旧インストーラー · インストール完了](docs/screenshots/TuxOS-20261216140152-installed.png) · [仮想 SSD から起動後の Plasma ログイン](docs/screenshots/TuxOS-20261216144024-greeter.png)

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

## 関連プロジェクト

[Tuxphone](https://github.com/LiohMoeller/Tuxphone) · [Tuxupdate](https://github.com/LiohMoeller/Tuxupdate) · [開発に参加](https://github.com/LiohMoeller/TuxOS/issues)
