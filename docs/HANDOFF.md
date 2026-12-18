# 引継ぎ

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
- 段階3の調査：[VDP仕様](MASTER_SYSTEM_VDP_SPEC.md)、[出力・旧状態設計](MASTER_SYSTEM_VDP_STATE_DESIGN.md)。子3208のNTSC240/途中変更は方針確認待ち、3210/3211のコードは未着手。近似を黙って実機仕様にしない。旧compatはVDP1に保持、厳密earlyの新マスクはVDP3へ分ける案。旧v2のCM状態も移行対象とし、v1専用のlegacy判定で誤拒否しない。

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
