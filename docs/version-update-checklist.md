# バージョン更新時の確認対象

2026-12-18時点では、このリポジトリにアプリ用のVERSIONファイルはない。使用するFORTH/Sigmaのバージョンと、エミュレーターの版・状態保存形式を区別する。

- アプリの版番号を導入・変更する場合は、その定義元を本書に追記する。
- README.md、docs/emu/sega/README.md、README.ja.md：必要なSigma版、使用方法、互換性、変更後の試験結果。
- docs/COMPATIBILITY.md、docs/TESTING.md：公開CLIと内部モデルの対応範囲、保存形式のサイズ、試験件数・前提データ・確認日。過去の結果と今回の再実行を区別する。
- emu/sega/state.fsのSTATE-VERSION：保存形式を変える場合のみ。旧形式の読み込み方針と試験も更新する。
  - 形式6では旧V5表と受入構成を固定し、新MSXマッパーへの旧形式1〜5の読込みを拒否する。bodyのサイズが同じでもversionの意味を維持する。
  - 形式7は旧V6表・容量と方式のdomainを固定し、MAPPER-LINKEDを追加する。新複数ゲーム方式と1MiB超ROMへ旧状態を変換しない。ROM上限・ZIP内非圧縮サイズ・CLIの実際のhelp・英日説明も同時に更新する。
  - 形式8は旧V7表とdomainを固定し、SG追加RAMの9/10を識別する。bodyは形式7と同長でも新SGへ旧形式1〜7を変換しない。profiles.fs、cartridge.fs、sega.fsの機種・容量・初期化条件、CLIと英日説明、実V7継続試験を同時に確認する。
- scripts/build-release.ps1：単体実行ファイル名、収録ファイル、依存物、起動確認。
- LICENSES/emu2413.txtとscripts/build-release.ps1：YM2413はプレイヤーへ組込み済み。上流の著作権・MIT許諾文を配布先licenses/emu2413.txtへ収録する。
- scripts/build-installer.ps1：必須の-Version、Windows用の数値版、出力名。アプリの版はSigmaや状態保存形式の番号と区別する。
- installer/sg1000m3.iss：表示する版・数値版、収録ファイル、固定AppId。版の更新だけでAppIdを変更しない。
  - 配布ファイルを追加・変更するときは、scripts/build-installer.ps1のpayloadとInno定義の12ファイルの許可リストを同時に更新する。ROM・BIOS・セーブ・私的ファイルを含めない。
- scripts/sign.ps1、scripts/sign-file.ps1、配布用スクリプト：-Sign／CODESIGN_CERTによる実行ファイル・インストーラー・アンインストーラーの署名と検証。
- docs/DISTRIBUTION.md：作成手順、必要なツール、署名、入出力と上書き方針。
- docs/HANDOFF.md：実装済み・検証済み・未確認の範囲。

2026-12-18の拡張段階1ではSTATE-VERSIONを1から2へ変更し、旧形式専用の読み込みを残した。英日説明書と互換試験も更新済み。アプリの版番号は未導入で、パッケージ作成、タグ、リリース公開は行っていない。
