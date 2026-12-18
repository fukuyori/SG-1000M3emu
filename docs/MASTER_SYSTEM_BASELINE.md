# 段階0：変更前の基準結果

2026-12-18、tque 3195。新機能を実装する前の本リポジトリのコードで取得した。変更前のHEADは104f5d2979d4315d49c67049be59caac96b85e18。以降の文書コミットは実行結果に影響しない。

## 環境

- Windows、AMD Ryzen 7 7700。CPU名はレジストリのProcessorNameStringで確認。
- Python 3.14.3。
- Sigma：`C:\Program Files\FORTH Sigma\sigma.exe`。実行ファイル内の製品表記は`FORTH/Sigma 0.15.3 MIT License`。ファイルバージョンのメタデータは空で、製品表記はバイナリー内の文字列として確認したもの。
- SigmaのSHA-256：`3DB5BC44453C595850889D1D4B12E721B92787A10CE032785CDD4DAD743779EA`。
- ログはGit除外の`.work/mastersystem-stage0/`。ROMは元のZIPから読み、他へコピーしていない。合成試験用カートリッジだけは同ディレクトリで新規生成した。

## 自動試験

PowerShell、リポジトリのルートで実行。`$sigmaExe`は上記の実行ファイル。

| コマンド | 結果 | ログ |
|---|---|---|
| `& $sigmaExe emu/z80/tests/run.fs` | 61 checks, 0 failures、終了0 | z80-tests.log |
| `python emu/sega/tests/test_cart.py $sigmaExe` | 21 checks, 0 wrong、終了0 | cart-tests.log |
| `python emu/sega/tests/test_state.py` | 154 names, 0 missing、終了0 | state-coverage.log |
| `& $sigmaExe emu/sega/tests/run-play.fs` | 270 checks, 0 failures、終了0 | play-tests.log |
| `python emu/sega/tests/compare_sega.py $sigmaExe 64 1 6` | 64 programs of 6 pictures, 0 different、終了0。59プログラムがループを複数回通過 | compare-1.log |

Pythonの一時ディレクトリを使うcartとcompareは、最初の制限環境でアクセス拒否になった。同じコマンドを制限外で再実行した上表の結果を採用した。試験内容を省略して合格としたものではない。

`test_model.py`のSingleStepTests/z80データは手元にないため、この時点では未実行。ZEXALL、ZEXDOC、公開VDP試験、全75本の長時間実行、実際の窓・音・パッドの操作も今回は未実施。過去の合格記録を今回の結果には含めない。

## 保存・復元

SC-3000の実ゲームがないため、独自に生成した32 KiBの合成プログラムを使用。DI、スタック設定、PSGのトーン設定の後、JRで待つ。市販ゲームのコピーではない。

```powershell
& $sigmaExe emu/sega/tests/state-try.fs --sc .work/mastersystem-stage0/synthetic.sc 21 6 .work/mastersystem-stage0/synthetic.state
& $sigmaExe emu/sega/tests/state-try.fs --sc .work/mastersystem-stage0/synthetic.sc load 6 .work/mastersystem-stage0/synthetic.state
```

同プロセスのon/backはともに`EE6BD5765981BDEA`でsame、新プロセスのloadも同じ値、両方終了0。SG・SMSの保存操作はrun-playの既存試験に含まれるが、今回実ゲームを使った保存・復元の追加試験は行っていない。

## 速度

`emu/sega/bench/speed.fs`を使用し、300フレームの準備後の600フレームを測定。各条件2回を順に実行し、ROM調査と自動比較の終了後に測った。窓・音声装置は使わず、エミュレーター内のPSG標本生成は含む。

| 条件 | 1回目 ms/フレーム | 2回目 ms/フレーム |
|---|---:|---:|
| SG-1000、Zaxxon、NTSC | 3.39 | 3.45 |
| 現行SMS、Alex Kidd in Miracle World、NTSC | 5.06 | 5.04 |
| 現行SMS、Golden Axe、NTSC | 5.62 | 5.69 |
| 現行SMS、Back to the Future Part III、PAL | 5.15 | 5.11 |
| SC-3000、上記の合成プログラム、NTSC | 2.08 | 2.08 |

実行例：`& $sigmaExe emu/sega/bench/speed.fs [--pal] '対象ZIPの元のパス'`。合成SCのみ`--sc .work/mastersystem-stage0/synthetic.sc`を使う。SCの値は軽い合成処理の基準であり、BASICや市販ゲームの速度を示さない。

今回測った窓なしの処理時間はNTSC約16.69 ms、PAL約20.12 msの1フレーム時間内だった。窓の描画、実際の音切れ、入力遅延を検証した結果ではない。今後も同じ実行ファイル・同じ対象・同じ測り方で比較する。

実行時には既存の`WARNING: SAME NAME WORD EXISTS`が出るが、上記の試験結果と終了コードは成功だった。警告を新機能の失敗と混同せず、別のメッセージが出た場合はログを調べる。
