# 追加提供された試験ROMの基準確認

追記：2026-12-19に[段階3の追加検証](MASTER_SYSTEM_DEMO_STAGE3.md)を実施した。以下は2026-12-18の5 ZIPの起動確認であり、現在の追加検証とは分けて扱う。

2026-12-18、tque 3203。レモンから指定された`roms/MasterSystemDemo`の5 ZIPを、コミットb017946の現行SMS互換構成で確認した。ゲーム75本の集計とは別の試験資料である。

ZIPは元の場所から読み、ROMの抽出保存・変更・Git登録は行っていない。画面とログはGit除外の`.work/mastersystem-demo/`に記録した。

| ZIP | ROMの実サイズ | NTSC、入力なし240フレーム後の確認 |
|---|---:|---|
| Color & Switch Test (Unknown) | 32 KiB | カラーバー、1P／2P・GUN・RESET／HOLDの表示を確認 |
| RetroRegen-SMS-Test-latest | 128 KiB | v0.1.11のタイトルとPRESS 1 TO BEGINを確認 |
| SMSmemtest_v0.40 | 64 KiB | v0.40、Press any button to startを確認 |
| TestSuite-SMS-0.36 | 32 KiB | Video／Audio／Pad／System Infoのメニューを確認。Model Mark III、Region International、TV 60Hzと表示 |
| SegaMasterSystem4MBEverdriveTest-SMS-1.00 | 4 MiB | 現上限1 MiBを超えるため読み込みを拒否。実行・試験画面の確認はしていない |

起動画面の確認であり、各試験の合格を確認した結果ではない。実際の窓・入力・音声出力も使っていない。Test Suiteの機種表示は実際の画面の値であり、現行構成が実在するマークIIIを厳密に再現する証拠とは扱わない。

実行には既存の`emu/sega/tests/press.fs`を使い、出力画像とログの両方を確認した。4 MiBの拒否は、この補助スクリプトがエラーを捕捉して表示するためプロセスの終了値だけでは判定できない。今回は拒否メッセージと画像が作られなかったことを確認した。

## 資料と利用条件

RetroRegenの同梱READMEは、本体8 KiB RAM、16 KiB VRAM、VDP、PSG、FM、コントローラー等の試験を説明している。標準セガマッパーの128 KiB ROMであり、ここでいう8 KiB work RAMはCodemastersの追加カートリッジRAMとは異なる。

同梱LICENSEは無償利用を認め、改変・派生版の作成や有償頒布等を制限している。本プロジェクトでは手元の未改変ZIPを試験に使い、ROMを配布物に含めない。他の試験ROMは今回のZIP内ではROM全体の利用許諾を確認できなかった。4 MiB試験に付属するビルドツールのLICENSEをROM全体のライセンスとは解釈しない。

## 次の利用方法

対応する段階で、メニュー操作を指定した実行と画面の確認を追加する。自動試験の結果、目視、聴感、実機での結果を区別する。4 MiB試験は容量上限とバンク幅の拡張時の候補であり、上限を緩めるだけで対応済みとはしない。
