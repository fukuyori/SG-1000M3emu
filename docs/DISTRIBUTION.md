# Windows配布用スクリプト

実行はPowerShellから行う。単体実行ファイルの作成にはPATHのフル版 `sigma`、インストーラーには `ISCC.exe`（Inno Setup 6）が必要。ROM・BIOS・ゲーム・セーブデータは配布物に含めない。

## 単体実行ファイル

```powershell
./scripts/build-release.ps1 -Sign
```

`build/app/sg1000m3.exe` と `dist/release` を作り直す。既存の同名出力は置き換えるため、残したい配布物は別名で保管してから実行する。アプリ、SDL3、説明書と本体・Sigma・SDL3・emu2413の許諾文を収録し、生成したアプリの `--help` を確認する。ビルドにはPATHのSigmaを使う。

## Inno Setupインストーラー

```powershell
./scripts/build-installer.ps1 -Version '<配布する版番号>' -Sign
```

`-Version` は必須。アプリの版番号はまだリポジトリに定義されていないため、配布する版を指定する。Sigmaの版や状態保存形式の番号を代用しない。受け付ける形式は `1.2.3`、`1.2.3.4`、`1.2.3-rc.1` のような数字3〜4組と任意の接尾辞。Windowsの数値メタデータには数字部分を4組にそろえて使用する。

既定の入力は `dist/release`、出力は `dist/installer/sg1000m3-<版番号>-setup.exe`。入力を隔離した作業領域へコピーしてからコンパイルするため、元の配布用アプリを署名し直したり書き換えたりしない。同名インストーラーが出力先に存在する場合は停止する。

別の入出力先やコンパイラーを使う場合は `-ReleaseDirectory`、`-OutputDirectory`、`-Compiler` を指定できる。実行ファイル、SDL3、説明書、必要な許諾文だけを収録する。インストールは利用者単位で、ROMの関連付け、PATH変更、自動起動は行わない。アンインストール時に利用者が追加したROMやセーブを一括削除する処理も追加していない。

## 電子署名

`CODESIGN_CERT` にWindows証明書ストア内の証明書のサブジェクト名を設定する。既存の `scripts/sign.ps1` に従い、Windows SDKまたはPATHの `signtool.exe` を使用する。必要なら `CODESIGN_TIMESTAMP_URL` でタイムスタンプURLを指定する。

`-Sign` を付けると、単体ビルドはアプリを署名する。インストーラー作成では隔離コピーのアプリを署名した後、Inno Setupの `SignTool` と `SignedUninstaller=yes` を使い、インストーラーとアンインストーラーを署名する。各ファイルにSHA-256署名とタイムスタンプを付け、`signtool verify /pa` が成功しなければ停止する。署名入口は `scripts/sign-file.ps1`。

Inno Setupが署名対象を渡す `$f` は引用符付きのファイル名へ展開される。[SignTool公式説明](https://jrsoftware.org/inno-setup/documentation/topic_setup_signtool.htm) と [SignedUninstaller公式説明](https://jrsoftware.org/inno-setup/documentation/topic_setup_signeduninstaller.htm) を参照。

`-Sign` なしでは未署名になる。スクリプトの動作確認に限って使用し、通常の配布では `-Sign` を付ける。これらのスクリプトはタグ作成やリリース公開を行わない。版の更新時は [確認対象](version-update-checklist.md) を参照。

## 確認結果（2026-12-19）

PATHのSigma 0.15.5で、Git管理対象だけを展開した私的コピーから単体アプリを作成し、収録ファイルだけで `--help` の起動を確認した。Inno Setup 6.7.3では、空白を含む作業・出力パス、数字3組＋接尾辞と数字4組＋接尾辞で未署名インストーラーを作成できた。

隔離試験33項目は成功。対象12ファイルの収録、追加したダミーROM名・私的ファイルの除外、既存出力の保護、不正な版・コンパイラー不在・空の許諾文・コンパイラー失敗の停止、release配下やjunction経由への出力拒否、入力ファイルのSHA-256不変、作業領域の後始末を確認した。

署名の代替処理では、隔離アプリとアンインストーラーへの引数を確認した。Inno Setupは実署名がない代替結果を拒否し、出力を公開しなかった。証明書を使った実署名、署名済インストーラーの完成、インストール・アンインストールの実行は未検証。証明書やタイムスタンプサービスへはアクセスしていない。

再現用スクリプトとログはGit除外の `.work/distribution-verify-20261219/` に保存した。試験用成果物も同領域内だけに置き、通常の `build/` と `dist/` は変更していない。
