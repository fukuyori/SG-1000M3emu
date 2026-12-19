# バージョン更新時の確認対象

2026-12-18時点では、このリポジトリにアプリ用のVERSIONファイルはない。使用するFORTH/Sigmaのバージョンと、エミュレーターの版・状態保存形式を区別する。

- アプリの版番号を導入・変更する場合は、その定義元を本書に追記する。
- README.md、docs/emu/sega/README.md、README.ja.md：必要なSigma版、使用方法、互換性、変更後の試験結果。
- emu/sega/state.fsのSTATE-VERSION：保存形式を変える場合のみ。旧形式の読み込み方針と試験も更新する。
- scripts/build-release.ps1：単体実行ファイル名、収録ファイル、依存物、起動確認。
- LICENSES/emu2413.txtとscripts/build-release.ps1：YM2413はプレイヤーへ組込み済み。上流の著作権・MIT許諾文を配布先licenses/emu2413.txtへ収録する。
- 今後作成するInno Setup定義・インストーラー作成スクリプト：表示する版、出力名、-Sign／CODESIGN_CERTによる実行ファイル・インストーラー・アンインストーラーの署名。
- docs/HANDOFF.md：実装済み・検証済み・未確認の範囲。

2026-12-18の拡張段階1ではSTATE-VERSIONを1から2へ変更し、旧形式専用の読み込みを残した。英日説明書と互換試験も更新済み。アプリの版番号は未導入で、パッケージ作成、タグ、リリース公開は行っていない。
