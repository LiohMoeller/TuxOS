# TuxOS

**あなたのコンピューターに Linux を。**

[Deutsch](README.md) · [English](README.en.md) · [Français](README.fr.md) · [Italiano](README.it.md) · [Español](README.es.md) · [Nederlands](README.nl.md) · [Português (Brasil)](README.pt-BR.md) · 日本語

TuxOS で、Linux の自由をあなたのコンピューターに届けたいと考えています。**KDE Plasma** と変更不可の Debian Sid ベースを組み合わせることで、Wayland 上で動作し、好みに合わせて設定できるデスクトップを実現します。Discover を使えば、自分のアカウントに Flatpak アプリを追加でき、ホームディレクトリは LUKS2 による暗号化で保護されます。

スマートフォン向け Linux システムの Tuxphone をご存じかもしれません。TuxOS はそのデスクトップ向けプロジェクトで、技術基盤とアップデートアプリ Tuxupdate を共有しています。スマートフォンやオンラインアカウント、クラウドサービスを用意する必要はなく、TuxOS 単体で利用できます。

## TuxOS をダウンロード

| プラットフォーム | 開発状況 |
| --- | --- |
| Intel / AMD PC（64 ビット、UEFI） | 開発中 |

最初の ISO が承認され次第、チェックサムとともに [リリースページ](https://github.com/LiohMoeller/TuxOS/releases) で公開されます。

> [!WARNING]
> TuxOS は初期開発段階です。承認済みの ISO はまだありません。インストーラーは専用の仮想テストディスクのみを受け付けます。**インストールすると対象ディスクの全データが消去されます。** まだ業務用 PC では使用しないでください。

## グラフィカルインストーラーで TuxOS をインストール

インストールする準備ができたら、ライブデスクトップから **TuxOS をインストール** を開いてください。グラフィカルインストーラーが各手順を案内します。

以下は正常に完了した [ビルド 119](https://github.com/LiohMoeller/TuxOS/actions/runs/50680319895) の実際の画面です。ようこそ画面は日本語、続く手順は英語のテストシステムを示しています。ディスクとアカウントの情報は例です。

### 1. 言語を選ぶ

お好みの言語を選んでください。ようこそ画面では TuxOS の特徴が紹介され、次の手順へ進めます。

![言語を選ぶ (Build 119)](docs/screenshots/installer-119/installer-ja.png)

### 2. キーボードを設定する

物理キーボードの配列を選択し、入力欄で文字、数字、特殊文字が正しく入力できるか確認してください。

![キーボードを設定する (Build 119)](docs/screenshots/installer-119/keyboard.png)

### 3. 地域と時刻を設定する

日付、数字、時刻が正しく表示されるように、地域とタイムゾーンを選択します。

![地域と時刻を設定する (Build 119)](docs/screenshots/installer-119/region.png)

### 4. インストール先のドライブを選ぶ

現在のテスト版では、空の仮想 SSD を選択してください。ドライブ名と容量を慎重に確認します。**インストールすると選択したドライブの全データが消去されます。**

![インストール先のドライブを選ぶ (Build 119)](docs/screenshots/installer-119/drive.png)

### 5. アカウントを作成する

名前、ユーザー名、コンピューター名を入力し、長く固有のパスワードを設定してください。ログインと LUKS2 で暗号化されたホームディレクトリのロック解除に使います。

![アカウントを作成する (Build 119)](docs/screenshots/installer-119/account.png)

### 6. 設定を確認する

概要を確認し、特にインストール先のドライブに注意してください。ドライブ全体の消去を明示的に承認してからインストールを開始します。

![設定を確認する (Build 119)](docs/screenshots/installer-119/review.png)

### 7. TuxOS をインストールする

インストーラーが署名を確認し、システムを設定します。電源を入れたままにし、インストールメディアはまだ取り外さないでください。

![TuxOS をインストールする (Build 119)](docs/screenshots/installer-119/installation.png)

### 8. 再起動する

インストールが正常に完了したら、コンピューターを再起動し、インストールメディアを取り外してください。新しいアカウントでログインできます。

![再起動する (Build 119)](docs/screenshots/installer-119/complete.png)

## 初回起動

再起動したら、Plasma Login Manager で新しいアカウントにログインしてください。KDE Plasma のデスクトップがあなたを迎えます。

![Plasma ログイン画面（ビルド 32）](docs/screenshots/TuxOS-20261217213544-greeter.webp)

パスワードや事前に設定した復旧手段がないと、ファイルへアクセスできなくなる可能性があるため、パスワードは大切に保管してください。重要なファイルについては、別の場所にも暗号化したバックアップを保存することをおすすめします。

## アプリをインストール

TuxOS には Firefox、Dolphin、Konsole、Kate、Ark、Spectacle、Gwenview、Okular などのアプリが含まれています。さらに必要なアプリがあれば、**Discover** から自分のアカウント用に設定された Flathub の Flatpak をインストールしたり更新したりできます。一覧が空の場合は、インターネット接続を確認してから Discover を開き直してください。`flatpak remotes --user` で自分のアカウントに設定されているソースも確認できます。

![インストール済み Plasma デスクトップの Discover（ビルド 27）](docs/screenshots/TuxOS-20261217202918-desktop.webp)

## アップデート方法

コンピューターを最新の状態に保つには、システムの更新に **Tuxupdate** を、アプリの更新には Discover を使います。一般的な Debian のインストールとは異なり、TuxOS は apt で個々のシステムパッケージを更新するのではなく、変更不可のベース全体を更新します。2 つのシステムスロットにより、必要に応じて利用可能な以前のバージョンに戻せますが、個人ファイルや設定は元に戻りません。

![Tuxupdate alpha8 – システムアップデート（ビルド 32）](docs/screenshots/TuxOS-20261217213544-tuxupdate.webp)

[ビルドワークフロー](https://github.com/LiohMoeller/TuxOS/actions/workflows/preview.yml) は関連変更時、手動実行時、毎週月曜日にイメージを作成します。公開アップデートチャンネルは未承認です。

## サポートとライセンス

TuxOS をお試しいただき、ご感想をお聞かせいただけるとうれしいです。期待どおりに動作しない場合は、イメージのバージョンとエラーメッセージを添えて [問題を報告](https://github.com/LiohMoeller/TuxOS/issues) してください。ログを共有する前に、個人情報を取り除いてください。

[アーキテクチャ](docs/architecture.md) · [セキュリティ](docs/security.md) · [テスト結果](docs/validation.md)

独自コードは [GPL-3.0-or-later](LICENSE) です。画像やアイコンのライセンスは [クレジット](branding/CREDITS) を参照してください。

関連プロジェクト: [Tuxphone](https://github.com/LiohMoeller/Tuxphone) · [Tuxupdate](https://github.com/LiohMoeller/Tuxupdate)

## 開発者・テスター向け：QEMU で TuxOS を試す

[ビルドとテスト結果](https://github.com/LiohMoeller/TuxOS/actions) · [ビルド 32 の QEMU 画像](https://github.com/LiohMoeller/TuxOS/actions/runs/50163060542)

**QEMU（AMD64）用テスト ISO：** [最新の CI ビルド](https://github.com/LiohMoeller/TuxOS/actions/workflows/preview.yml)。2 日以内に成功した実行を選び、「Artifacts」から `unqualified-ci-media` をダウンロードしてください（GitHub へのログインが必要です）。アーカイブには ISO と検証用ファイルが入っています。成果物の有効期限は 2 日間です。隔離された QEMU テスト用 VM 専用であり、承認済みの ISO ではありません。


テスト用 VM は UEFI、2 CPU コア、6 GiB RAM、空の 64 GiB 仮想 SSD を使用します。必要な最小容量はイメージによって異なります。[ビルドガイド](docs/build.md) に従ってテストイメージを作成し、署名と SHA-256 チェックサムを検証してください。同梱のテスト証明書だけでは真正性を確認できません。

ISO を仮想光学ドライブに接続して起動し、TuxOS を試す、またはインストールする項目を選択します。ライブ環境の変更はシャットダウン時に失われます。

