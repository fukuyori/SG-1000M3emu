# 検証の実行方法と結果

2026-12-21時点。コマンドはリポジトリのルートからPowerShellで実行する。PATH上の64ビット版`sigma`を使用する。この環境の確認版はFORTH/Sigma 0.15.6。試験の結果と実機での検証は区別する。

## 文書整備時に再実行した確認

```powershell
sigma emu/sega/play.fs --help
python emu/sega/tests/test_state.py
python emu/sega/tests/test_cart.py sigma
sigma emu/sega/tests/run-play.fs
```

| 試験 | 確認した結果 |
|---|---|
| `test_state.py` | 188項目、欠落0。VARIABLE・2VARIABLE・CREATE・VALUEが保存部品か除外理由に含まれること |
| `test_cart.py sigma` | 21 checks、0 wrong。読み込み、サイズ、マッパー、失敗時の保護など |
| `run-play.fs` | 365 checks、0 failures。時計・窓・入力・音声を差し替えたプレイヤー試験 |

状態形式も実行中の定義から確認した。形式8、本体127,524バイト＋ヘッダー114バイト＝127,638バイト。実際の窓や音声装置を使う試験は、この文書整備では再実行していない。

## FM高速化時の検証記録

同日の3366で、固定Cとの比較は1,516区間・914,666値、音声混合18シナリオ、FM状態117件、旧状態198件、互換I/O383件が成功した。ネイティブ演算と従来の演算分岐の両方を検証した。[条件・結果・生ログの場所](MASTER_SYSTEM_FM_PERFORMANCE.md)を参照。今回の文書整備でこれらすべてを再実行したという意味ではない。

音源単体の比較は次のコマンドで行う。Cコンパイラーは比較器の作成にだけ必要で、実行時の音源には不要。既存キャッシュを使う場合は`--reference`で参照元を指定できる。参照ファイルのGit blobとMITライセンスを照合する。

```powershell
python emu/sega/tests/test_ym2413.py --reference .work/mastersystem-fm/reference
python emu/sega/tests/test_fm_audio.py --reference .work/mastersystem-fm/reference
python emu/sega/tests/test_fm_state.py
python emu/sega/tests/test_state_compat.py
sigma emu/sega/tests/run-compat-io.fs
```

## 別途データや引数が必要な試験

| 試験 | 必要なもの |
|---|---|
| `test_cart.py SIGMA` | Sigmaの実行コマンドまたはパス。上の例では`sigma`を渡す |
| `test_msx_state.py --baseline FOLDER` | 形式5の基準ソース。既存の手元データは`.work/mastersystem-stage6/baseline-v5` |
| `test_multicart_state.py --baseline FOLDER` | 形式6の基準ソース。`.work/mastersystem-stage6/baseline-v6` |
| `test_sg_ram_state.py --baseline FOLDER` | 形式7の基準ソース。`.work/sg-ram/baseline-v7` |
| `test_retroregen_state.py ROM.zip` | 所有するRetroRegen SMS TestのZIP |
| `test_model.py FOLDER` | SingleStepTests/z80のデータ。この環境では未取得 |

基準ソースと第三者の試験データはリポジトリに同梱しない。`.work/`の存在を前提に、新しい環境ですべての試験がそのまま動くとは扱わない。ROMや私的な記録をGitへ追加しない。

## 過去の結果と未実施範囲

初期の段階1〜6、269,000件のCPU比較、ゲーム74本の状態継続、各CPUの速度などは[日本語説明書](emu/sega/README.ja.md)と[英語説明書](emu/sega/README.md)に過去の検証として残す。件数は当時の結果であり、今回の版での再実行結果ではない。

224行は診断ROMによる全画素・保存復元とMicro Machinesの利用者による動作確認を合わせて確認済み。[記録](MASTER_SYSTEM_DEMO_STAGE3.md)を参照。同作の表示行数は未計測。ゲームの長時間プレイや実機との完全一致は確認済みの範囲に含めない。
