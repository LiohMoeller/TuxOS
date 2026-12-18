# TuxOS

**あなたのコンピューターに Linux を。**

[Deutsch](README.md) · [English](README.en.md) · [Français](README.fr.md) · [Italiano](README.it.md) · [Español](README.es.md) · [Nederlands](README.nl.md) · [Português (Brasil)](README.pt-BR.md) · 日本語

TuxOS は **KDE Plasma** と不変の Debian Sid ベースを組み合わせたデスクトップ OS です。Wayland 上で動作し、デスクトップを自由にカスタマイズできます。追加アプリは Discover から Flatpak として自分のアカウントにインストールします。ホームディレクトリは LUKS2 で暗号化されます。

TuxOS は Tuxphone のデスクトップ版に相当する独立したプロジェクトです。両者は技術基盤と Tuxupdate を共有します。スマートフォン、オンラインアカウント、クラウドサービスは不要です。

## コンピューターとイメージ

| プラットフォーム | 開発状況 |
| --- | --- |
| Intel / AMD PC（64 ビット、UEFI） | 開発中 |
| QEMU（AMD64、UEFI） | 仮想マシンでテスト済み |

> [!WARNING]
> TuxOS は初期開発段階です。承認済みの ISO はまだありません。インストーラーは専用の仮想テストディスクのみを受け付けます。**インストールすると対象ディスクの全データが消去されます。** まだ業務用 PC では使用しないでください。

[ビルドとテスト結果](https://github.com/LiohMoeller/TuxOS/actions) · [ビルド 32 の QEMU 画像](https://github.com/LiohMoeller/TuxOS/actions/runs/50163060542)

**QEMU（AMD64）用テスト ISO：** [最新の CI ビルド](https://github.com/LiohMoeller/TuxOS/actions/workflows/preview.yml) · [テスト済みビルド 35](https://github.com/LiohMoeller/TuxOS/actions/runs/50261124669)。2 日以内に成功した実行を選び、「Artifacts」から `unqualified-ci-media` をダウンロードしてください（GitHub へのログインが必要です）。アーカイブには ISO と検証用ファイルが入っています。成果物の有効期限は 2 日間です。隔離された QEMU テスト用 VM 専用であり、承認済みの ISO ではありません。

## QEMU で TuxOS を試す

テスト用 VM は UEFI、2 CPU コア、6 GiB RAM、空の 64 GiB 仮想 SSD を使用します。必要な最小容量はイメージによって異なります。[ビルドガイド](docs/build.md) に従ってテストイメージを作成し、署名と SHA-256 チェックサムを検証してください。同梱のテスト証明書だけでは真正性を確認できません。

ISO を仮想光学ドライブに接続して起動し、TuxOS を試す、またはインストールする項目を選択します。ライブ環境の変更はシャットダウン時に失われます。

## グラフィカルインストーラーで TuxOS をインストール

ライブデスクトップから **TuxOS をインストール** を開きます。

### 1. 言語を選ぶ

ようこそ画面では TuxOS の特徴を紹介し、インストールを案内します。

![TuxOS インストーラーのようこそ画面（ビルド 32）](docs/screenshots/TuxOS-20261217213544-ja.webp)

### 2. キーボードと地域を設定

キーボード配列を選び、特殊文字を入力して確認します。地域とタイムゾーンを設定します。

### 3. ディスクを選びアカウントを作成

空の仮想 SSD を選び、アカウントとコンピューター名を設定し、長く固有のパスワードを指定します。同じパスワードで暗号化されたホームを解除します。

### 4. インストールを確認

設定の概要と対象ディスクを確認します。明示的に承認するまでインストールは始まりません。電源を切らず、正常に完了した後の再起動時に ISO を取り外します。

## 初回起動

Plasma Login Manager で新しいアカウントにログインすると、KDE Plasma が開きます。

![Plasma ログイン画面（ビルド 32）](docs/screenshots/TuxOS-20261217213544-greeter.webp)

パスワードは安全に保管してください。パスワードや事前に設定した復旧手段がない場合、データにアクセスできなくなる可能性があります。別の場所に暗号化バックアップを保存してください。

## アプリをインストール

Firefox、Dolphin、Konsole、Kate、Ark、Spectacle、Gwenview、Okular などを搭載しています。**Discover** から自分のアカウント用に設定された Flathub の Flatpak をインストール・更新できます。一覧が空の場合はインターネット接続を確認して Discover を再起動します。`flatpak remotes --user` でソースを確認できます。

![インストール済み Plasma デスクトップの Discover（ビルド 27）](docs/screenshots/TuxOS-20261217202918-desktop.webp)

## アップデート方法

システムは **Tuxupdate**、アプリは Discover で更新します。不変のベース全体を更新するため、apt による個別のシステムパッケージ更新は行いません。2 つのシステムスロットにより以前の利用可能なバージョンに戻せますが、個人ファイルや設定は復元されません。

![Tuxupdate alpha8 – システムアップデート（ビルド 32）](docs/screenshots/TuxOS-20261217213544-tuxupdate.webp)

[ビルドワークフロー](https://github.com/LiohMoeller/TuxOS/actions/workflows/preview.yml) は関連変更時、手動実行時、毎週月曜日にイメージを作成します。公開アップデートチャンネルは未承認です。

## サポートとライセンス

問題がある場合はイメージのバージョンとエラーを添えて [報告](https://github.com/LiohMoeller/TuxOS/issues) してください。ログから個人情報を削除します。

[アーキテクチャ](docs/architecture.md) · [セキュリティ](docs/security.md) · [テスト結果](docs/validation.md)

独自コードは [GPL-3.0-or-later](LICENSE) です。画像やアイコンのライセンスは [クレジット](branding/CREDITS) を参照してください。

関連プロジェクト: [Tuxphone](https://github.com/LiohMoeller/Tuxphone) · [Tuxupdate](https://github.com/LiohMoeller/Tuxupdate)
