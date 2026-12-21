# 現在の対応範囲

2026-12-21時点。現在の実装、検証の限界、今後の対応が未定の機能をまとめる。起動方法とキー操作は[日本語の説明書](emu/sega/README.ja.md)、試験の実行方法は[検証手順](TESTING.md)を参照。

## 通常の起動で選べる構成

| 構成 | 指定方法 | 映像 | FM |
|---|---|---|---|
| SG-1000 | `.sg`または`--sg` | NTSC／PAL、192行 | なし |
| SC-3000／SK-1100付きSG | `.sc`または`--sc` | NTSC／PAL、192行 | なし |
| 従来のSMS互換構成 | `.sms`、`--sms`、`--model compat` | NTSC／PAL、192行 | なし |
| 日本版SMSの互換構成 | `--model jp-compat` | NTSC、192行 | なし |
| 日本版SMSのFM互換構成 | `--model jp-fm-compat` | NTSC、192行 | あり |
| Mark IIIの互換構成 | `--model mark3-compat` | NTSC、192行 | なし |
| Mark IIIのFM互換構成 | `--model mark3-fm-compat` | NTSC、192行 | あり |

上のSMS系構成は、合成した起動状態、I/O、音声などの互換方針を含む。実機と全動作が一致したことを示す名称ではない。FM付き構成の測定と回帰検証は[高速化の記録](MASTER_SYSTEM_FM_PERFORMANCE.md)にある。

機種を明示すれば、拡張子が`.bin`の生ROMも読める。例えば次の指定でSMSとして読む。マッパーと映像方式は対象に合わせる。

```powershell
sigma emu/sega/play.fs --sms --mapper codemasters --pal "game.bin"
```

この通常コマンドは従来の192行構成である。224行を使う場合は次の内部モデル設定が必要になる。

## 後期VDPと224／240行

内部モデル5は192／224行とPALの240行に対応する。通常CLIの`--model sms-export-late`は予約名として拒否されるため、ライブラリー経由でROMを読み込んだ後、`5 MODEL-ID !`を設定してから`MACHINE-START`する。

Micro Machinesは後期VDP・Codemastersマッパー・PAL構成でレモンが動作を確認した。[起動コマンドと確認範囲](MASTER_SYSTEM_DEMO_STAGE3.md)を参照。224行モードの動作確認は既存の診断ROM検証と合わせて完了している。同作の実行中の表示行数は取得していない。

## カートリッジと状態保存

- SG／SCのROMは48 KiBまで、SMSは2 MiBまで。マッパーの自動判定は行わず、既定はSG／SCの従来構成とSMSのセガ方式。
- SMSの明示指定は`sega`、`codemasters`、`codemasters-ram`、`msx`、`korean-188`、`korean-msx`、`korean-32k`、`hicom`。
- SGの追加RAMは`sg-castle`と`sg-taiwan-a`。SGかつ32 KiB ROM専用。[互換方針](SG_RAM_COMPAT.md)を参照。
- 状態保存は形式8、1ファイル127,638バイト。F9で保存、F12で読込、F10／F11で10スロットを切り替える。旧形式を読める構成には制約がある。[説明書](emu/sega/README.ja.md)を参照。
- WindowsでF10を使うにはSigmaの修正を含む版が必要で、この環境では0.15.6で利用者が確認済み。

## 未対応機能と近似

| 項目 | 現在の扱い |
|---|---|
| BIOSの実行 | 未対応。BIOSを含むSonicの既存検証ではSOFTWARE ERROR |
| 実機名モデル | `mark3`、`mark3-fm`、`sms-jp`、`sms-export-early`、`sms-export-late`は予約名として拒否 |
| NTSCの240行 | エラー-4624で停止 |
| 画面途中の表示行数変更 | 次のフレームから反映する近似 |
| ゲームギア本体 | 未対応。個別のカートリッジ回路対応とは別 |
| オープンバスの媒体差・反復変動 | 対応する互換構成では最後のデータバス値を保持する近似 |

未対応機能の実装範囲・優先順位・着手時期は未決定である。BIOSを次の実装対象にするなどの決定はしていない。その他の技術的制限は説明書の各節、根拠不足の仕様は[未解決事項](OPEN_ISSUES.md)を参照。

キーの誤操作対策、ゲームの動作確認、配布物の確認は、レモンの指示により残タスクから外した。現在は配布予定がない。既存の[配布スクリプトの手順](DISTRIBUTION.md)は、将来必要になった場合の資料として残す。
