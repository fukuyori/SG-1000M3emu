# 引継ぎ

## 現在の位置（2026-12-19、段階3の追加ROM検証後）

レモンの再開指示と内部モデル4／5の承認により3210・3211を実装し、追加の「つづけて」により[提供ROMと自作診断ROMの検証](MASTER_SYSTEM_DEMO_STAGE3.md)を行った。RetroRegenの実ROMで224行への切替・状態保存復元、自作のZ80診断ROMで可視224／240行の全画素と保存復元を確認し、段階3を完了した。[段階3の結果と残件](MASTER_SYSTEM_STAGE3.md)を参照。市販ゲームの224行場面は未確認であり、検証済みとは報告しない。次は3190のI/O・メモリー制御・起動状態の仕様照合と実装。

- 後期VDPの192／224行とPAL240行、初期VDP3の追加マスク、可変画面・窓・出力、保存形式3と固定v1／v2移行を実装した。既存compatは維持。内部モデル4＝VDP3、5＝VDP2で両方BOOT1。公開実機CLIは未実装のまま拒否する。
- 高さはFRAME開始時に確定する承認済みの近似。他のレジスターの更新時刻は維持し、NTSC240は-4624で停止する。実機の途中変更の厳密再現ではない。
- 実行は**PATH上の`sigma`のみ**。今回は0.15.4、解決先とハッシュは段階3文書に記録した。`D:\home\source\zig\forthz`はソース参照先であり、そこの`zig-out`実行ファイルを使わない。
- 試験：VDP1508件、独立境界129ケース・3143値、run-play335件、マッパー41件、cart21件、旧状態198件、mapper状態28件、高さ／移行23シナリオ、PPM6シナリオ、coverage164項目欠落0。比較はモデル0／4／5で各64本×6フレーム差異0。実窓の高さ変更・状態復元・描画先・PCMストリームも確認。聴感や実パッド操作とは区別する。
- 追加試験：`test_retroregen_state.py`は提供ZIPを引数で受け取り、実ROMの224行状態から20フレームのPARTS・PCM継続を同／別プロセスで照合（4通り差異0）。`test_vdp_rom.py`は自作ROMを生成し、CPU・ポート経由の192／224／PAL240行の全画素と各8フレームの状態・PCMを照合（15シナリオ差異0）。ROMは配布しない。RetroRegenの自動試験・描画負荷、SMSmemtestのNTSC/PAL RAM・VRAM・SRAM等も確認。詳細は追加検証文書。
- 速度は同じSigmaで変更前と再比較。既存SMS3例の処理時間は約5〜9％増加したがフレーム時間内。224／240行での速度は未測定。全75本の長時間実行、実機、公開VDP全項目も未確認。
- 私的成果物は`.work/mastersystem-stage3/`。ROMは元ZIPのまま読み、Gitへ入れない。版変更・ビルド・配布・タグ・リリースは実施していない。
- 今回のレモンの指示で、検証後のタスク単位のcommit／push／remote確認／tque記録を許可済み。Gitとtqueの操作はメインのみ。次セッションは改めて有効な指示と現在状態を照合する。

以下は以前の停止時点の記録。未実装・実行体0.15.3という説明は当時の状態であり、上記の現在位置と区別する。

## 以前の停止位置（2026-12-18、方針A確定後）

レモンの最新指示は「Aとするが、ここで引き継ぎを作成して」。ここで実装を止めた。再開の依頼があるまでは次のコード変更へ進まない。ロクがメインを担当し、報告は日本語でレモンと呼ぶ。

### 決定事項

- 既存の`.sms`・`--sms`の動作を維持する。新機種は別指定とし、未実装の実機プリセットを黙って既存機へ置き換えない。
- 旧`.state`は、それを表現できる従来構成だけに読み込む。別構成への変換はしない。`.sav`は別に保護する。
- Codemastersの8 KiB揮発RAMは実装済み。無効化・再有効化では保持、電源入れ直しでは消去、`.state`で保存・復元、`.sav`は読み書きしない。GG本体の対応は含まない。
- **VDP方針Aは承認済み**：通常の192／224行とPAL240を先行。画面途中で高さを変えた場合は次フレーム反映という近似にする。NTSC240は未対応と明示する。これは実機のラッチ時刻が判明したという意味ではない。高さ以外の既存更新時刻までフレーム単位へ変えない。

### 実装・検証済みの範囲

段階0〜2（3186・3187・3188）は完了。直近の実装は852b623（マッパー）とe114190（CLI・セーブ保護）、統合試験と説明は460b2aa。[段階2の詳細](MASTER_SYSTEM_STAGE2.md)を参照。

| 最後に実行した試験 | 結果 |
|---|---|
| `sigma emu/sega/tests/run-mappers.fs` | 41件、失敗0 |
| `python emu/sega/tests/test_mapper_state.py $sigmaExe` | 20件、失敗0 |
| `sigma emu/sega/tests/run-play.fs` | 335件、失敗0 |
| `python emu/sega/tests/test_cart.py $sigmaExe` | 21件、失敗0 |
| `python emu/sega/tests/test_state_compat.py $sigmaExe` | 180件、失敗0 |
| `python emu/sega/tests/test_state.py` | 163変数等、欠落0 |
| `python emu/sega/tests/compare_sega.py $sigmaExe 64 1 6` | 64プログラム×6フレーム、差異0 |

`$sigmaExe = 'C:\Program Files\FORTH Sigma\sigma.exe'`。製品表記0.15.3、SHA-256は[基準結果](MASTER_SYSTEM_BASELINE.md)。PowerShellから実行する。上記は段階2の実行結果であり、今回の引き継ぎ文書更新で再実行したものではない。

現在の実装は最大192行、保存形式2。`--model compat`と`--mapper sega|codemasters|codemasters-ram`が使用可能。`--model sms-export-late`等はまだ未実装として拒否する。DISPLAY-LINES、PICTURE-BYTES、保存形式3、内部実験モデル4/5は設計案であり、コードには存在しない。

### 再開時の順序

1. `git status`、現在のリモート、tqueの題名・親子関係・依存を確認する。番号は振り直される場合がある。引き継ぎ前のHEADは494ed1e（調査文書のみ）、実装は段階2の状態。今回の引き継ぎコミット・リモート照合はtque 3214に記録する。
2. [VDP仕様](MASTER_SYSTEM_VDP_SPEC.md)と[出力・状態移行設計](MASTER_SYSTEM_VDP_STATE_DESIGN.md)を読む。子3208の仕様・範囲はAで確定、3209の設計は完了。段階3の親3189は未完了のまま。
3. **次の着手は3210と3211**。3210はtms9918.fs／mode4.fs、3211はprofiles・sega・play・stateと補助出力を担当する案。担当ファイルと語のインターフェースを先に合わせる。並行作業のtque更新・完了・Git操作はメインだけが行う。
4. 3212で独立した境界期待値、Pythonモデル、旧状態移行、描画・PPM・replay、CLIを統合検証する。その後に段階3を完了し、段階4以降へ進む。再開前の23:00という終了予定は引き継がず、再開時に見積もり直す。

### 実装時の注意と未確認事項

- 従来互換VDP1に新しいR3/R4/R6マスクを黙って適用しない。後期VDP2、追加マスクを適用する厳密early用VDP3を分ける案。3は別の実在チップではなく、再現範囲の識別。
- PIXELSは最大256×240＝61440バイト、表示と転送は有効高さ分とする案。現在の49152固定を一括置換しない。ROM容量・ポート境界にも同じ数字がある。
- 新しい保存形式3を導入する場合、v1とv2は固定の旧bodyで読む。**v2には既にCM／CMramが存在する**ので、v1用のPROFILE-LEGACY?を流用して誤拒否しない。旧状態のLC・NEXT-LINE・時刻を、新ラッチ初期化で上書きしない。
- NTSC240の同期乱れの厳密再現、途中変更の実機ラッチ時刻は未解決のまま対象外。近似であることを説明と結果に残す。
- 実機、実音・入力、変更後の速度、全75本の長時間プレイ、公開VDP試験の全項目は直近の変更では未確認。Micro Machines等の実ゲームで224行の結果を得たとは報告しない。
- `roms/MasterSystemDemo`の5 ZIPは追加の試験資料。4本はタイトル／メニューを目視確認、4 MiB試験は現上限1 MiBで拒否。全試験合格ではない。[確認結果](MASTER_SYSTEM_DEMO_BASELINE.md)。元のゲーム75本と混ぜて数えない。
- Super Boy IIIは$0000〜$0003への未処理バンク書き込みを採取済みだが、方式の完全特定と解消は未確認。韓国製マッパーは段階6の残件。上限超過の既存複数ゲームROMは現在2 MiBで、追加の4 MiB診断ROMとは別物。
- 私的一覧・ログ・画面は`.work/mastersystem-stage0/`、`mastersystem-stage1/`、`mastersystem-stage2/`、`mastersystem-demo/`等。Git除外なので別チェックアウトにはない。ROM本体と私的成果物をGitHubへ入れない。
- 配布用はscripts/build-release.ps1とsign.ps1が存在。Inno Setupインストーラー作成用は未作成。今後の配布作業では-SignとCODESIGN_CERT、実行ファイル・インストーラー・アンインストーラーの署名が必要。版更新時は[チェックリスト](version-update-checklist.md)を使う。今回ビルド・パッケージ・タグ・リリースは実施しない。

### 継続時の運用

開始時にタスク番号・名前・終了予定を表示し、予定変更も知らせる。進捗はautoで数値を手入力しない。30分以上を見込む場合は子へ分割し、並行可能なものには[P]を付けて分担する。判断が必要なら概要・選択肢・説明・推奨を揃えて確認し、Queued follow-up inputsは使わない。

タスクごとの検証後のコミット・プッシュ・リモート確認・tque記録はレモンから許可済み。タグ・リリースは別途の明示依頼が必要。他エミュレーターのソースは許可なく参照しない。外部・リポジトリ外へのアクセスは現セッションの許可と、指定済み参照先の範囲を確認して扱う。

## マスターシステム拡張（2026-12-18）

- 追加計画は[MASTER_SYSTEM_PLAN.md](MASTER_SYSTEM_PLAN.md)、親tque 1810、段階0〜6は3186〜3192。番号は作業時に題名と親子関係を確認する。
- レモンの決定は1A（既存.sms／--smsを維持、新機種は別指定）と2A（旧.stateは旧構成のみ、新構成では拒否）。各タスクの検証・コミット・プッシュ・リモート確認・tque記録は許可済み。タグ・リリースは別途。
- 段階0の成果：[機種仕様](MASTER_SYSTEM_SPEC.md)、[ROM調査](MASTER_SYSTEM_ROM_AUDIT.md)、[基準試験](MASTER_SYSTEM_BASELINE.md)。未特定のROM要件・未確認の実機初期状態・未実施の公開試験は解決済みにしない。
- 実行体はインストール済みFORTH/Sigma 0.15.3の製品表記を持つ実行ファイル。SHA-256と試験条件は基準試験の文書に記録した。
- 現在のゲームは75本、上限超過の複数ゲームROMは2 MiB。過去の4 MiBという記録とは異なる。Super Boy IIIは現実装が無視する$0000〜$0003へのバンク書き込みを採取したが、完全な割り当てと解消は未検証。
- ROM本体・私的一覧・診断ログはroms/と.work/のまま、Gitへ入れない。以下の過去の引き継ぎ記録と今回の確認結果を区別する。
- 段階1：[実装・試験結果](MASTER_SYSTEM_STAGE1.md)。profiles.fs、--model compat、新state v2とv1専用読込を追加。旧.sms/--smsは維持。新実機プリセットはまだ起動を拒否する。run-play317件、旧状態互換180件、cart21件成功、比較64プログラム差異0、coverage162欠落0。機種設定4faf49d・状態保存9a6f985はpush/remote一致確認済み。
- レモンの「実装したい」により8 KiBカートリッジRAMも今回実装。段階2（3188、子3204〜3206）は[実装・検証記録](MASTER_SYSTEM_STAGE2.md)参照。--mapper codemasters/codemasters-ram、ROM0/1/0、RAMのON/OFF保持と電源時消去、.state復元、既存.sav保護。41件のマッパー・20件の状態/セーブ試験、統合335件、旧状態180件、cart21件成功、比較64プログラム差異0、coverage163欠落0。mapper852b623・CLI/セーブe114190はpush/remote一致確認済み。
- 追加提供のroms/MasterSystemDemo 5本は[基準確認](MASTER_SYSTEM_DEMO_BASELINE.md)。4本は起動画面を確認、4MiB試験は現上限で拒否。各試験項目の合格や実音の確認ではない。次は段階3（3189）、後期VDPと表示行数。
- 段階3の調査：[VDP仕様](MASTER_SYSTEM_VDP_SPEC.md)、[出力・旧状態設計](MASTER_SYSTEM_VDP_STATE_DESIGN.md)。方針Aを承認済み、3210/3211のコードは未着手。利用者の「ここで引き継ぎ」に従って停止。近似を実機仕様と混同せず、旧v2のCM状態も維持する。

## 初期開発の記録

- 計画：[PLAN.md](PLAN.md)（利用者が承認、2026-12-11、決めること1〜10はおすすめのとおり）。tque は親 1810、段階1〜6 は 1811〜1816。
- 進め方は ForthSigma と同じ：報告は日本語、段階ごとに codex の読取り専用レビュー、検証した段階は main に commit・push、tque は確かめたらすぐ `tque done`。
- 実行体：ForthSigma の `sigma`（Linux では `/home/fuk/source/zig/ForthSigma/.work/1794/sigma/bin/sigma`、ReleaseFast・`-Dcpu=native`）。このリポジトリの一番上から動かす。
- Z80 は ForthSigma の `90aa028` から写した。直す時は ForthSigma 側と見比べる。
- ゲームの置き場所はこのリポジトリの `roms/`（利用者、2026-12-12）。`roms/MARK3`（.zip 50本）と `roms/SG-1000`（.zip 25本）。SC-3000 のものはない。`roms/` は `.gitignore` に入れた。ゲームはほかへ写さず、Git に入れない。

## 今

- 段階1（1811）は済み：`emu/sega/sega.fs`（SG-1000・SC-3000 の本体、8255）と `emu/sega/tms9918.fs`。説明書は `docs/emu/sega`。
  - 試験：`emu/sega/tests/compare_sega.py`（別に書いた `sega_model.py` と、でたらめなプログラムで全ドット・IN・状態を比べる）。種1〜3 の400本×8画面、種7 の48本×40画面で違い0。わざと入れた誤り25個は全部見つかる（誤りを入れる台本は `.work` の外の一時ファイルで、リポジトリにはない）。`test_model.py` でモデルの Z80 が公開データ269,000件と一致。
  - 決めたこと（資料にないもの）：行 L は T 228L+32 の状態を表示、F は T 43776、ポートは I/O サイクルの 2 T 目。データシートの図 2-15 により、マルチカラーの左は上位4ビット（Sean Young の文書と逆）。
  - codex のレビュー2回（`.work/1811/review/`）の指摘7件は直した。
  - 速さの目安：i7 で1画面 約2.5 ms（でたらめなプログラムの1本、窓なし）。
- 段階2（1812）：`emu/sega/mode4.fs`（モード4、行のカウンター、V・H カウンター）と、`sega.fs` のマークIII（`MARK-III`、RAM 8 KiB、ポート $3E・$3F・$7E・$7F・$DC・$DD）。`tms9918.fs` は `SMS-VDP` で切り替える（CRAM、コード、R0〜R10、古いモードは LEGACY の色）。
  - 試験：`compare_sega.py` の3分の1をマークIII に（`image4`）。種1〜3 の400本×8画面、種7 の48本×40画面で違い0。わざと入れた誤り66個（段階2の41個を含む）は全部見つかる。
  - 決めたこと（資料にないもの）：L 行目の出来事（描く、行のカウンター、フレームの印）はすべて T 228L+32。フレームの印は 193 行目（資料の $C1）。R9 は 0 行目で取り込む。H カウンターは $00〜$93、$E9〜$FF。衝突は画面の中のドットだけ。$00〜$3F を読むと $FF。出力の TR はその値を読む。海外のマスターシステム（TH が読める、リセットのボタンあり）。
  - 資料：MacDonald の msvdp・smstech（smstech は「他のサイトに置かない、直接リンクしない」と書いてあるので、説明書には名前だけ書く）と SMS Power のページ。
  - 速さの目安：モード4 で1画面 約6.3 ms（i7）。段階6で速くするか決める。
  - codex のレビュー（`.work/1812/review/`）：$3F のビットの順の説明の誤りは直した。「315-5124 では M1 でモード4 が変わらない」は、msvdp の6章の表（SMS VDP の列が Invalid text mode）と合わないので採らなかった。
- 段階3（1813）：`emu/sega/psg.fs`（SN76489、48 kHz の `SAMPLES`/`SAMPLE#`）。`sega.fs` の `PSG-WRITE` と `FRAME` から呼ぶ。
  - 試験：`compare_sega.py` が全部の標本と PSG の状態も比べる（`psg()` で音程・音量・雑音を書く）。種1〜3・7 で違い0。誤り82個（段階3の16個）は全部見つかる。
  - 決めたこと：電源を入れた時は無音、音程は＋−その音量、雑音は2倍か0、歩みは T 16k、標本は T×48000÷3579545 で分けた平均÷8。
  - 速さ：PSG だけで1画面 約1.9 ms（i7）。モード4 と合わせて 約8.2 ms。段階6で速くするか決める。
  - codex のレビュー（`.work/1813/review/`）：約621日で標本の時刻があふれる指摘を直した（`SAMPLES-DONE` を1秒ごとに 48000 引く）。
- 段階4（1814）：`sega.fs` にセガのマッパー（$FFFC〜$FFFF、最初の 1 KiB は固定、ずらし、カートリッジの RAM 32 KiB）と、32 KiB 以下の SG-1000・SC-3000 のカートリッジの $8000〜$BFFF の RAM 16 KiB。`emu/sega/cartridge.fs`：`LOAD-GAME`（.sg・.sc・.sms・.zip、512 バイトのヘッダー、大きさ、`CHOOSE-KIND`）、マークIII の game.sav（`SAVE-STORE`）。
  - 試験：`compare_sega.py` はマークIII で 32 KiB〜512 KiB のカートリッジとマッパー、SG/SC で 16・32・48 KiB と $8000 の RAM。`test_cart.py` 21件。種1〜3・7・9 で違い0。誤り102個（段階4の20個）は全部見つかる。
  - 決めたこと（資料にないもの）：SG/SC のカートリッジの RAM（利用者が「おすすめ」で承認、2026-12-11）。2 の累乗でない大きさのバンクは、さらにバンクの数で割る。読み込みに失敗したら何も変えない。$FFFC のビット 4・7、ポート $3E、ほかのマッパーは作らない。
  - codex のレビュー（`.work/1814/review/`）の指摘4件は直した。
  - 速さは変わらない（Graphics II 4.7 ms、モード4 8.1 ms）。
- 段階5（1815）：`emu/sega/play.fs`（窓、音、パッド、ゲームパッド2つ、SC-3000 のキーボード、ポーズ・リセット・一時停止・電源）。ZX Spectrum の `play.fs` を手本にした。`emu/sega/tests/run-play.fs`（223件）と `try.fs`（窓なしで動かし、最後の画面を PPM に書ける）。
  - 決めたこと（資料にないもの）：TMS9918A の色はデータシートの表 2-3 の電圧から計算（式は説明書）。SC-3000 のキーは日本語のキーボードの位置（表は説明書）。Enter と F3 がポーズ（SC-3000 は F3 だけ）、F4 を押している間がマスターシステムのリセットのボタン、F5 は電源の入れ直し（計画の「リセット」）。SK-1100 を付けた SG-1000 は `--sc`。
  - SC-3000 のキーの配列は MacDonald の「Sega SC-3000H hardware notes」（smstech と同じく「他のサイトに置かない、直接リンクしない」ので、説明書には名前だけ）。
  - 利用者のゲーム75本（`roms/`）を `try.fs` で1500画面ずつ動かし、最後の画面を見た：SG-1000 は25本全部、マークIII は41本がよい。残りは韓国のマッパー4本、Super Boy III（黒、未調査）、BIOS の Sonic、PAL 専用で NTSC では止まる3本（Ace of Aces、Back to the Future III（`JR $`）、Shadow Dancer）。**計画の決めたこと2の `--pal` はどの段階にも作っていない**：段階6で作るか利用者に聞く。
  - codex のレビュー（`.work/1815/review/`）の指摘4件は直した：音の流れが空になった時に遅れが隠れる（`RAN-DRY`）、説明書の `SEGA-PLAY` の例に `ALSO SEGA`、知らない配置のゲームパッドの試験をボタン1つずつに、説明書の試験の範囲の書きすぎ。
  - 窓・音・ゲームパッドを実際に使う確かめは、利用者がまだしていない（段階6の最後）。
- 段階6（1816）：
  - 利用者の決定（2026-12-12、「おすすめ」）：ライセンスの書いていない公開の試験（FluBBa の SMS VDP Test、MacDonald の V Counter Test など）は `.work` に落として手元だけで使う（リポジトリと配布物には入れず、説明書には名前と結果だけ）。PAL（`--pal`、313行）は段階6で作る。
  - ライセンスのはっきりした試験：ZEXALL-SMS（GPL-2.0）、JoppyFurr の SN76489 TestRom（MIT）、nanochess の 240p Test Suite の SG-1000 版 suitesg.rom（GPL-2.0 以降）。
  - 速さ（i7-8700K、`emu/sega/bench/speed.fs`、窓なし、600画面）：SG-1000 は1画面 4.9〜5.0 ms、マークIII は 7.0〜8.3 ms。Ryzen と M5 はそれぞれの Claude に頼む（利用者が伝える）。
  - 作ったもの：VDPTest の 60 試験が全部合格するように、H カウンター（行の T 48 で 0、4T で 3 進む）、割り込みの遅れ（フレーム 2T、行 3T）、TH は 0→1 だけ、状態ビット 5・6 に立つ時刻（6 は行の時刻、5 は 24T＋ドット×2/3）、画面下の行のスプライト衝突、表示を消した時の 9 個目。315-5124 の横の拡大は線上 N 個の最初の N−4 個（SMS Test Suite と nicole.express の記事）。PAL（`PAL?`、`--pal`、313行、3546893 Hz、V は 0〜$F2 の次 $BA〜$FF）。マークIII は電源を入れた時 SP=$DFF0（BIOS v1.3 の逆アセンブルによる。Shadow Dancer、Ace of Aces が NTSC でも動く）。モデルも同じにし、比較は全部の種で違い 0、わざと入れた誤り 16 個は全部見つかった。
  - 試験の結果：ZEXALL・ZEXDOC 全部 OK。SMS Test Suite は Mark III・315-5124 と出る。V Counter Test は NTSC・PAL とも資料どおり。run-play.fs 238件 失敗 0。75本：段階5と同じで、ヨーロッパの3本は動く（BTTF3 は `--pal` で）。
  - codex のレビュー（`.work/1816/review/`）：4件、全部直した（まだ来ていない衝突まで読み出しで消えた。モデルも同じだったので、モデルは衝突の時刻を全部持つ別の書き方にした。press.fs の 64 個の上限。資料の NTSC だけの数字。表示を消した時の9個目は画面の行だけ）。わざと入れた誤りは段階6で 17 個。
  - Ryzen 7 7700（Windows の Claude、galleria25-cosmic-cake）：SG-1000 は1画面 3.6〜3.8 ms、マークIII は 5.5〜6.3 ms。Windows のリポジトリは実際には `D:\home\source\forth\SG-1000M3emu`（PLAN の `...\SG-1000M3` ではない）。sigma.exe の表示は「FORTH/Sigma 0.15.0」だが、0.15.0 と 0.15.1 は同じもの（利用者、2026-12-12）。
  - Apple M5（Mac の Claude）：SG-1000 は1画面 2.0〜2.2 ms、マークIII は 3.0〜3.5 ms（9本とも。Mac のゲームは /Users/fuk/source/forth/SG-1000M3emu/roms）。Mac の /usr/local/bin/sigma はまだ 0.14.0 で、~/source/zig/ForthSigma/zig-out/bin/sigma（0.15.1）を使った。
  - 窓で実際のゲームを遊ぶ確かめは、利用者が済ませた（2026-12-12、ステートセーブと一緒に）。
- ステートセーブ（1848、利用者の依頼 2026-12-12、キーは利用者の指定で F11 保存・F12 戻す）：`emu/sega/state.fs`。ゲームの横の game.state（ゲームごとに1つ）。部品の表 PARTS（85個、約105 KiB）を頭（機種・PAL・カートリッジの大きさと FNV-1a）の後に並べる。戻す時は全部読んで確かめてから、電源を入れ直し、部品を書き戻し、MAP-SLOTS と STOP-UPDATE。状態を戻した後は、ゲームが RAM を使う前でも game.sav に書く（`RAM-LOADED`）。端末に1行（`HOST-TELL`、`ERROR-TELL`）。
  - 試験：`test_state.py`（機械のファイルの変数154個が全部、部品か保存しない理由の一覧にある）、`run-play.fs` 270件、`state-try.fs`（74本 × 700・1500画面目で148回とも同じ、新しいプロセスでも同じ）。わざと入れた誤り19個のうち10個は7本で見つかり、残り9個は画面の間では電源を入れた時の値か次の画面で決まるもの。
  - 機械に変数を足す時は state.fs の PARTS か一覧に足す（test_state.py が落ちる）。部品を変えたら STATE-VERSION を上げる。
  - codex のレビュー（`.work/state/review/`）の指摘3件は直した。
