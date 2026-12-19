# 段階3：後期VDPと可変表示行数

2026-12-19。3210・3211の実装と、3212の合成・回帰・提供ROM検証。[追加検証](MASTER_SYSTEM_DEMO_STAGE3.md)で、提供ROMの224行切替・保存復元と、オリジナル診断ROMの可視224／240行・全画素・保存復元を確認し、段階3を完了した。**市販ゲームの224行場面は未確認**のまま。[仕様](MASTER_SYSTEM_VDP_SPEC.md)、[状態移行設計](MASTER_SYSTEM_VDP_STATE_DESIGN.md)の方針Aに従う。

## 実装範囲

- 既存の`.sms`・`--sms`・`--model compat`は従来のVDP1を維持する。
- 内部モデル4は追加マスク付き初期VDP3、5は後期VDP2。両方をBOOT1の実験構成として識別する。公開CLIの実機プリセットは引き続き拒否する。
- 後期VDPの192／224行、PAL240行、背景表と縦スクロール、スプライトの終端・拡大、割り込みとVカウンターに対応した。初期VDP3だけにR3・R4・R6マスクを追加し、後期では初期用R2・R5マスクを適用しない。
- `DISPLAY-LINES`が有効高さ、`PICTURE-BYTES`が高さ×256、`MAX-PICTURE-BYTES`は61440。`FRAME`開始時に高さを確定し、完成画面を表示する間はその高さを維持する。
- フレーム途中の高さ変更は次フレーム反映という**プロジェクトの近似**。実機の反映時刻が判明した意味ではない。他のレジスターの既存更新時刻は変えていない。NTSC240は`UNSUPPORTED-VDP-MODE`（-4624）で停止し、192行等へ黙って置き換えない。
- 窓、描画、PPM、画面比較、replayの画面・音声境界を有効高さに合わせた。`try.fs`と`press.fs`は`NO-SEGA-TEST-START`を定義するとライブラリーとして読み込める。

## 状態形式と互換性

新しい形式3は最大画素領域と有効高さを保存し、現在の64bitセル環境では119934バイト（約117 KiB）。形式1・2は固定した旧bodyを読む。形式1は従来構成だけ、形式2は段階2のCM／CMramを含む構成だけで受理する。旧形式を実験VDPへ変換しない。

読込は長さ・ヘッダー・構成・保存高さを検証してから機械を変更する。旧状態の192行より下は0にし、新しい高さを192に初期化するが、保存されていたF-AT・LC・NEXT-LINEを初期値で上書きしない。F-Tだけを復元高さから再計算する。`.sav`の保護方針は維持する。

## 実行環境と試験

Windows、Ryzen 7 7700。実行はPowerShellからPATH上の`sigma`を使用した。今回の解決先は`C:\Program Files\FORTH Sigma\sigma.exe`、`sigma --version`は0.15.4、SHA-256は`E762B64AFA1F423267D5EC72C2F954848E9CB1BB9D410F04206ECF5B3F5AC156`。`D:\home\source\zig\forthz`はソース参照先で、その`zig-out`の実行ファイルは試験に使っていない。

| 試験 | 結果 |
|---|---|
| `sigma emu/z80/tests/run.fs` | 61件、失敗0 |
| `sigma emu/sega/tests/run-play.fs` | 335件、失敗0 |
| `sigma emu/sega/tests/run-mappers.fs` | 41件、失敗0 |
| `sigma emu/sega/tests/run-vdp-height.fs` | 1508件、失敗0 |
| `python emu/sega/tests/test_vdp_boundaries.py` | 129ケース・3143値、差異0 |
| `python emu/sega/tests/test_cart.py (Get-Command sigma).Source` | 21件、差異0 |
| `python emu/sega/tests/test_state.py` | 164項目、欠落0 |
| `python emu/sega/tests/test_state_compat.py` | 198件、差異0 |
| `python emu/sega/tests/test_mapper_state.py` | 28件、差異0 |
| `python emu/sega/tests/test_state_height.py` | 23シナリオ、失敗0 |
| `python emu/sega/tests/test_vdp_output.py` | 6シナリオ、失敗0 |
| `python emu/sega/tests/test_retroregen_state.py PATH/TO/RetroRegen-SMS-Test-latest.zip` | 実ROMの224行状態から4通り×20フレームの全PARTS・PCM、差異0 |
| `python emu/sega/tests/test_vdp_rom.py` | CPU経由の全画素・保存復元15シナリオ、差異0 |
| `python emu/sega/tests/compare_sega.py (Get-Command sigma).Source 64 1 6 PROFILE`、PROFILE＝0／4／5 | 各64本×6フレーム、差異0 |
| `sigma emu/sega/play.fs --help` | 既存の選択肢と未実装プリセットの表記を確認 |

境界試験は全Vカウンター列、全モード組合せ、行／フレームIRQ、高さ変更と他レジスターの即時反映、背景表の4基点、スクロール境界、D0終端、R2〜R6マスクと拡大の差を確認した。Pythonモデルはカウンターの列と各アドレス線の処理を別に記述する。replayは有効高さをテキスト状態に含め、画面と音声の長さ、末尾のメモリー、出力全長も照合する。

旧形式の試験は履歴`c2e3f57`のv1と`c40027a`のv2を実際に動かして合成ROMから生成した。SG／SC／SMSとNTSC／PAL、v2のCM／CMramを同／別プロセスで継続比較した。形式3では高さのラッチと要求レジスターが異なる状態も復元し、次フレーム後の全保存部品が一致した。壊れた高さや、lateの識別を偽造した旧bodyも機械を変更せず拒否した。

`sigma emu/sega/tests/run-host-height.fs`では、実際のnative窓で192→224→240→状態復元224→192の切替、描画完了API、画像矩形、描画先の保存・復元、同じPCMストリームでの書込継続を確認した。物理画面の提示時刻、音質の聴感、実パッド操作の確認ではない。再実行にはnative窓と音声装置、および`.work/mastersystem-stage3/`が必要。

## 速度

同じPATH上のSigma 0.15.4で`c40027a`と今回の実装を交互に各2回。既存`bench/speed.fs`で300フレーム準備後、600フレームを測定し、元のゲームZIPを直接読んだ。単位はms／フレーム。

| 対象（従来互換192行） | 変更前2回 | 今回2回 | 平均処理時間の変化 |
|---|---|---|---|
| SG Zaxxon | 3.450／3.492 | 3.452／3.462 | −0.41％ |
| SMS Alex Kidd | 5.195／5.123 | 5.523／5.430 | ＋6.15％ |
| SMS Golden Axe | 5.673／5.723 | 6.430／5.950 | ＋8.63％ |
| PAL BTTF3 | 5.153／5.162 | 5.443／5.425 | ＋5.36％ |

SMSの3例では処理時間が増加したが、NTSCの16.69ms／PALの20.12ms以内だった。Golden Axeは今回2回のばらつきがある。新しい224／240行や実音・実入力を含む速度は未測定。

## 提供ROMと残件

提供済み`TestSuite-SMS-0.36.zip`を元ZIPのまま内部モデル5で起動し、ボタン1でVideo Testsを開いた。メニューは目視確認したが、有効高さは192行のまま。224／240行の選択肢は確認できず、224行ゲームでの成功例とは扱わない。ROMの機種判定表示は実験構成を分類した結果であり、実機プリセットの完成を意味しない。

この後、提供ROMの追加検証とオリジナル診断ROMのCPU経由の継続描画を行った。[追加結果](MASTER_SYSTEM_DEMO_STAGE3.md)。段階3のROM経由の検証はこの組合せで完了とし、上のSMS Test Suiteのメニューだけを根拠にはしない。市販ゲームの224行場面、全75本の長時間試験、公開VDP試験の全項目、実機との高さ変更時刻の照合は未実施。NTSC240の同期乱れ、R3／R4の未調査の名前表副作用等は対象外のまま。

私的な実行ログ・画面・測定値はGit除外の`.work/mastersystem-stage3/`。ROMはコピー・変更・Git登録していない。版番号の変更、ビルド・パッケージ・タグ・リリースは行っていない。
