# 段階2：Codemastersと8 KiB RAM

2026-12-18、tque 3188（子3204〜3206）。レモンの「実装したい」に従い、ROM方式と追加8 KiB揮発RAMを実装した。ゲームギア本体の対応は含まない。

## 動作

- `--mapper sega`：従来のセガ方式。無指定のSMSもこのまま。
- `--mapper codemasters`：16 KiBの3スロット、初期0・1・0、先頭1 KiBも可変。ROMスロット内のミラー書き込みで切り替える。
- `--mapper codemasters-ram`：さらにスロット1の指定のビット7で、$A000〜$BFFFに8 KiB RAMを出す。$8000〜$9FFFはROMのまま。RAMに割り当てた領域への書き込みはRAMを更新する。
- RAMを一旦無効にしても内容を保持する。電源入れ直しでは0初期化する。0はエミュレーターの方針で、実機RAMの電源投入値を保証する意味ではない。
- 揮発RAMは`.state`で復元する。Codemastersでは既存の`.sav`を読み書きしない。セガ方式の32 KiBセーブは維持する。
- 明示指定はSMS系だけに許可。重複・未知名・SG／SCとの不整合は拒否し、読み込み失敗時に現在のゲームとマッパーを置き換えない。ファイル名やサイズによる新しい自動推定は導入していない。

使用例：

```powershell
sigma emu/sega/play.fs --mapper codemasters game.sms
sigma emu/sega/play.fs --mapper codemasters-ram game.sms
```

内部ではMAPPER-KINDの2がROM方式、3が8 KiB RAM付き。既存のMAPPER・BANKS・CART-RAMの保存領域を再利用し、状態の部品サイズは変えていない。保存形式2の識別情報が両方式を区別し、形式1は拒否する。

## 検証

基準と同じSigma・PowerShellを使用し、以下はいずれも終了0。`$sigmaExe`は使用するSigmaの実行ファイル。

| 試験 | 結果 |
|---|---|
| `sigma emu/sega/tests/run-mappers.fs` | 41件、失敗0。8バンクの合成データでROM境界、ミラー、RAM両端、ON/OFF保持、電源初期化、セガとの差を確認 |
| `python emu/sega/tests/test_mapper_state.py $sigmaExe` | 20件、失敗0。両方式・NTSC/PAL、同/新プロセスの状態継続、旧形式拒否、任意サイズの既存.sav保護、失敗したセガ読込後のゲーム保持 |
| `sigma emu/sega/tests/run-play.fs` | 335件、失敗0。新CLI・順序・ZIP・既定への復帰・不正組み合わせを追加 |
| `python emu/sega/tests/test_cart.py $sigmaExe` | 21件、失敗0 |
| `python emu/sega/tests/test_state_compat.py $sigmaExe` | 180件、失敗0。実際の旧版ファイルとの互換性を再確認 |
| `python emu/sega/tests/test_state.py` | 163変数等、保存対象または除外理由の欠落0 |
| `python emu/sega/tests/compare_sega.py $sigmaExe 64 1 6` | 64プログラム×6フレーム、差異0 |
| `sigma emu/sega/play.fs --help` | 終了0、mapperの選択肢とRAMの扱いを実出力で確認 |

テスト用ROMは自作の合成データで、市販ROMを加工・コピーしていない。ログは`.work/mastersystem-stage2/`。実際のCodemastersゲーム、実機、音、入力、変更後速度は今回未検証。追加提供された5本の診断ROMの起動は[別記録](MASTER_SYSTEM_DEMO_BASELINE.md)で、Codemasters RAMの試験ではない。

後期VDPが必要なCodemastersゲームの画面互換性は段階3以降の確認に残る。容量上限は1 MiBのままで、4 MiB試験にはまだ対応していない。
